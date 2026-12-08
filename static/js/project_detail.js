(() => {
  "use strict";

  const workspace = document.getElementById("project-workspace");
  const errorMessage = document.getElementById("project-error");
  if (!workspace || !errorMessage) return;

  const projectId = workspace.dataset.projectId;
  const token = localStorage.getItem("access_token");
  const settingsLink = document.getElementById("project-settings-link");
  const ownerActions = document.getElementById("overview-owner-actions");
  const editButton = document.getElementById("edit-project-button");
  const editModal = document.getElementById("edit-project-modal");
  const editForm = document.getElementById("edit-project-form");
  const editError = document.getElementById("edit-project-error");
  const saveButton = document.getElementById("save-edit-project");
  const deleteButton = document.getElementById("delete-project-button");
  const deleteModal = document.getElementById("delete-project-modal");
  const deleteForm = document.getElementById("delete-project-form");
  const deleteInput = document.getElementById("delete-project-confirmation");
  const deleteConfirmButton = document.getElementById("confirm-delete-project");
  const deleteError = document.getElementById("delete-project-error");
  const flashMessage = document.getElementById("project-flash");
  const inviteHeader = document.getElementById("project-invite-header");
  const inviteCode = document.getElementById("project-header-invite-code");
  const copyInviteButton = document.getElementById("project-copy-invite");
  const generateInviteButton = document.getElementById("project-generate-invite");
  const inviteFeedback = document.getElementById("project-invite-feedback");
  let project = null;

  if (!token) {
    window.location.replace("/auth/login");
    return;
  }

  function formatDate(value) {
    if (!value) return "Not set";
    const date = new Date(`${value}T00:00:00`);
    return Number.isNaN(date.getTime())
      ? value
      : new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" }).format(date);
  }

  function setModalVisible(modal, visible) {
    if (!modal) return;
    modal.classList.toggle("hidden", !visible);
    modal.classList.toggle("flex", visible);
  }

  function renderProject(details) {
    document.getElementById("project-name").textContent = details.name;
    document.getElementById("project-breadcrumb").textContent = details.name;
    document.getElementById("project-description").textContent = details.description || "No description provided.";

    const type = document.getElementById("project-type");
    type.textContent = details.type;
    type.classList.remove("hidden");

    const status = document.getElementById("project-status");
    status.textContent = details.status;
    status.className = details.status === "Completed"
      ? "rounded-full bg-green-50 px-2.5 py-1 text-green-700"
      : "rounded-full bg-brand-50 px-2.5 py-1 text-brand-700";
    status.classList.remove("hidden");

    const overviewStatus = document.getElementById("overview-status");
    if (overviewStatus) overviewStatus.textContent = details.status;
    const overviewType = document.getElementById("overview-type");
    if (overviewType) overviewType.textContent = details.type;
    const overviewDeadline = document.getElementById("overview-deadline");
    if (overviewDeadline) overviewDeadline.textContent = formatDate(details.deadline);

    const progress = Math.max(0, Math.min(100, Number(details.progress_percentage) || 0));
    const progressValue = document.getElementById("overview-progress-value");
    const progressBar = document.getElementById("overview-progress-bar");
    const progressFill = document.getElementById("overview-progress-fill");
    const progressNote = document.getElementById("overview-progress-note");
    if (progressValue && progressBar && progressFill && progressNote) {
      progressValue.textContent = `${Math.round(progress)}%`;
      progressBar.setAttribute("aria-valuenow", String(Math.round(progress)));
      progressFill.style.width = `${progress}%`;
      progressNote.textContent = details.total_tasks
        ? `${details.done_tasks} of ${details.total_tasks} tasks completed.`
        : "No tasks yet.";
    }

    const summaryValues = {
      "overview-total-tasks": details.total_tasks,
      "overview-to-do-tasks": details.to_do_tasks,
      "overview-doing-tasks": details.doing_tasks,
      "overview-done-tasks": details.done_tasks,
      "overview-member-count": details.member_count,
    };
    Object.entries(summaryValues).forEach(([id, value]) => {
      const element = document.getElementById(id);
      if (element) element.textContent = String(value ?? 0);
    });

    const toDoTasks = Number(details.to_do_tasks) || 0;
    const doingTasks = Number(details.doing_tasks) || 0;
    const doneTasks = Number(details.done_tasks) || 0;
    const totalTasks = toDoTasks + doingTasks + doneTasks;
    const toDoElement = document.getElementById("task-progress-to-do");
    const doingElement = document.getElementById("task-progress-doing");
    const doneCountElement = document.getElementById("task-progress-done-count");
    const doneElement = document.getElementById("task-progress-done");
    const totalElement = document.getElementById("task-progress-total");
    const taskChart = document.getElementById("task-progress-chart");
    if (toDoElement && doingElement && doneCountElement && doneElement && totalElement && taskChart) {
      toDoElement.textContent = String(toDoTasks);
      doingElement.textContent = String(doingTasks);
      doneCountElement.textContent = String(doneTasks);
      doneElement.textContent = String(doneTasks);
      totalElement.textContent = `${totalTasks} ${totalTasks === 1 ? "task" : "tasks"}`;
      if (totalTasks === 0) {
        taskChart.style.background = "conic-gradient(#e2e8f0 0deg 360deg)";
      } else {
        const toDoEnd = (toDoTasks / totalTasks) * 360;
        const doingEnd = toDoEnd + (doingTasks / totalTasks) * 360;
        taskChart.style.background =
          `conic-gradient(#6C4EF5 0deg ${toDoEnd}deg, #f59e0b ${toDoEnd}deg ${doingEnd}deg, #16a34a ${doingEnd}deg 360deg)`;
      }
      taskChart.setAttribute("aria-label", `Task progress distribution: ${doneTasks} done of ${totalTasks} tasks`);
    }

    const collaborationTitle = document.getElementById("collaboration-title");
    const collaborationDescription = document.getElementById("collaboration-description");
    if (details.type === "Group") {
      if (collaborationTitle) collaborationTitle.textContent = "Bring your team together";
      if (collaborationDescription) {
        collaborationDescription.textContent = "Share the invite code with teammates to join this workspace.";
      }
    } else {
      if (collaborationTitle) collaborationTitle.textContent = "Your project workspace";
      if (collaborationDescription) {
        collaborationDescription.textContent = "Use the project sections above to organize your work. Invite codes are available for group projects.";
      }
    }

    if (inviteHeader) {
      const hasInvite = details.type === "Group";
      inviteHeader.classList.toggle("hidden", !hasInvite);
      if (hasInvite && inviteCode) {
        inviteCode.textContent = details.invite_code || "No invite code generated";
      }
    }
    if (copyInviteButton) {
      copyInviteButton.classList.toggle("hidden", !details.invite_code);
    }
    if (generateInviteButton) {
      generateInviteButton.classList.toggle(
        "hidden",
        details.type !== "Group" || Boolean(details.invite_code) || !details.is_owner
      );
    }
    if (settingsLink) {
      settingsLink.classList.toggle("hidden", !details.is_owner);
      settingsLink.classList.toggle("inline-flex", details.is_owner);
    }
    if (ownerActions) {
      ownerActions.classList.toggle("hidden", !details.is_owner);
      ownerActions.classList.toggle("flex", details.is_owner);
    }

    if (window.lucide) window.lucide.createIcons();
  }

  function openEditModal() {
    if (!project || !editModal) return;
    document.getElementById("edit-project-name").value = project.name;
    document.getElementById("edit-project-description").value = project.description || "";
    editError.textContent = "";
    editError.classList.add("hidden");
    setModalVisible(editModal, true);
    document.getElementById("edit-project-name").focus();
  }

  function closeEditModal() {
    setModalVisible(editModal, false);
  }

  if (editButton && editModal && editForm) {
    editButton.addEventListener("click", openEditModal);
    document.getElementById("close-edit-project").addEventListener("click", closeEditModal);
    document.getElementById("cancel-edit-project").addEventListener("click", closeEditModal);
    editModal.addEventListener("click", (event) => {
      if (event.target === editModal) closeEditModal();
    });

    editForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      editError.textContent = "";
      editError.classList.add("hidden");

      const payload = {
        name: document.getElementById("edit-project-name").value.trim(),
        description: document.getElementById("edit-project-description").value.trim() || null,
      };
      if (!payload.name) {
        editError.textContent = "Please enter a project name.";
        editError.classList.remove("hidden");
        document.getElementById("edit-project-name").focus();
        return;
      }

      saveButton.disabled = true;
      saveButton.textContent = "Saving...";
      try {
        const response = await fetch(`/api/projects/${encodeURIComponent(projectId)}`, {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify(payload),
        });
        if (response.status === 401) {
          window.location.replace("/auth/login");
          return;
        }

        const updatedProject = await response.json().catch(() => null);
        if (!response.ok) {
          const detail = updatedProject && updatedProject.detail;
          throw new Error(typeof detail === "string" ? detail : "Could not update this project. Please try again.");
        }

        project = { ...project, ...updatedProject };
        renderProject(project);
        closeEditModal();
        flashMessage.textContent = "Project details updated.";
        flashMessage.classList.remove("hidden");
      } catch (error) {
        editError.textContent = error instanceof Error
          ? error.message
          : "Could not update this project. Please try again.";
        editError.classList.remove("hidden");
        console.error("Updating project failed:", error);
      } finally {
        saveButton.disabled = false;
        saveButton.textContent = "Save changes";
      }
    });
  }

  if (deleteButton && deleteModal && deleteForm && deleteInput && deleteConfirmButton) {
    deleteButton.addEventListener("click", () => {
      if (!project) return;
      document.getElementById("delete-project-name").textContent = project.name;
      deleteInput.value = "";
      deleteConfirmButton.disabled = true;
      deleteError.textContent = "";
      deleteError.classList.add("hidden");
      setModalVisible(deleteModal, true);
      deleteInput.focus();
    });
    document.getElementById("cancel-delete-project").addEventListener("click", () => {
      setModalVisible(deleteModal, false);
    });
    deleteModal.addEventListener("click", (event) => {
      if (event.target === deleteModal) setModalVisible(deleteModal, false);
    });
    deleteInput.addEventListener("input", () => {
      deleteConfirmButton.disabled = !project || deleteInput.value.trim() !== project.name;
    });
    deleteForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!project || deleteInput.value.trim() !== project.name) return;
      deleteConfirmButton.disabled = true;
      deleteError.textContent = "";
      deleteError.classList.add("hidden");

      try {
        const response = await fetch(
          `/api/projects/${encodeURIComponent(projectId)}`,
          {
            method: "DELETE",
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify({ confirmation_name: deleteInput.value.trim() }),
          }
        );
        if (response.status === 401) {
          window.location.replace("/auth/login");
          return;
        }
        if (!response.ok) {
          const result = await response.json().catch(() => null);
          throw new Error(result && typeof result.detail === "string"
            ? result.detail
            : "Could not delete this project. Please try again.");
        }
        window.location.replace("/projects");
      } catch (error) {
        deleteError.textContent = error instanceof Error
          ? error.message
          : "Could not delete this project. Please try again.";
        deleteError.classList.remove("hidden");
        deleteConfirmButton.disabled = deleteInput.value.trim() !== project.name;
        console.error("Deleting project failed:", error);
      }
    });
  }

  if (copyInviteButton) {
    copyInviteButton.addEventListener("click", async () => {
      if (!project || !project.invite_code) return;
      try {
        await navigator.clipboard.writeText(project.invite_code);
        inviteFeedback.textContent = "Invite code copied.";
      } catch (error) {
        inviteFeedback.textContent = "Could not copy the invite code.";
        console.error("Copying project invite code failed:", error);
      }
    });
  }

  if (generateInviteButton) {
    generateInviteButton.addEventListener("click", async () => {
      generateInviteButton.disabled = true;
      inviteFeedback.textContent = "";
      try {
        const response = await fetch(
          `/api/projects/${encodeURIComponent(projectId)}/invite-code`,
          {
            method: "POST",
            headers: { Authorization: `Bearer ${token}` },
          }
        );
        if (response.status === 401) {
          window.location.replace("/auth/login");
          return;
        }
        const result = await response.json().catch(() => null);
        if (!response.ok) {
          throw new Error(result && typeof result.detail === "string"
            ? result.detail
            : "Could not generate an invite code.");
        }
        project = { ...project, ...result };
        renderProject(project);
        inviteFeedback.textContent = "Invite code generated.";
      } catch (error) {
        inviteFeedback.textContent = error instanceof Error
          ? error.message
          : "Could not generate an invite code.";
        console.error("Generating project invite code failed:", error);
      } finally {
        if (generateInviteButton.isConnected) generateInviteButton.disabled = false;
      }
    });
  }

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeEditModal();
      setModalVisible(deleteModal, false);
    }
  });

  async function loadProject() {
    try {
      const response = await fetch(
        `/api/projects/${encodeURIComponent(projectId)}/overview`,
        { headers: { Authorization: `Bearer ${token}` } }
      );

      if (response.status === 401) {
        window.location.replace("/auth/login");
        return;
      }
      if (!response.ok) {
        throw new Error(response.status === 404 || response.status === 403
          ? "This project could not be found or you do not have access to it."
          : "Could not load this project. Please try again.");
      }

      project = await response.json();
      renderProject(project);
    } catch (error) {
      errorMessage.textContent = error instanceof Error
        ? error.message
        : "Could not load this project. Please try again.";
      errorMessage.classList.remove("hidden");
      console.error("Loading project failed:", error);
      document.getElementById("project-name").textContent = "Project unavailable";
    }
  }

  loadProject();
})();
