(() => {
  "use strict";

  const token = localStorage.getItem("access_token");
  const bell = document.getElementById("notification-bell");
  const dropdown = document.getElementById("notification-dropdown");
  const dropdownList = document.getElementById("notification-dropdown-list");
  const dropdownError = document.getElementById("notification-dropdown-error");
  const dropdownMarkAll = document.getElementById("notification-mark-all");
  const pageList = document.getElementById("notifications-page-list");
  const pageError = document.getElementById("notifications-page-error");
  const pageMarkAll = document.getElementById("notifications-page-mark-all");
  if (!bell || !dropdown || !dropdownList || !dropdownError || !dropdownMarkAll) return;
  let loadingNotifications = false;

  function showError(element, message) {
    if (!element) return;
    element.textContent = message;
    element.classList.remove("hidden");
  }

  async function request(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: {
        Authorization: `Bearer ${token}`,
        ...options.headers,
      },
    });
    if (response.status === 401) {
      localStorage.removeItem("access_token");
      window.location.replace("/auth/login");
      throw new Error("Please sign in again.");
    }
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      throw new Error(body && typeof body.detail === "string"
        ? body.detail
        : "Could not load notifications.");
    }
    return response.status === 204 ? null : response.json();
  }

  function updateBadges(count) {
    [document.getElementById("sidebar-notification-count"),
      document.getElementById("notification-bell-count")].forEach((badge) => {
      if (!badge) return;
      badge.textContent = String(count);
      badge.classList.toggle("hidden", count < 1);
    });
    dropdownMarkAll.classList.toggle("hidden", count < 1);
    if (pageMarkAll) pageMarkAll.classList.toggle("hidden", count < 1);
  }

  function makeNotificationLink(notification, compact) {
    const link = document.createElement("a");
    link.href = notification.project_id
      ? `/projects/${encodeURIComponent(notification.project_id)}`
      : "/notifications";
    link.className = `block border-b border-slate-100 px-4 py-3 transition hover:bg-slate-50 ${
      notification.is_read ? "bg-white" : "bg-brand-50/60"
    }`;
    link.dataset.notificationId = String(notification.id);

    const message = document.createElement("span");
    message.className = "block text-sm text-slate-800";
    message.textContent = notification.message;
    link.append(message);

    if (!compact && notification.project_name) {
      const project = document.createElement("span");
      project.className = "mt-1 block text-xs font-medium text-brand-600";
      project.textContent = notification.project_name;
      link.append(project);
    }

    const date = document.createElement("time");
    date.className = "mt-1 block text-xs text-slate-400";
    date.dateTime = notification.created_at || "";
    date.textContent = notification.created_at
      ? new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" })
        .format(new Date(notification.created_at))
      : "";
    link.append(date);

    link.addEventListener("click", async (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
        if (!notification.is_read) {
          request(`/api/notifications/${encodeURIComponent(notification.id)}/read`, {
            method: "PATCH",
          }).catch((error) => {
            showError(dropdownError, error instanceof Error ? error.message : "Could not mark notification as read.");
            showError(pageError, error instanceof Error ? error.message : "Could not mark notification as read.");
          });
        }
        return;
      }
      event.preventDefault();
      if (!notification.is_read) {
        link.setAttribute("aria-disabled", "true");
        try {
          await request(`/api/notifications/${encodeURIComponent(notification.id)}/read`, {
            method: "PATCH",
          });
        } catch (error) {
          showError(dropdownError, error instanceof Error ? error.message : "Could not mark notification as read.");
          showError(pageError, error instanceof Error ? error.message : "Could not mark notification as read.");
          return;
        }
      }
      window.location.assign(link.href);
    });
    return link;
  }

  function renderList(container, notifications, compact) {
    if (!container) return;
    container.replaceChildren();
    const visible = compact ? notifications.slice(0, 10) : notifications;
    if (visible.length === 0) {
      const empty = document.createElement("p");
      empty.className = "p-6 text-center text-sm text-slate-500";
      empty.textContent = "You're all caught up.";
      container.append(empty);
      return;
    }
    visible.forEach((notification) => container.append(makeNotificationLink(notification, compact)));
  }

  async function loadNotifications() {
    if (loadingNotifications) return;
    loadingNotifications = true;
    dropdownError.classList.add("hidden");
    if (pageError) pageError.classList.add("hidden");
    try {
      const limit = pageList ? 100 : 10;
      const data = await request(`/api/notifications?limit=${limit}`);
      updateBadges(data.unread_count);
      renderList(dropdownList, data.notifications, true);
      renderList(pageList, data.notifications, false);
    } catch (error) {
      dropdownList.replaceChildren();
      showError(dropdownError, error instanceof Error ? error.message : "Could not load notifications.");
      showError(pageError, error instanceof Error ? error.message : "Could not load notifications.");
      console.error("Loading notifications failed:", error);
    } finally {
      loadingNotifications = false;
    }
  }

  async function markAllAsRead(button) {
    button.disabled = true;
    try {
      await request("/api/notifications/read-all", { method: "PATCH" });
      await loadNotifications();
    } catch (error) {
      showError(dropdownError, error instanceof Error ? error.message : "Could not mark notifications as read.");
      showError(pageError, error instanceof Error ? error.message : "Could not mark notifications as read.");
    } finally {
      button.disabled = false;
    }
  }

  bell.addEventListener("click", () => {
    const isOpen = !dropdown.classList.contains("hidden");
    dropdown.classList.toggle("hidden", isOpen);
    bell.setAttribute("aria-expanded", String(!isOpen));
    if (!isOpen) loadNotifications();
  });
  document.addEventListener("click", (event) => {
    if (!dropdown.contains(event.target) && !bell.contains(event.target)) {
      dropdown.classList.add("hidden");
      bell.setAttribute("aria-expanded", "false");
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      dropdown.classList.add("hidden");
      bell.setAttribute("aria-expanded", "false");
    }
  });
  dropdownMarkAll.addEventListener("click", () => markAllAsRead(dropdownMarkAll));
  if (pageMarkAll) pageMarkAll.addEventListener("click", () => markAllAsRead(pageMarkAll));

  if (!token) {
    window.location.replace("/auth/login");
    return;
  }
  loadNotifications();
  window.setInterval(() => {
    if (!document.hidden) loadNotifications();
  }, 30_000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) loadNotifications();
  });
})();
