# Copyright (c) 2012-2024, Abilian SAS

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING

import html2text
from flask import current_app
from flask_mail import Message
from loguru import logger
from sqlalchemy import and_, or_, update
from validate_email import validate_email

from abilian.core.dramatiq.scheduler import crontab
from abilian.core.dramatiq.singleton import dramatiq
from abilian.core.extensions import db
from abilian.core.models.subjects import User
from abilian.core.util import md5
from abilian.i18n import render_template_i18n
from abilian.sbe.apps.documents.models import Document
from abilian.sbe.apps.documents.repository import content_repository
from abilian.sbe.apps.forum.models import Post, Thread
from abilian.sbe.apps.notifications import TOKEN_SERIALIZER_NAME
from abilian.sbe.apps.wiki.models import WikiPage
from abilian.services import get_service
from abilian.services.activity import ActivityEntry
from abilian.services.auth.views import get_serializer
from abilian.web import url_for

if TYPE_CHECKING:
    from abilian.core.entities import Entity
    from abilian.sbe.apps.communities.models import Community


class DigestNotSentError(Exception):
    """Some users could not be mailed their digest: the task is to be retried."""


@crontab("SCHEDULE_SEND_DAILY_SOCIAL_DIGEST")
# A retry mails only the users not yet claimed today. Three of them span a few
# minutes; more could run on the next day, whose own run covers those users.
@dramatiq.actor(max_retries=3)
def send_daily_social_digest_task() -> None:
    logger.debug("Running job: send_daily_social_digest_task")
    with current_app.test_request_context("/tasks/send_daily_social_updates"):
        config = current_app.config
        if not config.get("PRODUCTION") or config.get("DEMO"):
            return

        send_daily_social_digest(local_day(datetime.now(UTC)))


def local_day(moment: datetime) -> date:
    """The day of `moment` on the scheduler's clock, the host's local time.

    In UTC, a run just before midnight UTC and the next day's run just after a
    change of summer time would fall on the same day, and the second would mail
    nobody.
    """
    return moment.astimezone().date()


def send_daily_social_digest(today: date) -> None:
    """Mail each subscribed user their digest of `today`, at most once a day.

    The task can run more than once a day: Dramatiq delivers again the message
    of a worker that died, and retries a task that failed. So each user is
    claimed, and the claim committed, before being mailed, and a later run skips
    them. A user whose mailing failed is released, and the run fails once the
    others are mailed, for a retry to mail them. A crash between the claim and
    the mail loses that user's digest for the day.
    """
    preferences = get_service("preferences")
    failed = []
    for user in User.query.filter(User.can_login == True).all():
        prefs = preferences.get_preferences(user)

        if not prefs.get("sbe:notifications:daily", False):
            continue

        # Defensive programming.
        if not validate_email(user.email):
            continue

        if not claim_daily_digest(user, today):
            continue

        try:
            send_daily_social_digest_to(user)
        except Exception:
            # A failed query aborts the transaction (on PostgreSQL): without the
            # rollback, every query after it fails.
            db.session.rollback()
            logger.opt(exception=True).exception("Error sending daily social digest")
            release_daily_digest(user.id, today)
            failed.append(user.id)

    if failed:
        msg = f"Could not send the daily digest to {failed}"
        raise DigestNotSentError(msg)


def claim_daily_digest(user: User, day: date) -> bool:
    """Record that `user` gets the digest of `day`; False if a run already did.

    One conditional UPDATE, committed: of two runs claiming the same user, the
    database lets only one change the row.
    """
    claimed = db.session.connection().execute(
        update(User)
        .where(
            User.id == user.id,
            or_(User.last_daily_digest.is_(None), User.last_daily_digest < day),
        )
        # Not an edit of the user: keep `updated_at` as it is.
        .values(last_daily_digest=day, updated_at=User.updated_at)
    )
    db.session.commit()
    return claimed.rowcount == 1


def release_daily_digest(user_id: int, day: date) -> None:
    """Let a later run mail the user the digest of `day`, which did not reach them."""
    db.session.connection().execute(
        update(User)
        .where(User.id == user_id, User.last_daily_digest == day)
        .values(last_daily_digest=None, updated_at=User.updated_at)
    )
    db.session.commit()


def send_daily_social_digest_to(user: User) -> int:
    """Send to a given user a daily digest of activities in its communities.

    Return 1 if mail sent, 0 otherwise.
    """
    mail = current_app.extensions["mail"]

    message = make_message(user)
    if message:
        mail.send(message)
        return 1
    return 0


def make_message(user: User) -> Message | None:
    config = current_app.config
    sender = config.get("BULK_MAIL_SENDER", config["MAIL_SENDER"])
    sbe_config = config["ABILIAN_SBE"]
    subject = sbe_config["DAILY_SOCIAL_DIGEST_SUBJECT"]

    recipient = user.email
    digests = []
    happened_after = datetime.utcnow() - timedelta(days=1)
    list_id = '"{} daily digest" <daily.digest.{}>'.format(
        config["SITE_NAME"], config.get("SERVER_NAME", "example.com")
    )
    base_extra_headers = {
        "List-Id": list_id,
        "List-Post": "NO",
        "Auto-Submitted": "auto-generated",
        "X-Auto-Response-Suppress": "All",
        "Precedence": "bulk",
    }

    for membership in user.communautes_membership:
        community = membership.community
        if not community:
            # TODO: should not happen but it does. Fix root cause instead.
            continue
        # create an empty digest
        digest = CommunityDigest(community)
        AE = ActivityEntry
        activities = (
            AE.query.order_by(AE.happened_at.asc())
            .filter(
                and_(
                    AE.happened_at > happened_after,
                    or_(
                        and_(
                            AE.target_type == community.object_type,
                            AE.target_id == community.id,
                        ),
                        and_(
                            AE.object_type == community.object_type,
                            AE.object_id == community.id,
                        ),
                    ),
                )
            )
            .all()
        )

        # fill the internal digest lists with infos
        # seen_entities, new_members, new_documents, updated_documents ...
        for activity in activities:
            digest.update_from_activity(activity, user)
        # if activities:
        #   import ipdb; ipdb.set_trace()
        # save the current digest in the master digests list
        if not digest.is_empty():
            digests.append(digest)

    if not digests:
        return None

    token = generate_unsubscribe_token(user)
    unsubscribe_url = url_for(
        "notifications.unsubscribe_sbe",
        token=token,
        _external=True,
        _scheme=config["PREFERRED_URL_SCHEME"],
    )
    extra_headers = dict(base_extra_headers)
    extra_headers["List-Unsubscribe"] = f"<{unsubscribe_url}>"

    msg = Message(
        subject, sender=sender, recipients=[recipient], extra_headers=extra_headers
    )
    ctx = {"digests": digests, "token": token, "unsubscribe_url": unsubscribe_url}
    msg.html = render_template_i18n("notifications/daily-social-digest.html", **ctx)
    msg.body = html2text.html2text(msg.html)
    return msg


def generate_unsubscribe_token(user: User) -> str:
    """Generates a unique unsubscription token for the specified user.

    :param user: The user to work with
    """
    data = [str(user.id), md5(user.password)]
    return get_serializer(TOKEN_SERIALIZER_NAME).dumps(data)


class CommunityDigest:
    def __init__(self, community: Community) -> None:
        self.community = community

        self.seen_entities: set[Entity] = set()
        self.new_members: list[User] = []
        self.new_documents: list[Document] = []
        self.updated_documents: list[Document] = []
        self.new_conversations: list[Post] = []
        self.updated_conversations: dict[Post, dict] = {}
        self.new_wiki_pages: list[WikiPage] = []
        self.updated_wiki_pages: dict[WikiPage, dict] = {}

    def is_empty(self) -> bool:
        return (
            not self.new_members
            and not self.new_documents
            and not self.updated_documents
            and not self.new_conversations
            and not self.updated_conversations
            and not self.new_wiki_pages
            and not self.updated_wiki_pages
        )

    def update_from_activity(self, activity, user) -> None:
        actor = activity.actor
        obj = activity.object

        # TODO ?
        # target = activity.target

        match activity.verb:
            case "join":
                self._update_for_join(actor)

            case "post":
                self._update_for_post(actor, obj, user)

            case "update":
                self._update_for_update(actor, obj, user)

    def _update_for_join(self, actor) -> None:
        self.new_members.append(actor)

    def _update_for_post(self, actor, obj, user) -> None:
        if obj is None:
            return
        if obj.id in self.seen_entities:
            return

        self.seen_entities.add(obj.id)

        match obj:
            case Document() if content_repository.has_access(user, obj):
                self.new_documents.append(obj)
            case WikiPage():
                self.new_wiki_pages.append(obj)
            case Thread():
                self.new_conversations.append(obj)
            case Post():
                if obj.thread.id not in self.seen_entities:
                    # save actor and oldest/first modified Post in thread
                    # oldest post because Activities are ordered_by
                    # Asc(A.happened_at)
                    self.updated_conversations[obj.thread] = {
                        "actors": [actor],
                        "post": obj,
                    }
                    # Mark this post's Thread as seen to avoid duplicates
                    self.seen_entities.add(obj.thread.id)
                elif obj.thread not in self.new_conversations:
                    # this post's Thread has already been seen in another Activity
                    # exclude it to avoid duplicates but save the Post's actor
                    self.updated_conversations[obj.thread]["actors"].append(actor)

    def _update_for_update(self, actor, obj, user) -> None:
        match obj:
            case None:
                return
            # special case for Wikipage, we want to know each updater
            case WikiPage():
                if obj in self.updated_wiki_pages:
                    page = self.updated_wiki_pages[obj]
                    if actor in page:
                        page[actor] += 1
                    else:
                        page[actor] = 1
                else:
                    self.updated_wiki_pages[obj] = {actor: 1}

        # fast return for all other objects
        if obj.id in self.seen_entities:
            return
        self.seen_entities.add(obj.id)

        # all objects here need to be accounted only once
        if isinstance(obj, Document) and content_repository.has_access(user, obj):
            self.updated_documents.append(obj)
