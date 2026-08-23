// AI Health Assistant — floating widget behavior.
// Sends messages to our own /chat Flask route only. No API key or
// third-party LLM call ever happens in this file.
(function () {
    const toggle = document.getElementById("ai-chat-toggle");
    const panel = document.getElementById("ai-chat-panel");
    const closeBtn = document.getElementById("ai-chat-close");
    const form = document.getElementById("ai-chat-form");
    const input = document.getElementById("ai-chat-input");
    const messages = document.getElementById("ai-chat-messages");

    if (!toggle || !panel || !form) return; // widget not on this page

    let history = [];
    let open = false;

    // Check if the page was manually reloaded/refreshed
    const navigationEntries = performance.getEntriesByType("navigation");
    if (navigationEntries.length > 0 && navigationEntries[0].type === "reload") {
        sessionStorage.removeItem("ai_chat_history");
        sessionStorage.removeItem("ai_chat_open");
    }

    function setOpen(next) {
        open = next;
        panel.hidden = !open;
        toggle.setAttribute("aria-expanded", String(open));
        toggle.classList.toggle("is-open", open);
        sessionStorage.setItem("ai_chat_open", String(open));
        if (open) input.focus();
    }

    toggle.addEventListener("click", () => setOpen(!open));
    closeBtn.addEventListener("click", () => setOpen(false));
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && open) setOpen(false);
    });
    function formatMarkdown(text) {
        // Escape HTML to prevent XSS
        let escaped = text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");

        const lines = escaped.split("\n");
        let inList = false;
        let result = [];

        for (let line of lines) {
            let trimmed = line.trim();

            // Horizontal rule
            if (trimmed === "---") {
                if (inList) { result.push("</ul>"); inList = false; }
                result.push('<hr style="border: 0; border-top: 1px solid var(--border, #DCE4EC); margin: 10px 0;">');
                continue;
            }

            // Headers
            if (trimmed.startsWith("###")) {
                if (inList) { result.push("</ul>"); inList = false; }
                const headerText = trimmed.replace(/^###\s*/, "");
                result.push(`<h4 style="font-size: 13.5px; font-weight: 700; color: var(--ink, #0B2545); margin: 12px 0 6px 0;">${headerText}</h4>`);
                continue;
            }

            // Bullet list
            if (trimmed.startsWith("* ") || trimmed.startsWith("- ")) {
                if (!inList) { result.push('<ul style="margin: 6px 0; padding-left: 16px; list-style-type: disc;">'); inList = true; }
                let content = trimmed.substring(2);
                content = content.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
                result.push(`<li style="margin-bottom: 4px; line-height: 1.4;">${content}</li>`);
                continue;
            }

            // Regular line
            if (inList) { result.push("</ul>"); inList = false; }

            if (trimmed === "") {
                result.push("<br>");
            } else {
                let content = trimmed.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
                result.push(`<p style="margin: 4px 0; line-height: 1.45;">${content}</p>`);
            }
        }

        if (inList) result.push("</ul>");

        // Clean up adjacent <br> tags
        return result.join("\n").replace(/(<br>\n?){2,}/g, "<br>");
    }

    function addMessage(text, role) {
        const el = document.createElement("div");
        el.className = "ai-msg ai-msg--" + (role === "user" ? "user" : "bot");
        if (role === "user") {
            el.textContent = text;
        } else {
            el.innerHTML = formatMarkdown(text);
        }
        messages.appendChild(el);
        messages.scrollTop = messages.scrollHeight;
        return el;
    }

    function addTypingIndicator() {
        const el = document.createElement("div");
        el.className = "ai-msg ai-msg--bot ai-msg--typing";
        el.innerHTML = "<span></span><span></span><span></span>";
        messages.appendChild(el);
        messages.scrollTop = messages.scrollHeight;
        return el;
    }

    // Restore chat history from sessionStorage
    const saved = sessionStorage.getItem("ai_chat_history");
    if (saved) {
        try {
            history = JSON.parse(saved);
            history.forEach(msg => {
                addMessage(msg.content, msg.role === "assistant" ? "bot" : "user");
            });
        } catch (e) {
            history = [];
        }
    }

    // Restore panel open state
    const savedOpen = sessionStorage.getItem("ai_chat_open");
    if (savedOpen === "true") {
        setOpen(true);
    }

    form.addEventListener("submit", async function (e) {
        e.preventDefault();
        const text = input.value.trim();
        if (!text) return;

        addMessage(text, "user");
        history.push({ role: "user", content: text });
        sessionStorage.setItem("ai_chat_history", JSON.stringify(history));
        input.value = "";
        input.disabled = true;

        const typingEl = addTypingIndicator();

        try {
            const res = await fetch("/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: text, history: history.slice(-10) }),
            });
            const data = await res.json();
            typingEl.remove();

            const reply = data.reply || "Sorry, something went wrong.";
            addMessage(reply, "bot");
            history.push({ role: "assistant", content: reply });
            sessionStorage.setItem("ai_chat_history", JSON.stringify(history));
        } catch (err) {
            typingEl.remove();
            addMessage("Sorry, I couldn't reach the assistant. Please try again.", "bot");
        } finally {
            input.disabled = false;
            input.focus();
        }
    });
})();