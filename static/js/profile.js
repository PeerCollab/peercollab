
document.addEventListener("DOMContentLoaded", () => {
    const token = localStorage.getItem("access_token");

    if (!token) {
        window.location.href = "/auth/login";
        return;
    }

    // Header Edit modal elements.
    const modal = document.getElementById("edit-profile-modal");
    const editButton = document.getElementById("edit-profile-btn");
    const closeButton = document.getElementById("close-edit-btn");
    const cancelButton = document.getElementById("cancel-edit-btn");
    const editForm = document.getElementById("edit-profile-form");
    const saveButton = document.getElementById("save-profile-btn");
    const headerMessage = document.getElementById("header-profile-message");
    // Profile picture upload elements.
    const pictureInput = document.getElementById("edit-profile-picture");
    const picturePreview = document.getElementById("edit-picture-preview");

    // About Me Edit modal elements.
    const aboutModal = document.getElementById("edit-about-modal");
    const aboutEditButton = document.getElementById("edit-about-btn");
    const aboutCloseButton = document.getElementById("close-about-btn");
    const aboutCancelButton = document.getElementById("cancel-about-btn");
    const aboutForm = document.getElementById("edit-about-form");
    const aboutSaveButton = document.getElementById("save-about-btn");
    const aboutMessage = document.getElementById("about-profile-message");
    // Skills & Interests Edit modal elements.
    const skillsModal = document.getElementById("edit-skills-modal");
    const skillsEditButton = document.getElementById("edit-skills-btn");
    const skillsCloseButton = document.getElementById("close-skills-btn");
    const skillsCancelButton = document.getElementById("cancel-skills-btn");
    const skillsForm = document.getElementById("edit-skills-form");
    const skillsSaveButton = document.getElementById("save-skills-btn");
    const skillsMessage = document.getElementById("skills-profile-message");
    const skillsInput = document.getElementById("edit-skills-input");
    const interestsInput = document.getElementById("edit-interests-input");
    // Send authenticated requests to the backend.
    
    async function apiRequest(url, options = {}) {
    const headers = {
        Authorization: `Bearer ${token}`,
        ...(options.headers || {})
    };

    if (options.body && !(options.body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
    }

    const response = await fetch(url, {
        ...options,
        headers
    });

    if (response.status === 401) {
        localStorage.removeItem("access_token");
        window.location.href = "/auth/login";
        throw new Error("Your session has expired. Please log in again.");
    }

    let data = {};

    try {
        data = await response.json();
    } catch {
        data = {};
    }

    if (!response.ok) {
        let message = "Unable to complete the request.";

        if (Array.isArray(data.detail)) {
            message = data.detail
                .map(error => error.msg || "Invalid input")
                .join(", ");
        } else if (typeof data.detail === "string") {
            message = data.detail;
        }

        throw new Error(message);
    }

    return data;
}

    // Display text safely without inserting HTML.
    function setText(id, value, fallback = "") {
    const element = document.getElementById(id);

    if (element) {
        const textValue = value === null || value === undefined
            ? ""
            : String(value).trim();

        element.textContent = textValue !== ""
            ? textValue
            : fallback;
    }
}

    // Create skill and interest tags from API data.

    // Create skill and interest tags with circular remove buttons.
    function renderTags(id, values, emptyMessage, fieldName, otherValues) {
        const container = document.getElementById(id);
        container.replaceChildren();

        if (!Array.isArray(values) || values.length === 0) {
            const empty = document.createElement("p");
            empty.className = "text-sm text-slate-400";
            empty.textContent = emptyMessage;
            container.appendChild(empty);
            return;
        }

        values.forEach((value, index) => {
            const tag = document.createElement("span");
            tag.className =
                "inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-purple-50 text-purple-700 text-sm font-medium";

            const name = document.createElement("span");
            name.textContent = value;

            const removeButton = document.createElement("button");
            removeButton.type = "button";
            removeButton.textContent = "×";
            removeButton.setAttribute("aria-label", `Remove ${value}`);
            removeButton.className =
                "w-4 h-4 shrink-0 inline-flex items-center justify-center rounded-full bg-purple-200 hover:bg-purple-300 text-purple-800 text-xs font-bold leading-none p-0";

            removeButton.addEventListener("click", async () => {
                removeButton.disabled = true;

                const updatedValues = values.filter((_, i) => i !== index);

                const updatedData = fieldName === "skills"
                    ? {
                        skills: updatedValues,
                        interests: otherValues || []
                    }
                    : {
                        skills: otherValues || [],
                        interests: updatedValues
                    };

                try {
                    await apiRequest("/api/profile/skills-interests", {
                        method: "PUT",
                        body: JSON.stringify(updatedData)
                    });

                    await loadProfile();

                } catch (error) {
                    alert(error.message || "Unable to remove this item.");
                    removeButton.disabled = false;
                }
            });

            tag.appendChild(name);
            tag.appendChild(removeButton);
            container.appendChild(tag);
        });
    }


    // Display a valid website or GitHub URL.
    function setProfileLink(id, value, fallback = "Not added") {
        const link = document.getElementById(id);
        link.removeAttribute("href");
        link.textContent = fallback;

        if (!value) {
            return;
        }

        try {
            const url = new URL(value);

            if (!["https:", "http:"].includes(url.protocol)) {
                return;
            }

            link.href = url.href;
            link.textContent = value;
        } catch {
            // Invalid URLs are displayed as unavailable.
        }
    }

    // Load the logged-in user's profile.
    async function loadProfile() {
        try {
            const profile = await apiRequest("/api/profile");

            // Profile header.
            setText("profile-name", profile.full_name);
// Position
const roleElement = document.getElementById("profile-role");
const roleText = document.getElementById("profile-role-text");

roleText.textContent = profile.role_position
    ? String(profile.role_position)
    : "";

// Location
const locationElement = document.getElementById("profile-location");
const locationText = document.getElementById("profile-location-text");

if (profile.location) {
    locationText.textContent = String(profile.location);
    locationElement.classList.remove("hidden");
} else {
    locationText.textContent = "";
    locationElement.classList.add("hidden");
}
            // Profile picture or default avatar.
            const avatar = document.getElementById("profile-avatar");
            const initials = document.getElementById("profile-initials");

            // Always show the default silhouette first.
            avatar.classList.add("hidden");
            initials.classList.remove("hidden");

            if (profile.profile_picture_path) {
                avatar.onload = () => {
                    avatar.classList.remove("hidden");
                    initials.classList.add("hidden");
                };

                avatar.onerror = () => {
                    avatar.classList.add("hidden");
                    initials.classList.remove("hidden");
                };

                avatar.src = profile.profile_picture_path;
            } else {
                avatar.removeAttribute("src");
            }

            // About Me.
            setText("about-full-name", profile.full_name);
            setText("about-email", profile.email);
            setText("about-location", profile.location);
            setText("about-bio", profile.bio, "No bio added yet.");

            setProfileLink("about-website", profile.website_url);
            setProfileLink("about-github", profile.github_url);

            if (profile.created_at) {
                const date = new Date(profile.created_at);

                setText(
                    "about-joined",
                    Number.isNaN(date.getTime())
                        ? null
                        : date.toLocaleDateString()
                );
            } else {
                setText("about-joined", null);
            }

            // Four profile statistics.
            const stats = profile.statistics || {};

            setText("project-count", stats.projects);
            setText("completed-task-count", stats.completed_tasks);
            setText("shared-file-count", stats.shared_files);
            setText("message-count", stats.messages);

            // Skills and interests.
            renderTags(
                "profile-skills",
                profile.skills,
                "No skills added yet.",
                "skills",
                profile.interests
            );

            renderTags(
                "profile-interests",
                profile.interests,
                "No interests added yet.",
                "interests",
                profile.skills
            );

            // Fill Header Edit form.
            document.getElementById("edit-full-name").value =
                profile.full_name || "";

            document.getElementById("edit-role").value =
                profile.role_position || "";

            document.getElementById("edit-location").value =
                profile.location || "";

            // Fill About Me Edit form.
            document.getElementById("edit-about-full-name").value =
                profile.full_name || "";

            document.getElementById("edit-about-bio").value =
                profile.bio || "";

            document.getElementById("edit-about-location").value =
                profile.location || "";

            document.getElementById("edit-about-website").value =
                profile.website_url || "";

            document.getElementById("edit-about-github").value =
                profile.github_url || "";

            // Fill Skills & Interests Edit form.
            skillsInput.value = Array.isArray(profile.skills)
                ? profile.skills.join(", ")
                : "";

            interestsInput.value = Array.isArray(profile.interests)
                ? profile.interests.join(", ")
                : "";


        } catch (error) {
            console.error("Profile loading error:", error);
            window.alert("Unable to load your profile: " + error.message);
        }
    }

   // Open Header Edit modal.
editButton.addEventListener("click", async () => {
    await loadProfile();

    pictureInput.value = "";
    picturePreview.removeAttribute("src");
    picturePreview.classList.add("hidden");

    headerMessage.classList.add("hidden");
    modal.classList.remove("hidden");
});

// Open About Me Edit modal.
aboutEditButton.addEventListener("click", async () => {
    await loadProfile();

    aboutMessage.classList.add("hidden");
    aboutModal.classList.remove("hidden");
});

// Open Skills & Interests Edit modal.
skillsEditButton.addEventListener("click", async () => {
    await loadProfile();

    skillsMessage.classList.add("hidden");
    skillsModal.classList.remove("hidden");
});

    // Close Skills & Interests Edit modal.
    function closeSkillsModal() {
        skillsModal.classList.add("hidden");
    }

    skillsCloseButton.addEventListener("click", closeSkillsModal);
    skillsCancelButton.addEventListener("click", closeSkillsModal);

    skillsModal.addEventListener("click", (event) => {
        if (event.target === skillsModal) {
            closeSkillsModal();
        }
    });
    // Preview selected profile picture.
    pictureInput.addEventListener("change", () => {
        const file = pictureInput.files[0];

        if (!file) {
            picturePreview.classList.add("hidden");
            return;
        }

    
if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
    alert("Please select a JPG, PNG or WEBP image.");
    pictureInput.value = "";
    picturePreview.classList.add("hidden");
    return;
}

if (file.size > 2 * 1024 * 1024) {
    alert("Image size must be 2 MB or less.");
    pictureInput.value = "";
    picturePreview.classList.add("hidden");
    return;
}
  

        picturePreview.src = URL.createObjectURL(file);
        picturePreview.classList.remove("hidden");
    });
    // Close Header Edit modal.
    function closeModal() {
        modal.classList.add("hidden");
    }

    closeButton.addEventListener("click", closeModal);
    cancelButton.addEventListener("click", closeModal);

    modal.addEventListener("click", (event) => {
        if (event.target === modal) {
            closeModal();
        }
    });

    // Close About Me Edit modal.
    function closeAboutModal() {
        aboutModal.classList.add("hidden");
    }

    aboutCloseButton.addEventListener("click", closeAboutModal);
    aboutCancelButton.addEventListener("click", closeAboutModal);

    aboutModal.addEventListener("click", (event) => {
        if (event.target === aboutModal) {
            closeAboutModal();
        }
    });

    
// Save Header Edit changes.
editForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const updatedHeader = {
        full_name: document.getElementById("edit-full-name").value.trim(),
        role_position: document.getElementById("edit-role").value.trim() || null,
        location: document.getElementById("edit-location").value.trim() || null
    };

    saveButton.disabled = true;
    headerMessage.classList.remove("hidden");
    headerMessage.textContent = "Saving changes...";
    headerMessage.className = "text-sm text-slate-500";

    try {
        await apiRequest("/api/profile/header", {
            method: "PUT",
            body: JSON.stringify(updatedHeader)
        });

        // Upload profile picture if a new image was selected.
        if (pictureInput.files.length > 0) {
            const pictureData = new FormData();
            pictureData.append("file", pictureInput.files[0]);

            await apiRequest("/api/profile/picture", {
                method: "POST",
                body: pictureData
            });
        }

        await loadProfile();

        pictureInput.value = "";
        picturePreview.removeAttribute("src");
        picturePreview.classList.add("hidden");

        headerMessage.textContent = "Profile header updated successfully!";
        headerMessage.className = "text-sm text-green-600";

        closeModal();

    } catch (error) {
        await loadProfile();

        headerMessage.textContent = error.message;
        headerMessage.className = "text-sm text-red-600";

    } finally {
        saveButton.disabled = false;
    }
});

    // Save About Me changes.
    aboutForm.addEventListener("submit", async (event) => {
        event.preventDefault();
aboutMessage.classList.add("hidden");
aboutMessage.textContent = "";

        const updatedAbout = {
            full_name: document.getElementById("edit-about-full-name").value.trim(),
            bio: document.getElementById("edit-about-bio").value.trim() || null,
            location: document.getElementById("edit-about-location").value.trim() || null,
            website_url: document.getElementById("edit-about-website").value.trim() || null,
            github_url: document.getElementById("edit-about-github").value.trim() || null
        };
// Validate GitHub profile URL.
if (updatedAbout.github_url) {
    let githubUrl;

    try {
        githubUrl = new URL(updatedAbout.github_url);
    } catch {
        githubUrl = null;
    }

    if (
        !githubUrl ||
        githubUrl.protocol !== "https:" ||
        !["github.com", "www.github.com"].includes(
            githubUrl.hostname.toLowerCase()
        ) ||
        githubUrl.pathname.split("/").filter(Boolean).length !== 1 ||
        githubUrl.search ||
        githubUrl.hash
    ) {
        aboutMessage.textContent =
            "Invalid GitHub address. Please enter https://github.com/username";
        aboutMessage.className = "text-sm text-red-600";
        aboutMessage.classList.remove("hidden");
        return;
    }

    // Remove trailing slash from the GitHub URL.
    updatedAbout.github_url = updatedAbout.github_url.replace(/\/+$/, "");
}
        aboutSaveButton.disabled = true;
        aboutMessage.classList.remove("hidden");
        aboutMessage.textContent = "Saving changes...";
        aboutMessage.className = "text-sm text-slate-500";

        try {
            await apiRequest("/api/profile/about", {
                method: "PUT",
                body: JSON.stringify(updatedAbout)
            });

            await loadProfile();

            aboutMessage.textContent = "About Me updated successfully!";
            aboutMessage.className = "text-sm text-green-600";

            closeAboutModal();

        } catch (error) {
            aboutMessage.textContent = error.message;
            aboutMessage.className = "text-sm text-red-600";

        } finally {
            aboutSaveButton.disabled = false;
        }
    });


    // Save Skills & Interests changes.
    skillsForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const updatedSkills = {
            skills: skillsInput.value
                .split(",")
                .map(skill => skill.trim())
                .filter(skill => skill !== ""),

            interests: interestsInput.value
                .split(",")
                .map(interest => interest.trim())
                .filter(interest => interest !== "")
        };

        // Check that each skill and interest is 100 characters or fewer.
const allItems = [...updatedSkills.skills, ...updatedSkills.interests];

if (allItems.some(item => item.length > 100)) {
    skillsMessage.textContent =
        "Each skill and interest must be 100 characters or fewer.";
    skillsMessage.className = "text-sm text-red-600";
    skillsMessage.classList.remove("hidden");
    return;
}

        skillsSaveButton.disabled = true;
        skillsMessage.classList.remove("hidden");
        skillsMessage.textContent = "Saving changes...";
        skillsMessage.className = "text-sm text-slate-500";

        try {
            await apiRequest("/api/profile/skills-interests", {
                method: "PUT",
                body: JSON.stringify(updatedSkills)
            });

            await loadProfile();

            skillsMessage.textContent =
                "Skills and Interests updated successfully!";
            skillsMessage.className = "text-sm text-green-600";

            closeSkillsModal();

        } catch (error) {
            skillsMessage.textContent = error.message;
            skillsMessage.className = "text-sm text-red-600";

        } finally {
            skillsSaveButton.disabled = false;
        }
    });


    // Load profile information when the page opens.
    loadProfile();
});
