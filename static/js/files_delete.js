(() => {
  "use strict";

  const F = window.Files;
  if (!F) return;

  let overlay = null;
  let messageEl = null;
  let errorBox = null;
  let cancelButton = null;
  let confirmButton = null;
  let current = null;
  let busy = false;

  function isOpen() {
    return Boolean(overlay) && !overlay.classList.contains("hidden");
  }

  function closeDialog() {
    if (busy) return;
    current = null;
    overlay.classList.add("hidden");
    overlay.classList.remove("flex");
  }

  function toast(text) {
    const node = F.el(
      "div",
      "fixed bottom-6 right-6 z-[60] flex max-w-sm items-center gap-2 rounded-xl border border-green-200 bg-green-50 px-4 py-3 text-sm font-medium text-green-700 shadow-lg"
    );
    node.setAttribute("role", "status");
    node.append(F.icon("circle-check", "h-4 w-4 shrink-0"), document.createTextNode(text));
    document.body.append(node);
    if (window.lucide) window.lucide.createIcons();
    setTimeout(() => node.remove(), 3500);
  }

  async function confirmDelete() {
    if (!current || busy) return;
    const file = current;
    busy = true;
    confirmButton.disabled = true;
    cancelButton.disabled = true;
    errorBox.classList.add("hidden");
    try {
      await F.api(`/${file.id}`, { method: "DELETE" });
      busy = false;
      closeDialog();
      F.removeFile(file.id);
      toast(`"${file.original_filename}" was deleted.`);
    } catch (error) {
      errorBox.textContent = error instanceof Error ? error.message : "Could not delete the file.";
      errorBox.classList.remove("hidden");
    } finally {
      busy = false;
      confirmButton.disabled = false;
      cancelButton.disabled = false;
    }
  }

  function ensureDialog() {
    if (overlay) return;

    overlay = F.el("div", "fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/50 p-4");
    overlay.setAttribute("role", "alertdialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-labelledby", "delete-file-heading");

    const panel = F.el("div", "relative flex w-full max-w-md gap-4 rounded-2xl bg-white p-6 shadow-xl");

    const badge = F.el("span", "flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-red-50 text-red-500");
    badge.append(F.icon("trash-2", "h-5 w-5"));

    const content = F.el("div", "min-w-0 flex-1");
    const heading = F.el("h3", "text-lg font-semibold text-slate-900", "Delete File");
    heading.id = "delete-file-heading";
    messageEl = F.el("p", "mt-2 break-words text-sm text-slate-500", "");
    errorBox = F.el("div", "mt-3 hidden rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700");
    errorBox.setAttribute("role", "alert");

    const buttons = F.el("div", "mt-5 flex justify-end gap-2");
    cancelButton = F.el(
      "button",
      "rounded-lg border border-slate-200 px-4 py-2.5 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-50 disabled:opacity-60",
      "Cancel"
    );
    cancelButton.type = "button";
    cancelButton.addEventListener("click", closeDialog);

    confirmButton = F.el(
      "button",
      "rounded-lg bg-red-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-red-700 disabled:opacity-60",
      "Delete"
    );
    confirmButton.type = "button";
    confirmButton.addEventListener("click", confirmDelete);

    buttons.append(cancelButton, confirmButton);
    content.append(heading, messageEl, errorBox, buttons);

    const closeButton = F.el("button", "absolute right-4 top-4 text-slate-400 transition-colors hover:text-slate-700");
    closeButton.type = "button";
    closeButton.setAttribute("aria-label", "Close");
    closeButton.append(F.icon("x", "h-5 w-5"));
    closeButton.addEventListener("click", closeDialog);

    panel.append(badge, content, closeButton);
    overlay.append(panel);
    document.body.append(overlay);

    overlay.addEventListener("click", (event) => {
      if (event.target === overlay) closeDialog();
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && isOpen()) closeDialog();
    });

    if (window.lucide) window.lucide.createIcons();
  }

  F.remove = (file) => {
    if (!file.can_delete) return;
    ensureDialog();
    current = file;
    messageEl.textContent = `Are you sure you want to delete "${file.original_filename}"? This action cannot be undone.`;
    errorBox.classList.add("hidden");
    errorBox.textContent = "";
    overlay.classList.remove("hidden");
    overlay.classList.add("flex");
    cancelButton.focus();
  };
})();