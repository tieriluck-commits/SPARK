const themeToggle = document.getElementById("theme-toggle");
const themeIcon = document.getElementById("theme-icon");
const themeMeta = document.querySelector('meta[name="theme-color"]');

const themes = {
    light: {
        color: "#f5f4fc",
        label: "Switch to dark theme",
        icon: `
            <circle cx="12" cy="12" r="4"></circle>
            <path d="M12 2v2"></path>
            <path d="M12 20v2"></path>
            <path d="m4.93 4.93 1.42 1.42"></path>
            <path d="m17.65 17.65 1.42 1.42"></path>
            <path d="M2 12h2"></path>
            <path d="M20 12h2"></path>
            <path d="m6.35 17.65-1.42 1.42"></path>
            <path d="m19.07 4.93-1.42 1.42"></path>
        `
    },
    dark: {
        color: "#0d0a1a",
        label: "Switch to light theme",
        icon: `
            <path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z"></path>
        `
    }
};

function applyTheme(theme, save = true) {
    if (!themes[theme]) {
        theme = "light";
    }

    document.documentElement.dataset.theme = theme;

    if (themeIcon) {
        themeIcon.innerHTML = themes[theme].icon;
    }

    if (themeToggle) {
        themeToggle.setAttribute("aria-label", themes[theme].label);
        themeToggle.setAttribute("title", themes[theme].label);
    }

    if (themeMeta) {
        themeMeta.setAttribute("content", themes[theme].color);
    }

    if (save) {
        try {
            localStorage.setItem("spark-theme", theme);
        } catch (error) {
            console.warn("Unable to save theme:", error);
        }
    }
}

function getSavedTheme() {
    try {
        const savedTheme = localStorage.getItem("spark-theme");

        if (savedTheme && themes[savedTheme]) {
            return savedTheme;
        }
    } catch (error) {
        console.warn("Unable to read saved theme:", error);
    }

    return "light";
}

applyTheme(getSavedTheme(), false);

if (themeToggle) {
    themeToggle.addEventListener("click", () => {
        const currentTheme = document.documentElement.dataset.theme;
        const nextTheme = currentTheme === "dark" ? "light" : "dark";

        const rect = themeToggle.getBoundingClientRect();
        const centerX = rect.left + rect.width / 2;
        const centerY = rect.top + rect.height / 2;

        const root = document.documentElement;

        root.style.setProperty("--theme-origin-x", `${centerX}px`);
        root.style.setProperty("--theme-origin-y", `${centerY}px`);

        if (document.startViewTransition) {
            const transition = document.startViewTransition(() => {
                applyTheme(nextTheme);
            });

            transition.finished.finally(() => {
                root.style.removeProperty("--theme-origin-x");
                root.style.removeProperty("--theme-origin-y");
            });
        } else {
            applyTheme(nextTheme);
            root.style.removeProperty("--theme-origin-x");
            root.style.removeProperty("--theme-origin-y");
        }
    });
}

/* COPY BUTTONS */

function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
        return navigator.clipboard.writeText(text);
    }

    return new Promise((resolve, reject) => {
        const textarea = document.createElement("textarea");

        textarea.value = text;
        textarea.style.position = "fixed";
        textarea.style.opacity = "0";

        document.body.appendChild(textarea);
        textarea.select();

        const successful = document.execCommand("copy");
        textarea.remove();

        if (successful) {
            resolve();
        } else {
            reject(new Error("Copy failed"));
        }
    });
}

const svg = (paths) =>
    `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`;

const copyIcons = {
    idle: svg('<rect x="9" y="9" width="11" height="11" rx="2"></rect><path d="M5 15H4.5A1.5 1.5 0 0 1 3 13.500v-9A1.5 1.5 0 0 1 4.5 3h9A1.5 1.5 0 0 1 15 4.500V5"></path>'),
    done: svg('<path d="m5 12.5 4.5 4.5L19 7.500"></path>'),
    failed: svg('<path d="M6 6l12 12M18 6 6 18"></path>')
};

document.querySelectorAll(".docs-content pre, .example-code pre").forEach((pre) => {
    const code = pre.querySelector("code");
    if (!code) return;

    // The button lives outside the <pre> so it stays put when long code scrolls.
    const block = document.createElement("div");
    block.className = "code-block";
    if (!code.textContent.includes("\n")) block.classList.add("single-line");
    pre.replaceWith(block);
    block.appendChild(pre);

    const button = document.createElement("button");
    button.className = "copy-code";
    button.type = "button";

    const setState = (state, label) => {
        button.innerHTML = copyIcons[state];
        button.dataset.state = state;
        button.title = label;
        button.setAttribute("aria-label", label);
    };
    setState("idle", "Copy code");

    let timer;
    button.addEventListener("click", async () => {
        try {
            await copyText(code.textContent);
            setState("done", "Copied");
        } catch (error) {
            setState("failed", "Copy failed");
        }
        clearTimeout(timer);
        timer = setTimeout(() => setState("idle", "Copy code"), 1600);
    });

    block.appendChild(button);
});

/* 3D TILT */

const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

document.querySelectorAll(".tilt").forEach((card) => {
    card.addEventListener("pointermove", (event) => {
        if (reducedMotion.matches || event.pointerType === "touch") return;

        const rect = card.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width;
        const y = (event.clientY - rect.top) / rect.height;

        card.style.setProperty("--rx", `${(0.5 - y) * 16}deg`);
        card.style.setProperty("--ry", `${(x - 0.5) * 18}deg`);
        card.style.setProperty("--mx", `${x * 100}%`);
        card.style.setProperty("--my", `${y * 100}%`);
    });

    card.addEventListener("pointerleave", () => {
        card.style.removeProperty("--rx");
        card.style.removeProperty("--ry");
    });
});

/* EXPLODED UI WINDOW: layers separate as you scroll */

const exploded = document.querySelector(".exploded");

if (exploded) {
    let queued = false;

    const update = () => {
        queued = false;
        const rect = exploded.getBoundingClientRect();
        const raw = (window.innerHeight - rect.top) / (window.innerHeight * 0.5 + rect.height * 0.5);
        const open = reducedMotion.matches ? 1 : Math.min(Math.max(raw, 0), 1);
        exploded.style.setProperty("--open", open.toFixed(3));
    };

    const queue = () => {
        if (!queued) {
            queued = true;
            requestAnimationFrame(update);
        }
    };

    window.addEventListener("scroll", queue, { passive: true });
    window.addEventListener("resize", queue);
    update();
}

/* DOCS: highlight the section being read */

const docsLinks = [...document.querySelectorAll(".docs-nav a")];

if (docsLinks.length) {
    const headings = docsLinks.map((link) => document.querySelector(link.getAttribute("href")));

    const mark = () => {
        let current = 0;
        headings.forEach((heading, i) => {
            if (heading && heading.getBoundingClientRect().top < 160) current = i;
        });
        docsLinks.forEach((link, i) => link.classList.toggle("active", i === current));
    };

    window.addEventListener("scroll", mark, { passive: true });
    mark();
}