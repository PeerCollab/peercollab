(() => {
  "use strict";

  const workspace = document.getElementById("project-workspace");
  const body = document.getElementById("files-body");
  if (!workspace || !body) return;

  const projectId = workspace.dataset.projectId;
  const token = localStorage.getItem("access_token");
  if (!token) {
    window.location.replace("/auth/login");
    return;
  }

  const tableWrap = document.getElementById("files-table-wrap");
  const loading = document.getElementById("files-loading");
  const empty = document.getElementById("files-empty");
  const emptyTitle = document.getElementById("files-empty-title");
  const emptyText = document.getElementById("files-empty-text");
  const errorBox = document.getElementById("files-error");
  const searchInput = document.getElementById("file-search");

  const state = { files: [], search: "" };

  const PREVIEWABLE = new Set([".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf"]);

  const TYPE_GROUPS = [
    { exts: [".pdf"], icon: "file-text", iconClass: "text-red-500", badge: "bg-red-50 text-red-600" },
    { exts: [".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"], icon: "image", iconClass: "text-sky-500", badge: "bg-sky-50 text-sky-600" },
    { exts: [".doc", ".docx", ".odt", ".rtf"], icon: "file-text", iconClass: "text-blue-600", badge: "bg-violet-50 text-violet-600" },
    { exts: [".xls", ".xlsx", ".csv", ".ods"], icon: "file-spreadsheet", iconClass: "text-green-600", badge: "bg-green-50 text-green-600" },
    { exts: [".ppt", ".pptx", ".odp"], icon: "presentation", iconClass: "text-orange-500", badge: "bg-orange-50 text-orange-600" },
    { exts: [".txt", ".md", ".log"], icon: "file-text", iconClass: "text-slate-500", badge: "bg-slate-100 text-slate-600" },
    {
      exts: [".js", ".ts", ".py", ".java", ".c", ".cpp", ".cs", ".html", ".css", ".json", ".xml", ".sql", ".php", ".go", ".rb"],
      icon: "file-code", iconClass: "text-slate-600", badge: "bg-slate-100 text-slate-600",
    },
    { exts: [".zip", ".rar", ".7z", ".tar", ".gz"], icon: "file-archive", iconClass: "text-amber-500", badge: "bg-amber-50 text-amber-600" },
    { exts: [".mp3", ".wav", ".ogg", ".m4a"], icon: "file-audio", iconClass: "text-pink-500", badge: "bg-pink-50 text-pink-600" },
    { exts: [".mp4", ".mov", ".avi", ".mkv", ".webm"], icon: "file-video", iconClass: "text-indigo-500", badge: "bg-indigo-50 text-indigo-600" },
  ];

  function showError(message) {
    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
  }

  function clearError() {
    errorBox.textContent = "";
    errorBox.classList.add("hidden");
  }

  async function request(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: { Authorization: `Bearer ${token}`, ...(options.headers || {}) },
    });
    if (response.status === 401) {
      window.location.replace("/auth/login");
      throw new Error("Your session has expired.");
    }
    if (!response.ok) {
      const data = await response.json().catch(() => null);
      const detail = data && data.detail;
      throw new Error(typeof detail === "string" ? detail : "Something went wrong. Please try again.");
    }
    return response;
  }

  const filesUrl = (path) => `/api/projects/${encodeURIComponent(projectId)}/files${path}`;

  async function api(path, options) {
    const response = await request(filesUrl(path), options);
    return response.status === 204 ? null : response.json();
  }

  async function apiBlob(path) {
    const response = await request(filesUrl(path));
    return { blob: await response.blob(), response };
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function icon(name, className) {
    const node = document.createElement("i");
    node.setAttribute("data-lucide", name);
    node.className = className;
    return node;
  }

  function getExtension(filename) {
    const dot = filename.lastIndexOf(".");
    return dot > 0 ? filename.slice(dot).toLowerCase() : "";
  }

  function fileTypeInfo(filename) {
    const ext = getExtension(filename);
    const group = TYPE_GROUPS.find((item) => item.exts.includes(ext));
    return {
      ext,
      label: ext ? ext.slice(1).toUpperCase() : "FILE",
      icon: group ? group.icon : "file",
      iconClass: group ? group.iconClass : "text-slate-400",
      badge: group ? group.badge : "bg-slate-100 text-slate-600",
      previewable: PREVIEWABLE.has(ext),
    };
  }

  function formatSize(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) {
      const kb = Math.round(bytes / 1024);
      if (kb < 1024) return `${kb} KB`;
    }
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  function formatDate(value) {
    const date = new Date(value);
    return Number.isNaN(date.getTime())
      ? ""
      : new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(date);
  }

  function initials(name) {
    return (name || "?").trim().charAt(0).toUpperCase();
  }

  const menu = el("div", "fixed z-40 hidden w-44 rounded-xl border border-slate-200 bg-white py-1 shadow-lg");
  menu.setAttribute("role", "menu");
  document.body.append(menu);
  let menuButton = null;

  function isMenuOpen() {
    return !menu.classList.contains("hidden");
  }

  function closeMenu() {
    menu.classList.add("hidden");
    menuButton = null;
  }

  function openMenu(file, button) {
    const info = fileTypeInfo(file.original_filename);
    const items = [];
    if (info.previewable) items.push({ label: "Preview", icon: "eye", action: "preview" });
    items.push({ label: "Download", icon: "download", action: "download" });
    if (file.can_delete) items.push({ label: "Delete", icon: "trash-2", action: "remove", danger: true });

    menu.replaceChildren(
      ...items.map((item) => {
        const option = el(
          "button",
          `flex w-full items-center gap-2.5 px-4 py-2 text-left text-sm transition-colors ${
            item.danger ? "text-red-600 hover:bg-red-50" : "text-slate-700 hover:bg-slate-50"
          }`
        );
        option.type = "button";
        option.setAttribute("role", "menuitem");
        option.append(icon(item.icon, "h-4 w-4"), document.createTextNode(item.label));
        option.addEventListener("click", () => {
          closeMenu();
          const handler = window.Files && window.Files[item.action];
          if (typeof handler === "function") handler(file);
        });
        return option;
      })
    );
    if (window.lucide) window.lucide.createIcons();

    menu.classList.remove("hidden");
    const rect = button.getBoundingClientRect();
    let top = rect.bottom + 4;
    if (top + menu.offsetHeight > window.innerHeight - 8) top = Math.max(8, rect.top - menu.offsetHeight - 4);
    menu.style.top = `${top}px`;
    menu.style.right = `${Math.max(8, window.innerWidth - rect.right)}px`;
    menuButton = button;
  }

  document.addEventListener("click", (event) => {
    if (isMenuOpen() && !menu.contains(event.target) && !event.target.closest("[data-menu-button]")) closeMenu();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && isMenuOpen()) closeMenu();
  });
  window.addEventListener("resize", closeMenu);
  document.addEventListener("scroll", closeMenu, true);

  function buildRow(file) {
    const info = fileTypeInfo(file.original_filename);
    const row = el("tr", "hover:bg-slate-50/60");
    row.dataset.fileId = file.id;

    const nameCell = el("td", "px-4 py-3");
    const nameWrap = el("div", "flex min-w-0 items-center gap-3");
    const name = el("span", "max-w-[18rem] truncate font-medium text-slate-800", file.original_filename);
    name.title = file.original_filename;
    nameWrap.append(icon(info.icon, `h-5 w-5 shrink-0 ${info.iconClass}`), name);
    nameCell.append(nameWrap);

    const typeCell = el("td", "px-4 py-3");
    typeCell.append(el("span", `rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${info.badge}`, info.label));

    const sizeCell = el("td", "whitespace-nowrap px-4 py-3 text-slate-600", formatSize(file.file_size));

    const uploaderCell = el("td", "px-4 py-3");
    const uploaderWrap = el("div", "flex items-center gap-2");
    if (file.uploaded_by_name) {
      uploaderWrap.append(
        el(
          "span",
          "flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand-100 text-xs font-semibold text-brand-600",
          initials(file.uploaded_by_name)
        ),
        el("span", "truncate text-slate-700", file.uploaded_by_name)
      );
    } else {
      uploaderWrap.append(el("span", "text-slate-400", "Unknown user"));
    }
    uploaderCell.append(uploaderWrap);

    const dateCell = el("td", "whitespace-nowrap px-4 py-3 text-slate-500", formatDate(file.uploaded_at));

    const actionsCell = el("td", "px-4 py-3 text-right");
    const button = el(
      "button",
      "inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 text-slate-500 transition-colors hover:bg-slate-50 hover:text-slate-800"
    );
    button.type = "button";
    button.dataset.menuButton = "true";
    button.setAttribute("aria-label", `Actions for ${file.original_filename}`);
    button.setAttribute("aria-haspopup", "menu");
    button.append(icon("ellipsis-vertical", "h-4 w-4"));
    button.addEventListener("click", () => {
      if (isMenuOpen() && menuButton === button) closeMenu();
      else openMenu(file, button);
    });
    actionsCell.append(button);

    row.append(nameCell, typeCell, sizeCell, uploaderCell, dateCell, actionsCell);
    return row;
  }

  function render() {
    closeMenu();
    loading.classList.add("hidden");

    const visible = state.files.filter((file) => file.original_filename.toLowerCase().includes(state.search));
    body.replaceChildren(...visible.map(buildRow));
    tableWrap.classList.toggle("hidden", visible.length === 0);
    empty.classList.toggle("hidden", visible.length > 0);

    if (state.files.length === 0) {
      emptyTitle.textContent = "No files uploaded yet";
      emptyText.textContent = "Upload documents or images to share with your team.";
    } else {
      emptyTitle.textContent = "No files match your search";
      emptyText.textContent = "Try a different name.";
    }
    if (window.lucide) window.lucide.createIcons();
    document.dispatchEvent(new CustomEvent("files:rendered"));
  }

  searchInput.addEventListener("input", () => {
    state.search = searchInput.value.trim().toLowerCase();
    render();
  });

  async function loadFiles() {
    clearError();
    try {
      state.files = await api("");
      render();
      document.dispatchEvent(new CustomEvent("files:loaded"));
    } catch (error) {
      loading.classList.add("hidden");
      showError(error instanceof Error ? error.message : "Could not load the files. Please try again.");
      console.error("Loading files failed:", error);
    }
  }

  window.Files = {
    state,
    projectId,
    api,
    apiBlob,
    render,
    loadFiles,
    showError,
    clearError,
    el,
    icon,
    formatSize,
    fileTypeInfo,
    addFile(file) {
      state.files.unshift(file);
      render();
    },
    removeFile(fileId) {
      state.files = state.files.filter((file) => file.id !== fileId);
      render();
    },
    preview: null,
    download: null,
    remove: null,
  };

  loadFiles();
})();