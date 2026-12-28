/**
 * Rural Employment and Skill Development Resource Finder
 * Client-side interactivity:
 *   1. Real-time Trie-powered autocomplete dropdown (/api/autocomplete)
 *   2. Keyboard navigation (ArrowUp, ArrowDown, Enter, Escape)
 *   3. Auto-dismissing success/info flash alerts & confirmation dialogs
 */

document.addEventListener("DOMContentLoaded", () => {
  initTrieAutocomplete();
  initConfirmForms();
  initPasswordToggles();
  autoDismissAlerts();
});

function initTrieAutocomplete() {
  const inputs = document.querySelectorAll("[data-autocomplete-scope]");
  inputs.forEach((input) => {
    const scope = input.getAttribute("data-autocomplete-scope") || "all";
    const wrapper = input.closest(".autocomplete-wrapper") || input.parentElement;
    if (!wrapper) return;
    wrapper.classList.add("autocomplete-wrapper");

    const dropdown = document.createElement("div");
    dropdown.className = "autocomplete-dropdown";
    dropdown.setAttribute("role", "listbox");
    wrapper.appendChild(dropdown);

    let activeIndex = -1;
    let currentItems = [];
    let debounceTimer = null;

    const closeDropdown = () => {
      dropdown.classList.remove("show");
      dropdown.innerHTML = "";
      activeIndex = -1;
      currentItems = [];
    };

    const escapeHtml = (str) => {
      const div = document.createElement("div");
      div.textContent = str == null ? "" : String(str);
      return div.innerHTML;
    };

    const selectSuggestion = (text) => {
      input.value = text;
      closeDropdown();
      const form = input.closest("form");
      if (form) form.submit();
    };

    const renderSuggestions = (suggestions, prefix) => {
      if (!suggestions || suggestions.length === 0) {
        closeDropdown();
        return;
      }
      currentItems = suggestions;
      activeIndex = -1;

      let html = `
        <div class="autocomplete-header">
          <span><i class="bi bi-diagram-3 me-1"></i>Trie Suggestions for "${escapeHtml(prefix)}"</span>
          <span class="badge bg-success-subtle text-success">${suggestions.length}</span>
        </div>`;

      suggestions.forEach((item, idx) => {
        const meta = (item.metadata && item.metadata[0]) || {};
        const typeLabel = meta.type
          ? meta.type.charAt(0).toUpperCase() + meta.type.slice(1)
          : "Match";
        const subtitle = meta.subtitle ? ` · ${escapeHtml(meta.subtitle)}` : "";
        html += `
          <div class="autocomplete-item" role="option" data-index="${idx}">
            <div>
              <div class="autocomplete-item-title">${escapeHtml(item.text)}</div>
              <div class="autocomplete-item-meta">${escapeHtml(typeLabel)}${subtitle}</div>
            </div>
            <span class="badge bg-light text-secondary border">Select</span>
          </div>`;
      });

      dropdown.innerHTML = html;
      dropdown.classList.add("show");

      dropdown.querySelectorAll(".autocomplete-item").forEach((el) => {
        el.addEventListener("mousedown", (e) => {
          e.preventDefault();
          const idx = parseInt(el.getAttribute("data-index"), 10);
          if (!Number.isNaN(idx) && currentItems[idx]) {
            selectSuggestion(currentItems[idx].text);
          }
        });
      });
    };

    const fetchSuggestions = async (query) => {
      try {
        const url = `/api/autocomplete?q=${encodeURIComponent(query)}&scope=${encodeURIComponent(scope)}`;
        const resp = await fetch(url, { headers: { Accept: "application/json" } });
        if (!resp.ok) return;
        const data = await resp.json();
        if (input.value.trim().toLowerCase() === query.toLowerCase()) {
          renderSuggestions(data.suggestions || [], query);
        }
      } catch (_err) {
        closeDropdown();
      }
    };

    input.addEventListener("input", () => {
      const value = input.value.trim();
      clearTimeout(debounceTimer);
      if (value.length < 1) {
        closeDropdown();
        return;
      }
      debounceTimer = setTimeout(() => fetchSuggestions(value), 140);
    });

    input.addEventListener("keydown", (e) => {
      if (!dropdown.classList.contains("show") || currentItems.length === 0) return;
      const nodes = dropdown.querySelectorAll(".autocomplete-item");
      if (e.key === "ArrowDown") {
        e.preventDefault();
        activeIndex = (activeIndex + 1) % nodes.length;
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        activeIndex = (activeIndex - 1 + nodes.length) % nodes.length;
      } else if (e.key === "Enter" && activeIndex >= 0) {
        e.preventDefault();
        selectSuggestion(currentItems[activeIndex].text);
        return;
      } else if (e.key === "Escape") {
        closeDropdown();
        return;
      } else {
        return;
      }
      nodes.forEach((n, i) => n.classList.toggle("active", i === activeIndex));
      if (nodes[activeIndex]) {
        nodes[activeIndex].scrollIntoView({ block: "nearest" });
      }
    });

    input.addEventListener("blur", () => {
      setTimeout(closeDropdown, 160);
    });
  });
}

function initConfirmForms() {
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (e) => {
      const msg = form.getAttribute("data-confirm");
      if (msg && !window.confirm(msg)) {
        e.preventDefault();
      }
    });
  });
}

function initPasswordToggles() {
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-password");
      const field = document.getElementById(targetId);
      if (!field) return;
      const isPassword = field.getAttribute("type") === "password";
      field.setAttribute("type", isPassword ? "text" : "password");
      btn.innerHTML = isPassword
        ? '<i class="bi bi-eye-slash"></i>'
        : '<i class="bi bi-eye"></i>';
    });
  });
}

function autoDismissAlerts() {
  document.querySelectorAll(".alert[data-auto-dismiss='true']").forEach((alertEl) => {
    setTimeout(() => {
      if (window.bootstrap && window.bootstrap.Alert) {
        const instance = window.bootstrap.Alert.getOrCreateInstance(alertEl);
        instance.close();
      }
    }, 5500);
  });
}
