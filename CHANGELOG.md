# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

Version 2.0: a new interface, SQLAlchemy 2.0, and a pass over who may reach what. Every page is redrawn on the Abilian Design System (ADS). Every route refuses an anonymous visitor unless it is public on purpose, and the code below the views takes the user as a parameter instead of reading `current_user`, so the type checker can tell where a logged-in user is required.

### Upgrade steps

1. Install the new dependencies: SQLAlchemy 2.0 and Flask-SQLAlchemy 3.1.
2. Migrate the database: run `flask preparedb` before starting the new version (it migrates a database that has tables, and makes an empty one at the latest migration). A site still on a version before 1.2 runs 1.2's backfills too, once, after migrating: `flask backfill-community-roles` is required (see 1.2 below). Seven migrations follow the 1.2 schema (`1f4631da751b`): a person's job title and organization, an event's files and discussion, requests to join a community, the event columns' types, one view per user and entity (duplicate views are merged), the day each user's daily digest went out, and the members each forum post was mailed to.
3. From a source checkout, build the scripts (`make front`) before building or installing the package; a wheel from PyPI carries them. Without them, pages lose their behaviour and a PDF opens on an empty page.
4. Remove from deployment recipes any call to `flask assets`: the command is gone.
5. Remove `SOCIAL_REST_API`, `PERMANENT_SESSION_LIFETIME`, `REDIS_URI` and `DRAMATIQ_ABORT_REDIS_URL` from the configuration (with or without `FLASK_`), if set: the first enabled an API that is gone, the others never took effect or fed nothing that is still used. The task queue's Redis is `DRAMATIQ_BROKER_URL`.
6. Templates overridden by a site must be redone: every page has a new template, on ADS 0.4, whose classes, tokens and data attributes start with `abl-`. Ad blockers hide elements named `ads-*`, so a site's own templates and stylesheets must not use the old names.
7. Downstream code: see the API changes below. Most of them are a new first parameter, the user.

### Added

- Files can be dropped from a file manager wherever files are attached: a message's uploader, a wiki page's or an event's form, the dialog that attaches files to a wiki page, and a folder, whose upload dialog opens with them. A drop that misses no longer opens the file in place of the page.
- The whole interface on the Abilian Design System, after mockups of every page (`notes/ux/mockups/`): one bar at the top, a community's tools as tabs, light and dark themes, readable on a phone.
- Mon fil, the home page: the news of one's communities, what came since the last visit marked, a filter by kind, the events to come, and how much is new in each community.
- Search suggests as one types, scoped to the current community first, and an empty field offers the last searches and documents read.
- Communities: inviting by e-mail from a dialog, with a word and what will happen to each address shown as it is typed; the people invited give their name; a community open to all or on request; several members promoted or removed at once.
- Documents: comments, a folder's permissions in people's words, the readers of a document, a folder's whole content at once.
- Calendar: an event's files and a discussion started from it, adding it to one's own calendar, copying its link.
- Wiki: attaching files from a page's form, and the page as it will look beside the text being written.
- People: a job title and an organization, shown in the directory and searched; photos and community images in place of initials, linking to the profile.
- Administration: the overview says whether the database, the task queue, conversion, the search index and e-mail answer; the log filters by period and exports to a spreadsheet; an account can be sent a password link, disabled or enabled; a tab lists every community.
- `flask preparedb`, run before each start, and a `/health` route a platform can check over plain HTTP.
- A `Dockerfile` that builds a working production image (gunicorn, the previews' programs, a `/data` volume), and browser tests (Playwright, with an accessibility sweep) that run in Docker: `make test-e2e`.

### Security

- The PDF viewer was a vendored copy of PDF.js 1.1, from 2015, open to CVE-2024-4367: a crafted PDF could run JavaScript in the page of whoever opened it, though only with the Content Security Policy off. It is replaced by the current PDF.js (6.5), built with the front end, running with neither eval nor WebAssembly, and without the PDFs' own scripts.
- Anyone could fetch any image stored in the database, those of private communities' documents and attachments included, by counting ids at `/images/files/<id>`. The route is gone, and user photos need a login.
- Anonymous visitors could upload files, into one directory every anonymous visitor shared. Uploads need a login.
- The attachment, comment and tag views asked for no login.
- The tag management views (`/tags/manage/...`) were open to anyone; they are removed, since the admin tags panel does their job.
- Any logged-in user could edit the tags of any entity. It now takes write permission on the entity.
- Any logged-in user could open another user's profile editor, prefilled; only saving was refused.
- The admin pages answered 404 or 403 depending on whether the vocabulary in the URL existed, to anyone.
- Any logged-in user could see a private group's page, member list and photo, and join it by posting `action=join`, which the page does not offer. A private group is now seen only by its members and administrators, and only a public group can be joined.
- The communities' JSON list (`/communities/json2`) gave anyone, anonymous visitors included, the names of all communities, private ones too; nothing used it, and it is removed. `/communities/doc/<id>` told anyone which community a document is in; it is now a 404 unless the user may read the document. Every route of the community blueprints now needs a login.
- Two tests now request every route, one as an anonymous visitor and one as a logged-in user with no role and no membership, and fail on any route that does not refuse them and is not listed as open on purpose.
- A wiki page ran any script its writer put in it, and could take the ids and classes of the page around it.
- A community's address reached objects of other communities, and a tool a community had turned off stayed reachable.
- The sign-in and password forms told whether an address had an account. A password link could be used more than once, and a new password could be of any length; it now has at least eight characters.
- A link could sign an administrator in as someone else; it now takes a form, posted.
- The administration's system page showed the secrets, and addresses that may carry a password.
- A reply by e-mail was posted for anyone with a valid address, member or not.
- Any member could close or delete a thread, change anyone's event, lift anyone's lock on a document or have the site mail it; these now take a manager, or the author, or write access.
- Commenting a document asked less than opening it, and search results named communities the user is not in.
- A reply by e-mail in plain text was posted as HTML: any member could put a form or a link into a thread, and into the mails that notify it.
- Deleting a folder's selection checked the right to write in the folder, not in each item, and giving the selection a new owner checked the folder only: a subfolder that gave someone only read could be deleted, or given away, from its parent.
- A deactivated account could still reply to a forum by email, be found in the directory and picked in forms, be invited, be made the manager of a new community, have a request to join accepted, and count as the one manager a community has left. It can do none of these now.
- Forum messages and event descriptions saved before their HTML was cleaned were shown as saved: they are cleaned when shown too, in the pages and in the mails.
- Refreshing a document's preview did not check the antivirus: an infected file could be converted again.

### Changed

- People see communities, never groups: the group pages are gone, and neither accounts nor communities pick groups in forms. Abilian Core keeps its groups, for rights.
- Search needs a login: everything worth finding is members-only.
- An anonymous visitor reaching a page that needs a user is sent to the login page.
- Outside debug mode, the site refuses to start without `MAIL_SENDER` or `SERVER_NAME`: it used to start, then fail each mail. A setting left empty in the administration is no longer saved, and the configuration files' value applies again.
- The delete views answer a posted form only: a GET or a DELETE is refused (405).
- A document the antivirus could not check is neither converted nor offered, and its page says so. A ClamAV daemon that fails makes the scan fail, and the background task try again; it used to count as a verdict, and each view of the document queued a new scan.
- The conversion cache is pruned each night of what has not been used for 30 days (`PERIODIC_PRUNE_CONVERSION_CACHE`). It used to grow forever.
- `flask createuser` says that an address is taken before it asks for the password. A password given with `--password` shows in the list of processes; `SBE_PASSWORD` or the prompt do not.
- The interface is on ADS 0.4, whose names start with `abl-`: ad blockers hide elements named `ads-*`, and left parts of the pages blank (the theme and the folded sidebar each visitor chose reset once).

### Removed

- The social REST API and its `SOCIAL_REST_API` setting. It was unused and broken, and, turned on, let any logged-in user change or delete any account.
- Following someone, and posting to one's own stream: no page offered them, and following ended on a 500.
- The `flask assets` command, a no-op since Vite builds the scripts, and the session lifetime setting, which nothing applied.
- The Heroku, Nix, Nixpacks, Vagrant and Nua deployment files, and the old Docker image.
- The digest debug page (`/notifications/debug/social/`): a GET that mailed a digest.
- Support for Flask-DebugToolbar, whose panels no longer loaded, and the Dramatiq abort middleware (and the `dramatiq-abort` dependency), which no task used.

### Breaking — framework API

| was | is |
|---|---|
| `can_manage(community, user=None)` | `can_manage(user, community)` |
| `is_member(community=None, user=None)` | `is_member(user, community=None)` |
| `check_membership(community=None, user=None)` | `check_membership(user, community=None)` |
| `forum.security.can_write(post, user=None)` | `can_write(user, post)` |
| `Lock.new()`, `lock.is_owner(user=None)`, `doc.set_lock(user=None)` | the user is required |
| `folder.filtered_children`, `.filtered_subfolders` (properties) | methods taking the user |
| `WikiPage(...)`, `page.create_revision(body_src, message)` | `WikiPage(..., author=user)`, `create_revision(author, body_src, message)` |
| `get_recent_entries(num, user=None, community=None)` | `get_recent_entries(user, num, actor=None, community=None)` |
| comments' and attachments' `can_read(entity)` and the like | `can_read(user, entity)` and the like |
| `indexing.search(q, ..., user=None)` | `user=` is required |
| `preferences.get_preferences(user=None)` and the like | the user is required |
| `LoginSession.new()` | `LoginSession.new(user)` |
| the document view helpers (`get_document`, `check_read_access`, ...) | the user first |
| `ScopedSession` | removed; use `db.session()` |
| `FormPermissions`, forms' `_permissions`, and their `permission=` and `user=` arguments | removed: no form filtered its fields, though the views' `permission` attribute looked like a check |
| the object views' `permission` attribute | removed: it checked nothing; the views check access themselves |
| `community.has_member(user)` | `is_member(user, community)` |
| `documents.views.documents.content_response` | `abilian.web.util.content_response`; a file name is sent in UTF-8 (`filename*=`) |
| `abilian.core.extensions.redis`, `Model.display_value()`, `g.id_generator` | removed: nothing read them |
| the auth service's test shortcuts (`NO_LOGIN`, `user.is_admin` under `TESTING`) | removed: tests sign in |
| the security service's `use_cache` and `needs_db_flush`, `SecurityServiceState` | removed |
| `Repository.lock()`, `unlock()`, `is_locked()`, `can_unlock()` | removed: stubs that locked nothing; documents have `set_lock` |
| `Folder.members()` and the `/folder/<id>/members` route | removed: nothing linked to them |
| `abilian.sbe.apps.forum.forms`' re-export of the `ALLOWED_*` lists | import them from `abilian.web.rich_text` |
| `Document.ensure_antivirus_scheduled()` | removed: the scan is queued when the file is stored |
| `UserQuery.get_by_email(email)` | `User.query.by_email(email)`, a query, whatever the address's case |
| `ObjectCreate.get_form_kwargs` turning the query into form data | `prefill_from_query()`: only the fields the query names are set |

`abilian.core.extensions.login` adds `@authenticated`, which hands a view the logged-in user as its first argument, and `authenticated_user()` for class-based views and hooks. Its `current_user` is typed as the `User | AnonymousUser` it stands for. `security.has_permission` and `filter_with_permission` take a `User`; `has_role` still accepts an anonymous visitor.

Models declare their columns as `Mapped[...]`, and `db.Model` is built on a typed declarative base. `session_of(obj)` gives an object's session. `get_object_by_path` returns None for a missing path, as documented, instead of raising `StopIteration`.

### Fixed

- A form sent back with an error lost the files attached to it: a message's, a wiki page's, an event's. They are listed again, and posted with the form when it is sent once more; so are the files ticked for removal.
- Several files could not be picked at once for a message: the uploader took `multiple` off its file input, and the system's picker let one file through at a time.
- A document, a wiki page or a discussion without a creator was a 500 for the community's managers.
- A mail in a forced language (a digest, a notification) could set the language of the mails sent after it in the same task, whatever their recipients' language.
- A create page with a field in its query (`?title=...`) left every other field empty, and every checkbox off, instead of its default.
- The community page showed twelve of its members in no order: which twelve depended on the database. They are shown by name.
- Taking away a role held twice, which MariaDB and SQLite let in, was a 500, and left the role.
- A document deleted from its page stayed in its community's document count. An uploaded archive recounted the community's documents once per file; it recounts them once.
- A wiki attachment named otherwise than by its number, or a folder's role form without a valid user, was a 500; it is a bad request. A request to join that the mail server refused was a 500; the request is kept.
- A conversion that failed left its temporary file behind.
- Each new post, document or page fetched the slug of every entity of its type to make its own.
- A third community, or any entity, named like two others took the second one's address, and one of them could no longer be reached. Communities that already share an address keep sharing it.
- The forum's, the wiki's and the calendar's attachments were served without `nosniff`: a browser could take an uploaded file for a page. They go through `content_response`, as documents do.
- The image of a community without one was a 500; it is not found.
- A new community could take the name of an existing one: names are now checked for new communities too, whatever their case.
- `flask preparedb` on a database made by an old `flask initdb`, with tables but no migration revision, replayed every migration and failed on the first table. It now stops and says to mark the revision with `flask db stamp`.
- A `clamd.conf` with a blank line, without `StreamMaxLength`, or with a size in gigabytes stopped the app at startup, though ClamAV is optional. It is read at the first scan now, with ClamAV's defaults. A scan that got no verdict counted as a virus found; it counts as not scanned.
- pdftotext, ImageMagick and pdftoppm ran with no time limit, under a lock every process waits on: one stuck file stopped every conversion. They are stopped after 60 seconds, like LibreOffice, and a failure says what the tool printed.
- `SQLALCHEMY_POOL_RECYCLE` did nothing since Flask-SQLAlchemy 3: database connections are renewed after 30 minutes and tested before use through `SQLALCHEMY_ENGINE_OPTIONS`.
- A new file reached the store only after its row was committed: a process stopped in between left a document without its content. New files are now stored before the commit, and removed if it fails; a replaced file still changes only once the commit succeeds.
- A blob read outside a transaction read as empty, and one written outside a transaction raised an error.
- A reply by e-mail queued twice (a retry, a redelivery) was posted twice. It is posted once, by its `Message-ID`, and its mailing sent again, which skips whoever got it already.
- Two people locking a document at once could both get the lock. The document's row is now held while its lock is checked (on PostgreSQL and MariaDB).
- On MariaDB, two requests recording the first view of one page at once could end in a 500.
- `Role("Admin")` made a second role named "admin", which replaced the first; `Role(" manager ")` raised an error.
- A new version of a document left the old version's extracted text and PDF in the store for good: they are deleted now. The old content itself stays, for the document's history.
- A community's member and document counts drifted: two people joining at once counted one, deleting a folder did not subtract its documents. Members are now counted when a community is read; documents are counted again from its folders at each upload and deletion, and a migration counts them once.
- Exporting a folder's permissions as a spreadsheet always failed, and merging tags that one item carried together was a 500.
- Forms posted with what their page never sends were a 500, not a 400: an unknown role or a user id that is no number in a community's members, a role to delete or a selected item that is not `kind:id` in a folder, a wiki edit naming no page, an invitation list that is not the one the page's script makes (its addresses are now checked on the server too).
- A closed thread still let a message's author edit it, through its address, and a reply to it was a 500; both are now refused.
- A document conversion that failed on an unexpected error reported success and kept what it had done so far, so its retries never ran; and a slow conversion could write the PDF and text of an older version over a newer one's.
- A daily digest that failed for one person was not sent to them again that day; the task now fails once the others are mailed, and its retry mails them alone.
- The daily digest could reach the same person several times: a second run of its task on the same day, after a worker died or a query failed, mailed everyone again. Each person now gets it at most once a day, and a failed query no longer stops the run.
- A forum post could reach the same member twice when its mailing ran again. Each member now gets it at most once, and a member the mail server refused is retried alone.
- A mailed reply could be posted twice, and a rejected mail was read again at every check; the Maildir is checked only on a site that has one.
- An e-mail invitation spoke the site's language rather than the invited person's.
- French strings were hidden by regional catalogs.
- The "my groups" tab crashed.
- `Document.set_lock(user)` locked the document for the current user, whoever it was given.
- Changing the owner of documents to a missing or unknown user cleared their owner and reported success.
- Downloading or deleting a wiki attachment checked with `assert`s that it belonged to the page in the URL; with asserts disabled, any attachment was reachable through any page.
- Removing a community member with an unknown id, or a membership that is not the user's, was a 500.
- An unknown group or user in the social pages was a 500, not a 404.
- Removing a role on a folder was always a 500, and the role forms crashed on an unknown user or group.
- Listing the inherited roles of the repository root crashed: it read a parent the root does not have.
- An email reply to a deleted forum thread raised, and was retried twenty times; it is now logged and dropped.
- Logging in to an account with an empty password column was a 500.
- The query for a community's last views failed on PostgreSQL.
- A group or user form posted with a missing or unknown action was a 500, not a 400.
- Uploading or deleting a wiki attachment ended on the page's viewers list instead of the page.
- With Sentry configured for the browser, the Content Security Policy refused the reports sent to the DSN's host.
- A role granted in a request could be missing from a permission check later in that request, when another request had checked one in between: the flag that said "flush first" was shared by every request.
- The query that filters entities by permission joined the user's role assignments with every row of the role table, with no condition: right answers, slowly.
- `flask reindex` waited forever on an index another process held; it gives up after 30 seconds. It no longer prints each class's banner twice.
- `flask createuser` accepted an address already taken in other case, on SQLite and MariaDB.
- A translations directory that could not be read stopped the app with a `TypeError` instead of being skipped.
- Every SQLAlchemy warning was silenced at import, the sites' own included.

## [1.2.0] - 2026-11-15

The Tailwind front-end migration, an authorization convergence, MariaDB support and a type cleanup that found a score of bugs. Large, and it changes framework API that downstream applications may import.

### Upgrade steps

Run in this order. The backfills ship *with* this release, so they cannot run before it is installed — install, backfill, then serve traffic.

1. Run Python 3.12 or later. On PostgreSQL, install the `postgres` extra (`abilian-sbe[postgres]`): psycopg2 is no longer a required dependency, so without the extra the application has no PostgreSQL driver. MariaDB and MySQL use PyMySQL, which is required.
2. `flask db current`, then `flask db upgrade` — no new migrations in this release, but run it anyway. A database created by `flask initdb` records no version: `current` prints no revision and `upgrade` fails with `relation "sbe_event" already exists`, leaving the database unchanged. Run `flask db stamp head` once on such a database instead of `upgrade`. The two migrations date from 2017, and `initdb` already creates what they add.
3. `flask backfill-community-roles` — **required.** Community memberships used to be recorded only on the community's folder; permissions are now asked of the community itself. Until this runs, every existing community manager loses MANAGE on their community. Idempotent, and `--dry-run` lists what it would change.
4. `flask backfill-creator-memberships` — recommended. Makes each community's creator a MANAGER member. Skips creators who already hold a role, so a deliberate demotion is not undone.
5. Rebuild assets: the front end is Vite + Tailwind now, and `flask assets build` no longer does anything.
6. If `TRACKING_CODE` is set, make sure it loads its script by URL from an allowed origin: the Content Security Policy now refuses inline scripts.

### Security

- Any member of a community could edit any other member's forum post: the route enforced nothing, and the Edit link was merely hidden from them.
- Any member of a community could promote themselves to manager through the member wizard, which carried only a membership check.
- Group administration — including adding and removing administrators — was guarded by `assert`, which `python -O` removes entirely.
- The attachment and comment routes carried no authorization at all. Not exploitable, since no model is registered attachable or commentable, but they are now checked rather than left armed for whoever registers one.
- The policy engine had an off switch: `has_role`, `has_permission` and `query_entity_with_permission` returned True when the service was not running.
- Anonymous search raised rather than returning results.
- A community manager could not edit their own community's settings, nor moderate its forum. Both are theirs now.
- Anyone who could read a document could lock or unlock it, which stops others uploading a new version. It now takes write access.

### Breaking — framework API

| was | is |
|---|---|
| `is_manager(context, user)` | `can_manage(community, user)` |
| `@require_manage` | `@can_manage` |
| `@require_admin` | `@is_site_admin` |
| `@require_access` | removed — the community blueprint already gates every route |
| `has_access(community, user)` | `is_member(community, user)` |
| `check_access(...)` | `check_membership(...)` |
| `can_administrate(context)` | `is_admin(context)` |
| `AttachmentsManager.can_view` / `.can_edit` | `.can_read` / `.can_write` |
| template variable `is_manager` | `can_manage_community` |
| `Select2Field`, `Select2MultipleField`, `QuerySelect2Field` | `ChoiceField`, `MultipleChoiceField`, `QuerySelectField`: native selects |
| `JsonSelect2Field`, `Select2Ajax`, `Select2`, `Chosen`, `TagInput` | removed; pick a user with `<input data-picker="url">` |
| `{% deferJS %}`, `{% block js %}`, `form.js`, `window.Abilian` | removed; the scripts are ES modules in `vite/src/` |
| `g.is_manager` | removed — ask `is_site_admin()` or `can_manage(community)` |

`Community.has_permission(user, permission)` no longer raises for anything but MANAGE; it answers all five permissions. `AttachmentsManager.can_create` and `.can_delete` ask CREATE and DELETE rather than both asking WRITE — the same answer under the default role matrix, but now separable by a `PermissionAssignment`.

### Added

- MariaDB support. Listings sort empty values last without `NULLS LAST`, which MariaDB lacks.
- Dependencies upgraded: Flask 3.1, WTForms 3.3, Flask-WTF 1.3, Dramatiq 2.2, SQLAlchemy 1.4.54. Python 3.12 to 3.15 are tested.

### Front end

- Bootstrap and all 115 LESS files replaced by Tailwind v4 and Vite.
- Removed: jQuery, select2, bootstrap-tagsinput, DataTables, CKEditor, RequireJS, twitter typeahead, Hogan, bootstrap-switch, d3 3.5 and nvd3, the flask-assets pipeline, and the Bootstrap compatibility shim.
- No inline scripts or event handlers, and neither `'unsafe-inline'` nor `'unsafe-eval'` for scripts in the Content Security Policy. A normal page loads 97K of JavaScript.
- Charts are uPlot (24K) rather than d3 + nvd3 (147K gzipped); the admin dashboard was rebuilt on correct data.
- Modals are native `<dialog>`; live search is a native combobox.
- Static URLs are versioned and served with a far-future cache.
- `pandas` and `numpy` dropped from the dependencies.

### Fixed

- Selecting rows in a folder offers Download again. The action declared no permission, its check raised on the empty default, and the exception hid the button.
- A server error inside a community shows the error page again rather than a raw 500.
- The translation catalogs compile without errors: the French and Dutch SIRET messages used a placeholder that did not match the source.
- File uploads work again with WTForms 3.3, and downloads are sent without an ETag or a cache lifetime.
- The document views served a folder or document of another community under any community's URL, and crashed on the repository root. Both are now a 404. Access was still checked on the object itself, so nothing was disclosed.
- Saving a calendar event with a description crashed: it called bleach with an argument bleach 6 removed.
- The tag edit page (`/tags/entity/<id>/edit`) crashed on every request.
- An unknown vocabulary in an admin URL is a 404 rather than a 500.
- Forms with a missing field are a 400 rather than a 500: the folder role forms, the admin settings, the group admin's add and remove member, and the folder name check.
- `repr()` of a community membership raised `TypeError`.
- The security debug panel showed `{g.id}` literally instead of ids and emails.
- The wiki page and community tab actions resolve their URL like other actions; a wiki action given a callable URL returned the function itself.
- The antivirus scan of a path given as a string raised `TypeError`.

### Removed

Code that nothing reached, much of it broken:

- The WebDAV interface (`documents/webdav`) and the CMIS AtomPub interface (`documents/cmis`): neither blueprint was registered. CMIS's authentication hook was commented out. `lxml`, used only by CMIS, is no longer a dependency.
- The invite views (`social/views/invites.py`) and their `Invite` model, never imported.
- The entity tag list, add and remove views (`/tags/entity/<id>/list|add|remove`), which crashed on every request.
- Five conversion handlers never registered: Abiword (two), Unoconv, Cloudooo and wvWare.
- `BaseBlobDownload`, `IndexService` and `WhooshIndexService.search_for_class()`.
- A Flask-SQLAlchemy 2 driver override, `apply_driver_hacks`, that has not run since Flask-SQLAlchemy 3.0.
- The GitHub Actions workflow: CI runs on sourcehut.

### Testing

- Playwright browser suite (97 tests) — `make test-e2e`, which now picks free ports rather than hardcoding 8899 and 6399.
- `pytest` no longer needs a Redis running on the machine.
- import-linter contracts keep Flask out of the policy engine and the domain models.
- `make test-postgres-docker` and `make test-mariadb-docker` run the suite against each database in Docker; run `make front` first.
- pyrefly checks against Python 3.12: 768 errors down to 348, and what is left is third-party typing.

## [1.1.16] - 2025-12-4

### Chore
- Update dependencies and SlapOS configuration files
- Update requirements.txt and sync dependencies
- Add requirements_no_dev.txt file

## [1.1.15] - 2025-09-12

### Bug Fixes
- Remove dependency on mmdb-writer and netaddr
- Fix mypy type checking issues

### Chore
- Update dependencies and SlapOS configuration files
- Extensive ruff configuration improvements and formatting
- Update requirements.txt and sync dependencies

### Refactor
- Add comprehensive type annotations
- Cast using strings instead of types
- Modernize code with dataclasses and improved patterns
- Move returns out of else clauses for cleaner code
- Use dataclasses and modernize code patterns

## [1.1.13] - 2024-11-04

### Bug Fixes
- Fix race conditions in task processing
- Update SlapOS configuration files
- Fix CLI commands and missing dependencies
- Fix typing issues and refactoring errors

### Features
- Add nixpacks support for deployment
- Add Nix support for development environment

### Documentation
- Add Architecture Decision Records (ADRs)
- Update roadmap and development documentation
- Add contribution guidelines and build badges
- Improve README and installation guides

### Chore
- Migrate from Poetry to UV package manager
- Remove ClamAV dependency
- Extensive dependency updates
- Improve CI/CD configuration
- Add REUSE compliance for licensing
- Remove unused modules and clean up imports

### Refactor
- Simplify application class with less inheritance
- Refactor services and app setup
- Extensive code modernization and cleanup
- Replace isort with ruff for import sorting
- Add comprehensive type annotations

## [1.1.12] - 2024-05-08

### Documentation
- Add governance documentation
- Update licensing information

### Chore
- Update dependencies
- Improve REUSE compliance

## [1.1.11] - 2024-05-06

### Features
- Add Nix support for development environment

### Chore
- Extensive dependency updates
- Protect secrets in configuration
- Code formatting improvements

## [1.1.10] - 2024-04-25

### Documentation
- Update TODO list

### Chore
- Add type annotations
- Multiple dependency updates

## [1.1.9] - 2024-04-04

### Chore
- Dependency updates

## [1.1.8] - 2024-04-04

### Bug Fixes
- Fix imports for SQLAlchemy 2.x compatibility

### Chore
- Update html2text dependency
- Modernize Flask-SQLAlchemy imports
- Code cleanup and dependency updates
- Silence ruff warnings and improve configuration

## [1.1.7] - 2024-03-27

### Chore
- Remove unused tailwind dependency

## [1.1.6] - 2024-03-27

### Bug Fixes
- Fix error on forum attachment uploads
- Fix "FolderishModel not mapped" test issue

### Refactor
- Remove unused code: BaseCriterion, TextSearchCriterion, TextCriterion, TagCriterion

### Chore
- Update dependencies and ruff configuration

## [1.1.2, 1.1.3, 1.1.4 and 1.1.5] - 2024-03-26

- Bugfix: fix live-search

## [1.1.2] - 2024-03-25

- Temp fix: deactivate live-search to fix issue on rich text editor

## [1.1.1] - 2024-03-25

- Cleanup "sysinfo" code.
- Cleanup imports
- Update PyPI metadata


## [1.1.0] - 2024-03-23

- Dropped support for Python < 3.10
- Upgrade many dependencies
- Switch from Celery to Dramatiq

## [1.0.5]

### Bug Fixes

- Adapt `_vocabularies()` function to `sqlalchemy` v1.3.24.
- Monkeypatch tests for `dramatiq` use (forum, wiki, communities, documents).
- If root user (user 0) not present, create it during initialization.
- Make sure only one LibreOffice process is running at any time to fix conversion failure (via locking).
- Better detection of `lessc`, permit to configure its path with `FLASK_LESS_BIN`.

### Continuous Integration

- Update pre-commit dependencies.
- Ensure `pip_audit` is updated in `tox.ini`.
- Update `adt` command in `tox.ini` (adt security-check -> adt audit).
- Remove `git-cliff`.

### Documentation

- Add `example_config` folder with step by step install procedure.
- Add Nua config example.
- Add SlapOS config example.

### Features

- Task scheduler crontab can be configured through `flask.config` (or `.env`).

### Refactor

- Update Python to version 3.12.
- Move logging system to `Loguru`.
- Complete removal of `Celery`, use now `Dramatiq` task manager.
- `Dramatiq` configured with: `flask-dramatiq`, `dramatiq-abort`, `apscheduler`.
- Add `honcho` dependency, provide a default `Procfile`.
- Provide a `.env` example (named `dot_env.example`).
- Provide an explicit `wsgi.py` file in extranet package.
- Permit flask configuration from environment, using `.from_prefixed_env()`.
- Update dependencies.

## [1.0.2] - 2023-10-04

### Bug Fixes

- Remove duplicate dependency.
- App.json was malformed.

### Documentation

- Update README (esp. install procedure).
- Add "npm install" step.
- Start using git-cliff.

### Refactor

- Simplify configuration management.

## [1.0.1] - 2023-06-06

### Bug Fixes

- Downgrade SQLAlchemy to 1.2.* to workaround some bugs.
- Use env variables for prod too.
- Workaround production bug.
- Celery config.
- Celery fixes.
- Celery debug
- Add missing dependency on toml.
- Remove debug instruction.
- Don't fail too hard when attachment is not available.
- Run all tests.
- Typing issue.
- Html.
- Revert tailwind experiment.
- Work under Python 3.11.
- Use new keyword for tox.

### Continuous Integration

- Add GH workflow config.
- Circleci config.
- Add missing safety module.
- Config (fix 'safety' target)
- Silence all flake8 warnings.
- Debug CI failure.
- Faster and cleaner tox config.
- Add safety check to default tox target.
- Don't use cache.
- Fix failure on Circle.
- Sourcehut config.
- Try using Alpine
- Alpine tweak.
- Tweak alpine and add ubuntu.
- Fix ubuntu build (?)
- Alpine fix
- Fix builds (?)
- Change task order.
- Another fix.
- Another fix.
- Update CircleCI and tox scripts.
- Don't run "safety" job for now.
- Fix tox config.
- Fix github action config.
- Another fix

### DevOps/Deployment

- Try to deploy on Heroku.
- Not need for setup.py
- Workaround platform issue.
- Remove debug code.

### Documentation

- Add a TODO.

### Features

- Add '-y' option to dropdb.
- Start dockerizing.

### Refactor

- Cleanup imports.
- Fix some typing issues.
- Cleanup / typing.
- Import the future (annotations)
- Remove unneeded injected arg.
- We don't need these injections.
- More deprecation updates.
- Upgrade celery and fix issues.
- Configuration + celery
- Simplify celery tasks.
- Modernize annotations (Python 3.8+)
- Simplify tests fixtures.
- Cleanup imports.
- Modernize (use `super()`).
- Rename "repository" service to "blob_store".
- Rename blob storage service + modernize tests.
- Rename class.
- Fix some warnings.
- Remove unneeded arguments.
- Add flask-tailwind files.
- Remove old IE support (was broken anyway)
- Remove deprecated macros.
- Use honcho.
- Drop python3.8 support and test against py3.11.
- Use contextlib.suppress.
- Simplify if statements.
- Use f-strings

### CI

- Ci lint build

### Misc

- Investigate failing test.

<!-- generated by git-cliff -->
