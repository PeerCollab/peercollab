(() => {
  "use strict";

  const token = localStorage.getItem("access_token");
  const nameEl = document.getElementById("user-name");
  const roleEl = document.getElementById("user-role");
  const avatarEl = document.getElementById("user-avatar");
  const projectsBox = document.getElementById("sidebar-projects");
  if (!token || (!nameEl && !projectsBox)) return;

  const COLORS = ["#7C5CFC", "#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#EC4899", "#14B8A6", "#6366F1"];
  const MAX_PROJECTS = 5;

  async function get(url) {
    const response = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
    if (response.status === 401) {
      localStorage.removeItem("access_token"); // otherwise the login page would send us straight back
      window.location.replace("/auth/login");
      throw new Error("Session ended");
    }
    if (!response.ok) throw new Error(`Request failed (${response.status})`);
    return response.json();
  }

  // ---------- the person who is logged in ----------
  function paintUser(me) {
    const name = me.full_name || "User";
    if (nameEl) nameEl.textContent = name;
    if (avatarEl) avatarEl.textContent = name.trim().charAt(0).toUpperCase();
    if (roleEl) roleEl.textContent = me.is_admin ? "Admin" : me.role_position || "Student";

    // admins get a way back to their own dashboard
    const menu = document.getElementById("user-menu");
    const logout = document.getElementById("logout-btn");
    if (me.is_admin && menu && logout && !document.getElementById("admin-link")) {
      const link = document.createElement("a");
      link.id = "admin-link";
      link.href = "/admin/dashboard";
      link.className = "block px-4 py-2 text-sm text-slate-600 hover:bg-slate-50";
      link.textContent = "Admin dashboard";
      logout.before(link);
    }
  }

  // ---------- the projects in the sidebar ----------
  function sidebarMessage(text) {
    const note = document.createElement("p");
    note.className = "px-3 py-2 text-sm text-slate-400";
    note.textContent = text;
    projectsBox.replaceChildren(note);
  }

  function paintProjects(projects) {
    if (projects.length === 0) {
      sidebarMessage("No projects yet.");
      return;
    }
    const currentId = (window.location.pathname.match(/^\/projects\/(\d+)/) || [])[1];
    projectsBox.replaceChildren(
      ...projects.slice(0, MAX_PROJECTS).map((project) => {
        const link = document.createElement("a");
        link.href = `/projects/${project.id}`;
        link.className = `flex items-center gap-3 px-3 py-2 rounded-lg text-sm hover:bg-slate-50 ${
          String(project.id) === currentId ? "bg-brand-50 text-brand-600" : "text-slate-600"
        }`;

        const badge = document.createElement("span");
        badge.className =
          "w-5 h-5 rounded-md flex items-center justify-center text-white text-[11px] font-semibold shrink-0";
        badge.style.backgroundColor = COLORS[project.id % COLORS.length];
        badge.textContent = (project.name || "?").trim().charAt(0).toUpperCase();

        const name = document.createElement("span");
        name.className = "truncate";
        name.textContent = project.name;

        link.append(badge, name);
        return link;
      })
    );
  }

  async function loadProjects() {
    if (!projectsBox) return;
    try {
      paintProjects(await get("/api/projects"));
    } catch (error) {
      sidebarMessage("Could not load projects.");
      console.error("Loading sidebar projects failed:", error);
    }
  }

  async function loadUser() {
    try {
      paintUser(await get("/auth/me"));
    } catch (error) {
      console.error("Loading the logged-in user failed:", error);
    }
  }

  // other pages can call this after a project is created or joined
  window.refreshSidebarProjects = loadProjects;
  document.addEventListener("projects:changed", loadProjects);

  loadUser();
  loadProjects();
})();