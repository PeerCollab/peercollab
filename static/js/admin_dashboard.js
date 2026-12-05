(() => {
  "use strict";

  const body = document.getElementById("users-body");
  if (!body) return;

  const token = localStorage.getItem("access_token");
  if (!token) {
    window.location.replace("/auth/login");
    return;
  }

  const loading = document.getElementById("users-loading");
  const tableWrap = document.getElementById("users-table-wrap");
  const empty = document.getElementById("users-empty");
  const summary = document.getElementById("users-summary");
  const errorBox = document.getElementById("admin-error");
  const searchInput = document.getElementById("user-search");
  const adminName = document.getElementById("admin-name");
  const logoutButton = document.getElementById("logout-button");

  const state = { users: [], search: "" };

  // ---------- helpers ----------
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

  function showError(message) {
    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
  }

  function clearError() {
    errorBox.textContent = "";
    errorBox.classList.add("hidden");
  }

  function formatDate(value) {
    const date = new Date(value);
    return Number.isNaN(date.getTime())
      ? ""
      : new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(date);
  }

  async function request(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: { Authorization: `Bearer ${token}`, ...(options.headers || {}) },
    });
    if (response.status === 401) {
      localStorage.removeItem("access_token"); // otherwise the login page would send us straight back
      window.location.replace("/auth/login");
      throw new Error("Please sign in again.");
    }
    if (response.status === 403) {
      window.location.replace("/dashboard"); // this account is not an admin
      throw new Error("Admin access required.");
    }
    const data = await response.json().catch(() => null);
    if (!response.ok) {
      const detail = data && data.detail;
      throw new Error(typeof detail === "string" ? detail : "Something went wrong. Please try again.");
    }
    return data;
  }

  function toast(text) {
    const node = el(
      "div",
      "fixed bottom-6 right-6 z-[60] flex max-w-sm items-center gap-2 rounded-xl border border-green-200 bg-green-50 px-4 py-3 text-sm font-medium text-green-700 shadow-lg"
    );
    node.setAttribute("role", "status");
    node.append(icon("circle-check", "h-4 w-4 shrink-0"), document.createTextNode(text));
    document.body.append(node);
    if (window.lucide) window.lucide.createIcons();
    setTimeout(() => node.remove(), 3500);
  }

  // ---------- confirmation window ----------
  let overlay = null;
  let titleEl = null;
  let messageEl = null;
  let dialogError = null;
  let cancelButton = null;
  let confirmButton = null;
  let current = null;
  let busy = false;

  function isDialogOpen() {
    return Boolean(overlay) && !overlay.classList.contains("hidden");
  }

  function closeDialog() {
    if (busy) return;
    current = null;
    overlay.classList.add("hidden");
    overlay.classList.remove("flex");
  }

  async function confirmChange() {
    if (!current || busy) return;
    const user = current;
    const activating = !user.is_active;
    busy = true;
    confirmButton.disabled = true;
    cancelButton.disabled = true;
    dialogError.classList.add("hidden");
    try {
      const updated = await request(`/api/admin/users/${user.id}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_active: activating }),
      });
      const index = state.users.findIndex((item) => item.id === updated.id);
      if (index !== -1) state.users[index] = updated;
      busy = false;
      closeDialog();
      render();
      toast(`${updated.full_name} was ${activating ? "activated" : "deactivated"}.`);
    } catch (error) {
      dialogError.textContent = error instanceof Error ? error.message : "Could not update the account.";
      dialogError.classList.remove("hidden");
    } finally {
      busy = false;
      confirmButton.disabled = false;
      cancelButton.disabled = false;
    }
  }

  function ensureDialog() {
    if (overlay) return;

    overlay = el("div", "fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/50 p-4");
    overlay.setAttribute("role", "alertdialog");
    overlay.setAttribute("aria-modal", "true");

    const panel = el("div", "w-full max-w-md rounded-2xl bg-white p-6 shadow-xl");
    titleEl = el("h3", "text-lg font-semibold text-slate-900", "");
    messageEl = el("p", "mt-2 break-words text-sm text-slate-500", "");
    dialogError = el("div", "mt-3 hidden rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700");
    dialogError.setAttribute("role", "alert");

    const buttons = el("div", "mt-5 flex justify-end gap-2");
    cancelButton = el(
      "button",
      "rounded-lg border border-slate-200 px-4 py-2.5 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-50 disabled:opacity-60",
      "Cancel"
    );
    cancelButton.type = "button";
    cancelButton.addEventListener("click", closeDialog);
    confirmButton = el("button", "rounded-lg px-4 py-2.5 text-sm font-semibold text-white transition-colors disabled:opacity-60", "");
    confirmButton.type = "button";
    confirmButton.addEventListener("click", confirmChange);
    buttons.append(cancelButton, confirmButton);

    panel.append(titleEl, messageEl, dialogError, buttons);
    overlay.append(panel);
    document.body.append(overlay);

    overlay.addEventListener("click", (event) => {
      if (event.target === overlay) closeDialog();
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && isDialogOpen()) closeDialog();
    });
  }

  function openConfirm(user) {
    ensureDialog();
    current = user;
    const activating = !user.is_active;
    titleEl.textContent = activating ? "Activate account?" : "Deactivate account?";
    messageEl.textContent = activating
      ? `Activate ${user.full_name}? They will be able to sign in again.`
      : `Deactivate ${user.full_name}? They will be logged out and can't sign in until you activate the account again.`;
    confirmButton.textContent = activating ? "Activate" : "Deactivate";
    confirmButton.className = `rounded-lg px-4 py-2.5 text-sm font-semibold text-white transition-colors disabled:opacity-60 ${
      activating ? "bg-violet-600 hover:bg-violet-700" : "bg-red-600 hover:bg-red-700"
    }`;
    dialogError.classList.add("hidden");
    dialogError.textContent = "";
    overlay.classList.remove("hidden");
    overlay.classList.add("flex");
    cancelButton.focus(); // the safe choice is the default one
  }

  // ---------- the table ----------
  function buildRow(user) {
    const row = el("tr", "hover:bg-slate-50/60");
    row.dataset.userId = user.id;

    const nameCell = el("td", "px-4 py-3");
    const nameWrap = el("div", "flex items-center gap-3");
    nameWrap.append(
      el(
        "span",
        "flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-violet-100 text-xs font-semibold text-violet-700",
        (user.full_name || "?").trim().charAt(0).toUpperCase()
      ),
      el("span", "font-medium text-slate-800", user.full_name)
    );
    nameCell.append(nameWrap);

    const emailCell = el("td", "px-4 py-3 text-slate-600", user.email);
    const joinedCell = el("td", "whitespace-nowrap px-4 py-3 text-slate-500", formatDate(user.created_at));

    const statusCell = el("td", "px-4 py-3");
    const badges = el("div", "flex flex-wrap items-center gap-1.5");
    badges.append(
      el(
        "span",
        `rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
          user.is_active ? "bg-green-50 text-green-700" : "bg-red-50 text-red-600"
        }`,
        user.is_active ? "Active" : "Deactivated"
      )
    );
    if (user.is_admin) {
      badges.append(el("span", "rounded-full bg-violet-100 px-2.5 py-0.5 text-[11px] font-semibold text-violet-700", "Admin"));
    }
    statusCell.append(badges);

    const accountCell = el("td", "px-4 py-3 text-right");
    if (user.is_admin) {
      // admin accounts are managed in the database, not from this page
      accountCell.append(el("span", "text-xs text-slate-400", "Managed in the database"));
    } else {
      const toggle = el(
        "button",
        `relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-violet-500 focus:ring-offset-2 ${
          user.is_active ? "bg-green-500" : "bg-slate-300"
        }`
      );
      toggle.type = "button";
      toggle.setAttribute("role", "switch");
      toggle.setAttribute("aria-checked", String(user.is_active));
      toggle.setAttribute("aria-label", `${user.is_active ? "Deactivate" : "Activate"} ${user.full_name}`);
      toggle.append(
        el(
          "span",
          `inline-block h-5 w-5 transform rounded-full bg-white shadow transition-transform ${
            user.is_active ? "translate-x-5" : "translate-x-0.5"
          }`
        )
      );
      toggle.addEventListener("click", () => openConfirm(user));
      accountCell.append(toggle);
    }

    row.append(nameCell, emailCell, joinedCell, statusCell, accountCell);
    return row;
  }

  function render() {
    loading.classList.add("hidden");

    const term = state.search;
    const visible = state.users.filter(
      (user) => user.full_name.toLowerCase().includes(term) || user.email.toLowerCase().includes(term)
    );
    body.replaceChildren(...visible.map(buildRow));
    tableWrap.classList.toggle("hidden", visible.length === 0);
    empty.classList.toggle("hidden", visible.length > 0);

    const active = state.users.filter((user) => user.is_active).length;
    summary.textContent = `${state.users.length} users · ${active} active · ${state.users.length - active} deactivated`;
    if (window.lucide) window.lucide.createIcons();
  }

  searchInput.addEventListener("input", () => {
    state.search = searchInput.value.trim().toLowerCase();
    render();
  });

  logoutButton.addEventListener("click", () => {
    localStorage.removeItem("access_token");
    window.location.href = "/auth/login";
  });

  // ---------- loading ----------
  async function load() {
    clearError();
    try {
      const [me, users] = await Promise.all([request("/auth/me"), request("/api/admin/users")]);
      if (!me.is_admin) {
        window.location.replace("/dashboard");
        return;
      }
      adminName.textContent = me.full_name;
      state.users = users;
      render();
    } catch (error) {
      loading.classList.add("hidden");
      showError(error instanceof Error ? error.message : "Could not load the users.");
      console.error("Loading users failed:", error);
    }
  }

  load();
})();