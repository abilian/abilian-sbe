# Copyright (c) 2026, Abilian SAS

"""Files dropped from a file manager go where a picker would have put them: the
forum's uploader, a folder's upload dialog, a wiki page's form."""

from __future__ import annotations

from typing import TYPE_CHECKING

from playwright.sync_api import expect

if TYPE_CHECKING:
    from conftest import JSErrors
    from playwright.sync_api import Page

COMMUNITY = "e2e-community"


def _drop(page: Page, selector: str, *names: str) -> None:
    """Drag files named `names` over the element, and drop them."""
    transfer = page.evaluate_handle(
        """names => {
            const transfer = new DataTransfer();
            for (const name of names) {
                transfer.items.add(new File(["dropped"], name, { type: "text/plain" }));
            }
            return transfer;
        }""",
        list(names),
    )
    zone = page.locator(selector).first
    zone.dispatch_event("dragover", {"dataTransfer": transfer})
    zone.dispatch_event("drop", {"dataTransfer": transfer})


def test_files_dropped_on_a_message_are_attached(
    logged_in: Page, base_url: str, js_errors: JSErrors
) -> None:
    page = logged_in
    page.goto(
        f"{base_url}/communities/{COMMUNITY}/forum/new_thread/",
        wait_until="networkidle",
    )
    page.fill("#title", "A thread with dropped files")
    editor = page.locator(".richtext-content .ProseMirror")
    editor.click()
    editor.press_sequentially("Dropped, not picked.")

    expect(page.locator(".sbe-uploader [data-drop-hint]")).to_be_visible()
    _drop(page, ".sbe-uploader", "dropped-one.txt", "dropped-two.txt")
    expect(
        page.locator('#edit-form input[type="hidden"][name="attachments"]')
    ).to_have_count(2, timeout=10_000)
    page.locator('#edit-form button[value="create"]').click()
    page.wait_for_load_state("networkidle")

    for name in ("dropped-one.txt", "dropped-two.txt"):
        expect(page.get_by_role("link", name=name).first).to_be_visible()
    js_errors.assert_clean("dropping files on a message")


def test_files_dropped_on_a_folder_open_its_upload_dialog(
    logged_in: Page, base_url: str, js_errors: JSErrors
) -> None:
    page = logged_in
    page.goto(f"{base_url}/communities/{COMMUNITY}/docs/", wait_until="networkidle")

    _drop(page, 'form[name="folder-listing"]', "dropped-into-folder.txt")
    dialog = page.locator("#modal-upload-files")
    expect(dialog).to_be_visible()
    # A second drop, on the dialog, adds to the selection.
    _drop(page, "#modal-upload-files [data-drop-files]", "dropped-second.txt")
    expect(dialog.locator(".js-files li")).to_have_count(2)
    dialog.locator(".js-upload").click()
    page.wait_for_load_state("networkidle")

    listing = page.locator("#objects-table")
    expect(listing).to_contain_text("dropped-into-folder.txt", timeout=10_000)
    expect(listing).to_contain_text("dropped-second.txt")
    js_errors.assert_clean("dropping files on a folder")


def test_files_dropped_on_a_wiki_page_form_are_added(
    logged_in: Page, base_url: str, js_errors: JSErrors
) -> None:
    page = logged_in
    page.goto(f"{base_url}/communities/{COMMUNITY}/wiki/new", wait_until="networkidle")
    page.fill("#title", "A page with dropped files")
    page.fill("#body_src", "Its files were dropped.")

    _drop(page, "[data-drop-files]", "wiki-first.txt")
    _drop(page, "[data-drop-files]", "wiki-second.txt")
    files = page.locator('input[type="file"][name="attachments"]')
    assert files.evaluate("input => input.files.length") == 2
    page.locator('button[name="__action"][value="create"]').click()
    page.wait_for_load_state("networkidle")

    for name in ("wiki-first.txt", "wiki-second.txt"):
        expect(page.get_by_text(name).first).to_be_visible()
    js_errors.assert_clean("dropping files on a wiki page's form")


def test_a_drop_beside_the_zone_leaves_the_page_alone(
    logged_in: Page, base_url: str, js_errors: JSErrors
) -> None:
    """Not cancelled, a drop beside the zone makes the browser open the file in
    place of the page, and the form typed so far is lost."""
    page = logged_in
    page.goto(
        f"{base_url}/communities/{COMMUNITY}/forum/new_thread/",
        wait_until="networkidle",
    )
    page.fill("#title", "Typed before the drop")

    # dispatchEvent answers false when a listener cancelled the event.
    over_passed, effect, drop_passed = page.evaluate(
        """() => {
            const transfer = new DataTransfer();
            transfer.items.add(new File(["missed"], "missed.txt", { type: "text/plain" }));
            const beside = document.querySelector("#title");
            const fire = (type) => beside.dispatchEvent(
                new DragEvent(type, { bubbles: true, cancelable: true, dataTransfer: transfer }),
            );
            const overPassed = fire("dragover");
            return [overPassed, transfer.dropEffect, fire("drop")];
        }"""
    )

    assert (over_passed, drop_passed) == (False, False)
    assert effect == "none"
    expect(page.locator("#title")).to_have_value("Typed before the drop")
    expect(
        page.locator('#edit-form input[type="hidden"][name="attachments"]')
    ).to_have_count(0)
    js_errors.assert_clean("a drop beside the zone")
