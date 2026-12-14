// Small behaviours declared in the markup, for the pages that used to carry an
// inline handler for each of them.

/* <select data-autosubmit>, or a date: choosing a value posts the form. */
document.addEventListener("change", (event) => {
  if (event.target.matches("[data-autosubmit]")) {
    event.target.form.submit();
  }
});

/* <input type="checkbox" data-select-all="name">: ticks or unticks every box of that
   name in its table, wherever their form is. */
document.addEventListener("change", (event) => {
  const all = event.target.closest("[data-select-all]");
  if (!all) return;
  const name = all.dataset.selectAll;
  all
    .closest("table")
    .querySelectorAll(`input[type="checkbox"][name="${name}"]`)
    .forEach((box) => {
      box.checked = all.checked;
    });
});

/* data-no-enter on a container: Enter in a text box does not submit the form. */
document.addEventListener("keydown", (event) => {
  if (
    event.key === "Enter" &&
    event.target.matches('input[type="text"], input[type="password"]') &&
    event.target.closest("[data-no-enter]")
  ) {
    event.preventDefault();
  }
});

/* A message's close button: shown here, since only here does it work. */
document.querySelectorAll("[data-dismiss][hidden]").forEach((button) => {
  button.hidden = false;
});

/* <button data-copy="text" data-copied="Copied" hidden>: copies its text, then says
   so in its label. Shown only where the browser lets a page write the clipboard. */
if (navigator.clipboard) {
  document.querySelectorAll("[data-copy][hidden]").forEach((button) => {
    button.hidden = false;
    button.addEventListener("click", async () => {
      await navigator.clipboard.writeText(button.dataset.copy);
      button.querySelector("span").textContent = button.dataset.copied;
    });
  });
}

document.addEventListener("click", (event) => {
  const dismiss = event.target.closest("[data-dismiss]");
  if (dismiss) {
    // The focus was on the button that goes: the next message's, or else the page's
    // content, takes it, rather than the start of the page.
    const alert = dismiss.closest(".abl-alert");
    const next = alert.nextElementSibling?.querySelector("[data-dismiss]");
    alert.remove();
    if (next) {
      next.focus();
    } else {
      const content = document.getElementById("content");
      content?.setAttribute("tabindex", "-1");
      content?.focus();
    }
    return;
  }
});

/* data-drop-files on a container: files dropped on it go to its file input, as if
   picked there, or to the input of the dialog it names (data-drop-files="#id"),
   which opens. Its [data-drop-hint], hidden without this script, says so. */
const dropZones = document.querySelectorAll("[data-drop-files]");
dropZones.forEach((zone) => {
  zone.querySelectorAll("[data-drop-hint][hidden]").forEach((hint) => {
    hint.hidden = false;
  });
});

function dropTarget(event) {
  if (!event.dataTransfer?.types.includes("Files")) return null;
  const zone = event.target.closest?.("[data-drop-files]");
  if (!zone) return null;
  const owner = zone.dataset.dropFiles
    ? document.querySelector(zone.dataset.dropFiles)
    : zone;
  const input = owner?.querySelector('input[type="file"]:not(:disabled)');
  return input ? { zone, owner, input } : null;
}

// Added to what the input holds, if it takes several: a second drop adds files.
function giveFiles(input, files) {
  const chosen = input.multiple
    ? [...input.files, ...files]
    : files.slice(0, 1);
  const transfer = new DataTransfer();
  chosen.forEach((file) => transfer.items.add(file));
  input.files = transfer.files;
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

if (dropZones.length) {
  document.addEventListener("dragover", (event) => {
    if (!event.dataTransfer?.types.includes("Files")) return;
    // Missed, a drop would open the file in place of the page, and lose the form.
    event.preventDefault();
    const target = dropTarget(event);
    event.dataTransfer.dropEffect = target ? "copy" : "none";
    target?.zone.toggleAttribute("data-dragover", true);
  });

  document.addEventListener("dragleave", (event) => {
    const zone = event.target.closest?.("[data-drop-files]");
    if (zone && !zone.contains(event.relatedTarget)) {
      zone.removeAttribute("data-dragover");
    }
  });

  document.addEventListener("drop", (event) => {
    if (!event.dataTransfer?.types.includes("Files")) return;
    event.preventDefault();
    const target = dropTarget(event);
    if (!target) return;
    target.zone.removeAttribute("data-dragover");
    if (target.owner instanceof HTMLDialogElement && !target.owner.open) {
      target.owner.showModal();
      target.owner.dispatchEvent(new Event("modal:open"));
    }
    giveFiles(target.input, Array.from(event.dataTransfer.files));
  });
}
