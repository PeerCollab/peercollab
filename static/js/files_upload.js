(() => {
  "use strict";

  const F = window.Files;
  const dropzone = document.getElementById("dropzone");
  const input = document.getElementById("file-input");
  const uploadButton = document.getElementById("upload-button");
  const queueBox = document.getElementById("upload-queue");
  if (!F || !dropzone || !input || !uploadButton || !queueBox) return;

  const token = localStorage.getItem("access_token");

  const MAX_FILE_SIZE = 10 * 1024 * 1024;
  const BLOCKED_EXTENSIONS = new Set([
    ".exe", ".bat", ".cmd", ".com", ".msi", ".scr", ".pif", ".sh", ".bash",
    ".ps1", ".vbs", ".vbe", ".jar", ".dll", ".apk", ".reg", ".lnk", ".hta",
    ".cpl", ".wsf",
  ]);

  const style = document.createElement("style");
  style.textContent = ".dropzone-active { border-color: #7C5CFC !important; background: #EFEBFF !important; }";
  document.head.append(style);

  const waiting = [];
  let uploading = false;

  function getExtension(name) {
    const dot = name.lastIndexOf(".");
    return dot > 0 ? name.slice(dot).toLowerCase() : "";
  }

  function validate(file) {
    if (BLOCKED_EXTENSIONS.has(getExtension(file.name))) return "File type not supported.";
    if (file.size === 0) return "The file is empty.";
    if (file.size > MAX_FILE_SIZE) return "File size exceeds the allowed limit.";
    return null;
  }

  function createRow(file, hideSize) {
    const info = F.fileTypeInfo(file.name);
    const row = F.el("div", "rounded-lg border border-slate-200 bg-white px-4 py-3");

    const top = F.el("div", "flex items-center gap-3");
    const name = F.el("span", "min-w-0 flex-1 truncate text-sm font-medium text-slate-800", file.name);
    name.title = file.name;
    const size = F.el("span", "shrink-0 text-xs text-slate-400", hideSize ? "" : F.formatSize(file.size));
    const status = F.el("span", "shrink-0 text-xs font-medium text-slate-500", "");
    const button = F.el("button", "shrink-0 text-slate-400 transition-colors hover:text-slate-700");
    button.type = "button";
    button.setAttribute("aria-label", "Cancel upload");
    button.append(F.icon("x", "h-4 w-4"));
    top.append(F.icon(info.icon, `h-5 w-5 shrink-0 ${info.iconClass}`), name, size, status, button);

    const message = F.el("p", "mt-1 hidden text-xs font-medium text-red-600");
    const track = F.el("div", "mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-100");
    const bar = F.el("div", "h-full rounded-full bg-brand-600 transition-all");
    bar.style.width = "0%";
    track.append(bar);

    row.append(top, message, track);
    queueBox.append(row);
    if (window.lucide) window.lucide.createIcons();
    return { row, status, message, track, bar, button };
  }

  function setStatus(item, text, tone) {
    item.ui.status.textContent = text;
    item.ui.status.className = `shrink-0 text-xs font-medium ${tone}`;
  }

  function showFailure(item, text) {
    item.ui.row.className = "rounded-lg border border-red-200 bg-red-50 px-4 py-3";
    item.ui.track.classList.add("hidden");
    item.ui.status.textContent = "";
    item.ui.message.textContent = text;
    item.ui.message.classList.remove("hidden");
    item.ui.button.setAttribute("aria-label", "Dismiss");
    item.ui.button.onclick = () => item.ui.row.remove();
  }

  function showSuccess(item, saved) {
    F.addFile(saved);
    item.ui.bar.style.width = "100%";
    setStatus(item, "Uploaded", "text-green-600");
    item.ui.button.classList.add("hidden");
    setTimeout(() => item.ui.row.remove(), 2500);
  }

  function cancelItem(item) {
    const index = waiting.indexOf(item);
    if (index !== -1) {
      waiting.splice(index, 1);
      item.ui.row.remove();
    } else if (item.xhr) {
      item.xhr.abort();
    }
  }

  function upload(item) {
    return new Promise((resolve) => {
      const xhr = new XMLHttpRequest();
      item.xhr = xhr;
      xhr.open("POST", `/api/projects/${encodeURIComponent(F.projectId)}/files`);
      xhr.setRequestHeader("Authorization", `Bearer ${token}`);
      xhr.responseType = "json";

      xhr.upload.onprogress = (event) => {
        if (!event.lengthComputable) return;
        const percent = Math.round((event.loaded / event.total) * 100);
        item.ui.bar.style.width = `${percent}%`;
        setStatus(item, percent >= 100 ? "Saving..." : `${percent}%`, "text-slate-500");
      };

      xhr.onload = () => {
        if (xhr.status === 401) {
          window.location.replace("/auth/login");
        } else if (xhr.status >= 200 && xhr.status < 300) {
          showSuccess(item, xhr.response);
        } else {
          const detail = xhr.response && typeof xhr.response.detail === "string" ? xhr.response.detail : null;
          showFailure(item, detail || "Upload failed. Please try again.");
        }
        resolve();
      };
      xhr.onerror = () => {
        showFailure(item, "Upload failed. Check your connection and try again.");
        resolve();
      };
      xhr.onabort = () => {
        showFailure(item, "Upload cancelled.");
        resolve();
      };

      const data = new FormData();
      data.append("file", item.file);
      setStatus(item, "0%", "text-slate-500");
      item.ui.button.onclick = () => cancelItem(item);
      xhr.send(data);
    });
  }

  async function processQueue() {
    if (uploading) return;
    uploading = true;
    while (waiting.length) {
      await upload(waiting.shift());
    }
    uploading = false;
  }

  function addFiles(files) {
    F.clearError();
    files.forEach((file) => {
      const item = { file, ui: createRow(file, false), xhr: null };
      item.ui.button.onclick = () => cancelItem(item);
      const problem = validate(file);
      if (problem) {
        showFailure(item, problem);
        return;
      }
      setStatus(item, "Waiting...", "text-slate-400");
      waiting.push(item);
    });
    processQueue();
  }

  function showNotice(name, text) {
    const item = { ui: createRow({ name, size: 0 }, true) };
    showFailure(item, text);
  }

  const openPicker = () => input.click();
  uploadButton.addEventListener("click", openPicker);
  dropzone.addEventListener("click", openPicker);
  dropzone.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      openPicker();
    }
  });
  input.addEventListener("change", () => {
    const chosen = Array.from(input.files);
    input.value = "";
    if (chosen.length) addFiles(chosen);
  });


  const hasFiles = (event) =>
    Boolean(event.dataTransfer) && Array.from(event.dataTransfer.types || []).includes("Files");

  function filesFromDrop(dataTransfer) {
    const files = [];
    const folders = [];
    if (dataTransfer.items && dataTransfer.items.length) {
      Array.from(dataTransfer.items).forEach((entryItem) => {
        if (entryItem.kind !== "file") return;
        const entry = typeof entryItem.webkitGetAsEntry === "function" ? entryItem.webkitGetAsEntry() : null;
        if (entry && entry.isDirectory) folders.push(entry.name);
        else {
          const file = entryItem.getAsFile();
          if (file) files.push(file);
        }
      });
    } else {
      files.push(...Array.from(dataTransfer.files));
    }
    return { files, folders };
  }

  ["dragenter", "dragover"].forEach((type) => {
    dropzone.addEventListener(type, (event) => {
      if (!hasFiles(event)) return;
      event.preventDefault();
      dropzone.classList.add("dropzone-active");
    });
  });
  dropzone.addEventListener("dragleave", (event) => {
    if (!dropzone.contains(event.relatedTarget)) dropzone.classList.remove("dropzone-active");
  });
  dropzone.addEventListener("drop", (event) => {
    if (!hasFiles(event)) return;
    event.preventDefault();
    dropzone.classList.remove("dropzone-active");
    const { files, folders } = filesFromDrop(event.dataTransfer);
    folders.forEach((name) => showNotice(name, "Folders can't be uploaded. Select files instead."));
    if (files.length) addFiles(files);
  });

  window.addEventListener("dragover", (event) => {
    if (hasFiles(event) && !dropzone.contains(event.target)) event.preventDefault();
  });
  window.addEventListener("drop", (event) => {
    if (hasFiles(event) && !dropzone.contains(event.target)) event.preventDefault();
  });
})();