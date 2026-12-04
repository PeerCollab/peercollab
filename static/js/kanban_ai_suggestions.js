(() => {
  "use strict";

  const form = document.getElementById("ai-task-suggester-form");
  if (!form || !window.Kanban) return;

  const K = window.Kanban;
  const board = document.getElementById("kanban-board");
  const modalId = "ai-task-suggester-modal";
  const projectId = encodeURIComponent(board.dataset.projectId);
  const descriptionInput = form.elements.project_description;
  const errorBox = document.getElementById("ai-suggester-error");
  const suggestionsList = document.getElementById("ai-suggested-tasks");
  const generateButton = document.getElementById("ai-generate-button");
  const addButton = document.getElementById("ai-add-selected-button");
  const minimumDescriptionLength = 20;
  let suggestions = [];
  let busy = false;

  // Show an error inside the task suggestion modal.
  function showError(message) {
    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
  }

  // Hide and clear the current error.
  function clearError() {
    errorBox.textContent = "";
    errorBox.classList.add("hidden");
  }

  // Clear the browser's old validation message as the user edits.
  descriptionInput.addEventListener("input", () => {
    descriptionInput.setCustomValidity("");
    clearError();
  });

  // Explain when the description is too short or only contains spaces.
  descriptionInput.addEventListener("invalid", () => {
    if (descriptionInput.value.trim().length < minimumDescriptionLength) {
      const message = descriptionInput.value.trim()
        ? "Project description must be at least 20 characters long."
        : "Enter a project description with at least 20 characters.";
      descriptionInput.setCustomValidity(message);
      showError(message);
    }
  });

  // Return the task objects whose checkboxes are selected.
  function selectedSuggestions() {
    return [...suggestionsList.querySelectorAll("input[type=checkbox]:checked")]
      .map((checkbox) => suggestions[Number(checkbox.value)])
      .filter(Boolean);
  }

  // Enable the add button only when at least one task is selected.
  function updateAddButton() {
    const count = selectedSuggestions().length;
    addButton.disabled = busy || count === 0;
    addButton.textContent = count
      ? `Add ${count} selected task${count === 1 ? "" : "s"} to To Do`
      : "Add selected to To Do";
  }

  // Display the task suggestions and selection checkboxes.
  function renderSuggestions() {
    suggestionsList.replaceChildren();
    suggestionsList.classList.remove("hidden");

    if (suggestions.length === 0) {
      suggestionsList.append(
        Object.assign(document.createElement("p"), {
          className: "rounded-lg bg-slate-50 px-3 py-4 text-sm text-slate-500",
          textContent: "No task suggestions were returned. Try adding more project detail.",
        })
      );
      updateAddButton();
      return;
    }

    const heading = document.createElement("h4");
    heading.className = "text-sm font-semibold text-slate-800";
    heading.textContent = "Choose the tasks you want to add";
    suggestionsList.append(heading);

    suggestions.forEach((task, index) => {
      const label = document.createElement("label");
      label.className = "flex cursor-pointer gap-3 rounded-xl border border-slate-200 p-3 hover:border-brand-200";

      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.value = String(index);
      checkbox.className = "mt-1 h-4 w-4 shrink-0 rounded border-slate-300 text-brand-600 focus:ring-brand-500";
      // Refresh the selected-task count whenever a checkbox changes.
      checkbox.addEventListener("change", updateAddButton);

      const content = document.createElement("span");
      content.className = "min-w-0 flex-1";

      const titleRow = document.createElement("span");
      titleRow.className = "flex flex-wrap items-center gap-2";
      const title = document.createElement("span");
      title.className = "text-sm font-semibold text-slate-800";
      title.textContent = task.title;

      const priority = document.createElement("span");
      priority.className = "rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600";
      priority.textContent = task.priority;
      titleRow.append(title, priority);

      const description = document.createElement("span");
      description.className = "mt-1 block whitespace-pre-wrap text-sm text-slate-500";
      description.textContent = task.description;
      content.append(titleRow, description);
      label.append(checkbox, content);
      suggestionsList.append(label);
    });

    updateAddButton();
  }

  // Reset the form and open a fresh suggestion modal.
  document.getElementById("open-ai-suggestions").addEventListener("click", () => {
    form.reset();
    descriptionInput.setCustomValidity("");
    suggestions = [];
    suggestionsList.replaceChildren();
    suggestionsList.classList.add("hidden");
    clearError();
    updateAddButton();
    K.openModal(modalId);
    descriptionInput.focus();
  });

  // Validate the description, request suggestions, and show the result.
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearError();
    const projectDescription = descriptionInput.value.trim();
    if (projectDescription.length < minimumDescriptionLength) {
      showError(
        projectDescription
          ? "Project description must be at least 20 characters long."
          : "Enter a project description with at least 20 characters."
      );
      descriptionInput.focus();
      return;
    }

    busy = true;
    generateButton.disabled = true;
    generateButton.textContent = "Generating...";
    updateAddButton();
    try {
      suggestions = await K.api("/ai/suggest-tasks", {
        method: "POST",
        body: JSON.stringify({ project_description: projectDescription }),
      });
      renderSuggestions();
    } catch (error) {
      showError(error instanceof Error ? error.message : "Could not generate task suggestions.");
    } finally {
      busy = false;
      generateButton.disabled = false;
      generateButton.textContent = "Generate suggestions";
      updateAddButton();
    }
  });

  // Save selected suggestions, then refresh the board independently.
  addButton.addEventListener("click", async () => {
    const selected = selectedSuggestions();
    if (!selected.length || busy) return;

    busy = true;
    addButton.disabled = true;
    generateButton.disabled = true;
    clearError();
    try {
      await K.api("/ai/add-tasks", {
        method: "POST",
        body: JSON.stringify({ tasks: selected }),
      });
    } catch (error) {
      showError(error instanceof Error ? error.message : "Could not add the selected tasks.");
      busy = false;
      generateButton.disabled = false;
      updateAddButton();
      return;
    }

    K.closeModal(modalId);
    try {
      const refreshed = await K.loadBoard();
      if (refreshed === false) {
        K.showError("Tasks were added, but the board couldn't refresh. Reload the page to see them.");
      }
    } catch {
      K.showError("Tasks were added, but the board couldn't refresh. Reload the page to see them.");
    } finally {
      busy = false;
      generateButton.disabled = false;
      updateAddButton();
    }
  });
})();
