(() => {
  // 1. Theme toggle (respects OS preference until manually toggled)
  const root = document.documentElement;
  const savedTheme = localStorage.getItem("theme");
  if (savedTheme === "light" || savedTheme === "dark") {
    root.setAttribute("data-theme", savedTheme);
  }

  const themeBtn = document.getElementById("theme-toggle");
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const current = root.getAttribute("data-theme");
      const systemDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
      const isDark = current ? current === "dark" : systemDark;
      const next = isDark ? "light" : "dark";
      root.setAttribute("data-theme", next);
      localStorage.setItem("theme", next);
    });
  }

  // 2. Email reveal & copy (decoded from reversed base64 only on click)
  const emailBtn = document.getElementById("email-btn");
  if (emailBtn) {
    const label = emailBtn.querySelector(".email-label");
    emailBtn.addEventListener("click", async () => {
      const encoded = emailBtn.dataset.e || "";
      const addr = atob(encoded).split("").reverse().join("");
      if (label) label.textContent = addr;
      try {
        await navigator.clipboard.writeText(addr);
        emailBtn.title = "Copied to clipboard";
        if (label) {
          label.textContent = `${addr} · copied`;
          setTimeout(() => {
            label.textContent = addr;
          }, 1800);
        }
      } catch {
        window.location.href = `mailto:${addr}`;
      }
    });
  }

  // 3. Publications All / Selected filter
  const filterBtns = document.querySelectorAll(".filter-btn");
  const yearGroups = document.querySelectorAll(".year-group");

  filterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const mode = btn.dataset.filter;
      filterBtns.forEach((b) =>
        b.setAttribute("aria-pressed", String(b === btn))
      );

      yearGroups.forEach((group) => {
        let visibleCount = 0;
        group.querySelectorAll(".pub-item").forEach((item) => {
          const show = mode === "all" || item.dataset.selected === "true";
          item.classList.toggle("is-hidden", !show);
          if (show) visibleCount += 1;
        });
        group.classList.toggle("is-hidden", visibleCount === 0);
      });
    });
  });

  // 4. Expandable long author lists
  document.addEventListener("click", (e) => {
    const expandBtn = e.target.closest(".author-expand-btn");
    if (expandBtn) {
      const container = expandBtn.closest(".pub-authors");
      const shortSpan = container?.querySelector(".authors-short");
      const fullSpan = container?.querySelector(".authors-full");
      if (shortSpan && fullSpan) {
        shortSpan.hidden = true;
        fullSpan.hidden = false;
      }
      return;
    }

    // 5. BibTeX drawer toggle
    const bibBtn = e.target.closest(".bibtex-toggle");
    if (bibBtn) {
      const targetId = bibBtn.getAttribute("aria-controls");
      const box = targetId ? document.getElementById(targetId) : null;
      if (box) {
        const opening = box.hidden;
        box.hidden = !opening;
        bibBtn.setAttribute("aria-expanded", String(opening));
      }
      return;
    }

    // 6. Copy BibTeX
    const copyBtn = e.target.closest(".bibtex-copy");
    if (copyBtn) {
      const pre = copyBtn.closest(".bibtex-box")?.querySelector(".bibtex-pre");
      if (pre) {
        navigator.clipboard?.writeText(pre.textContent || "").then(() => {
          const prev = copyBtn.textContent;
          copyBtn.textContent = "Copied";
          setTimeout(() => {
            copyBtn.textContent = prev;
          }, 1500);
        });
      }
    }
  });
})();
