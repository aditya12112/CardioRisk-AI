// enhance.js — small, shared progressive enhancements used across the
// landing, auth, and dashboard pages. Every one of these degrades safely:
// without JS, forms still submit, timestamps still show real dates, and
// content is never hidden by default.
(function () {

    // ---- Password visibility toggle ----
    document.querySelectorAll('[data-toggle-password]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var input = document.getElementById(btn.getAttribute('data-toggle-password'));
            if (!input) return;
            var nowShowing = input.type === 'password';
            input.type = nowShowing ? 'text' : 'password';
            btn.classList.toggle('is-visible', nowShowing);
            btn.setAttribute('aria-label', nowShowing ? 'Hide password' : 'Show password');
        });
    });

    // ---- Relative timestamps, e.g. "2 hours ago" ----
    // Falls back to leaving the server-rendered date untouched if parsing fails.
    function relativeTime(dateStr) {
        var d = new Date(dateStr.replace(' ', 'T'));
        if (isNaN(d.getTime())) return null;
        var diffMs = Date.now() - d.getTime();
        var mins = Math.round(diffMs / 60000);
        if (mins < 1) return 'Just now';
        if (mins < 60) return mins + (mins === 1 ? ' minute ago' : ' minutes ago');
        var hours = Math.round(mins / 60);
        if (hours < 24) return hours + (hours === 1 ? ' hour ago' : ' hours ago');
        var days = Math.round(hours / 24);
        if (days < 30) return days + (days === 1 ? ' day ago' : ' days ago');
        return d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
    }

    document.querySelectorAll('[data-relative-time]').forEach(function (el) {
        var rel = relativeTime(el.getAttribute('data-relative-time'));
        if (rel) el.textContent = rel;
    });

    // ---- Time-of-day greeting ----
    document.querySelectorAll('[data-greeting]').forEach(function (el) {
        var hour = new Date().getHours();
        el.textContent = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';
    });

    // ---- Scroll reveal ----
    // Content is fully visible by default (no [data-reveal] base opacity in
    // CSS). Only elements this script actually reaches get the "start
    // hidden, animate in" treatment — so no-JS and reduced-motion users see
    // everything immediately, never a blank section.
    var prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if ('IntersectionObserver' in window && !prefersReducedMotion) {
        var revealEls = document.querySelectorAll('[data-reveal]');
        if (revealEls.length) {
            revealEls.forEach(function (el) { el.classList.add('reveal-ready'); });
            var observer = new IntersectionObserver(function (entries) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('reveal-visible');
                        observer.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.15, rootMargin: '0px 0px -40px 0px' });
            revealEls.forEach(function (el) { observer.observe(el); });
        }
    }

    // ---- Dashboard: open the AI Health Assistant from a quick-launch card ----
    document.querySelectorAll('[data-open-chat]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var chatToggle = document.getElementById('ai-chat-toggle');
            if (chatToggle) chatToggle.click();
        });
    });

})();