// Renders the "why did the model predict this?" bar chart.
// Reads the explanation data Flask embedded as JSON (real model output,
// nothing computed client-side) and draws it with Chart.js.
(function () {
    const dataEl = document.getElementById("explanation-data");
    const canvas = document.getElementById("explanation-chart");
    if (!dataEl || !canvas || typeof Chart === "undefined") return;

    let items;
    try {
        items = JSON.parse(dataEl.textContent);
    } catch (e) {
        return;
    }
    if (!Array.isArray(items) || items.length === 0) return;

    // Chart.js draws top-to-bottom; reverse so the #1 factor appears on top.
    const ordered = [...items].reverse();

    const labels = ordered.map((item) => item.friendly_name);
    const values = ordered.map((item) => item.impact);
    const colors = ordered.map((item) =>
        item.direction === "increase" ? "#C0392B" : "#1E8A5F"
    );

    new Chart(canvas.getContext("2d"), {
        type: "bar",
        data: {
            labels: labels,
            datasets: [{
                data: values,
                backgroundColor: colors,
                borderRadius: 6,
                barThickness: 22,
            }],
        },
        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 2.2,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: function (ctx) {
                            const val = ctx.raw;
                            const sign = val > 0 ? "+" : "";
                            return `${sign}${val.toFixed(1)} pts`;
                        },
                    },
                },
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: "Contribution to predicted risk (percentage points)",
                        font: { size: 11 },
                        color: "#64738C",
                    },
                    grid: { color: "#DCE4EC" },
                    ticks: { color: "#64738C", font: { size: 11 } },
                },
                y: {
                    grid: { display: false },
                    ticks: { color: "#14213D", font: { size: 12, weight: "600" } },
                },
            },
        },
    });
})();