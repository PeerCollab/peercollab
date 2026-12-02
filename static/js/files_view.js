(() => {
  "use strict";

  const F = window.Files;
  if (!F) return;

  const downloading = new Set();

  function saveBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  F.download = async (file) => {
    if (downloading.has(file.id)) return;
    downloading.add(file.id);
    F.clearError();
    try {
      const { blob } = await F.apiBlob(`/${file.id}/download`);
      saveBlob(blob, file.original_filename);
    } catch (error) {
      F.showError(error instanceof Error ? error.message : "Could not download the file.");
    } finally {
      downloading.delete(file.id);
    }
  };

  let overlay = null;
  let titleEl = null;
  let metaEl = null;
  let viewer = null;
  let current = null;
  let objectUrl = null;
  let requestId = 0;

  function clearViewer() {
    if (objectUrl) {
      URL.revokeObjectURL(objectUrl);
      objectUrl = null;
    }
    viewer.replaceChildren();
  }

  function showViewerMessage(text, isError) {
    viewer.replaceChildren(F.el("p", `text-sm ${isError ? "text-red-600" : "text-slate-400"}`, text));
  }

  function closePreview() {
    requestId += 1;
    current = null;
    clearViewer();
    overlay.classList.add("hidden");
    overlay.classList.remove("flex");
  }

  function ensureOverlay() {
    if (overlay) return;

    overlay = F.el("div", "fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/60 p-4");
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-label", "File preview");

    const panel = F.el("div", "flex max-h-[92vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl bg-white shadow-xl");

    const header = F.el("div", "flex items-center justify-between gap-3 border-b border-slate-100 px-5 py-3");
    const heading = F.el("div", "min-w-0");
    titleEl = F.el("h3", "truncate text-base font-semibold text-slate-900", "");
    metaEl = F.el("p", "text-xs text-slate-400", "");
    heading.append(titleEl, metaEl);

    const actions = F.el("div", "flex shrink-0 items-center gap-2");
    const downloadButton = F.el(
      "button",
      "inline-flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-50"
    );
    downloadButton.type = "button";
    downloadButton.append(F.icon("download", "h-4 w-4"), document.createTextNode("Download"));
    downloadButton.addEventListener("click", () => {
      if (current) F.download(current);
    });

    const closeButton = F.el("button", "rounded-lg p-2 text-slate-400 transition-colors hover:text-slate-700");
    closeButton.type = "button";
    closeButton.setAttribute("aria-label", "Close preview");
    closeButton.append(F.icon("x", "h-5 w-5"));
    closeButton.addEventListener("click", closePreview);

    actions.append(downloadButton, closeButton);
    header.append(heading, actions);

    viewer = F.el("div", "flex min-h-[16rem] flex-1 items-center justify-center overflow-auto bg-slate-50 p-4");
    panel.append(header, viewer);
    overlay.append(panel);
    document.body.append(overlay);

    overlay.addEventListener("click", (event) => {
      if (event.target === overlay) closePreview();
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !overlay.classList.contains("hidden")) closePreview();
    });

    if (window.lucide) window.lucide.createIcons();
  }

  F.preview = async (file) => {
    ensureOverlay();
    const myRequest = ++requestId;
    current = file;
    titleEl.textContent = file.original_filename;
    metaEl.textContent = F.formatSize(file.file_size);
    clearViewer();
    showViewerMessage("Loading preview...", false);
    overlay.classList.remove("hidden");
    overlay.classList.add("flex");

    try {
      const { blob } = await F.apiBlob(`/${file.id}/preview`);
      if (myRequest !== requestId) return;

      clearViewer();
      objectUrl = URL.createObjectURL(blob);

      if (F.fileTypeInfo(file.original_filename).ext === ".pdf") {
        const frame = F.el("iframe", "h-[75vh] w-full rounded-lg bg-white");
        frame.title = file.original_filename;
        frame.src = objectUrl;
        viewer.append(frame);
      } else {
        const image = F.el("img", "max-h-[75vh] max-w-full rounded-lg object-contain");
        image.alt = file.original_filename;
        image.onerror = () => showViewerMessage("This image can't be displayed.", true);
        image.src = objectUrl;
        viewer.append(image);
      }
    } catch (error) {
      if (myRequest !== requestId) return;
      showViewerMessage(error instanceof Error ? error.message : "Could not load the preview.", true);
    }
  };
})();