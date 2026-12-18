const report = JSON.parse(document.getElementById("report").textContent);
document.fonts.ready.then(() => {
  const { chart, result } = report;
  if (chart) {
    const x = result.columns.indexOf(chart.x), y = result.columns.indexOf(chart.y);
    Chart.defaults.font.family = "Vazirmatn";
    new Chart(document.getElementById("chart"), {
      type: chart.type,
      data: { labels: result.rows.map(r => r[x]),
              datasets: [{ label: chart.y, data: result.rows.map(r => r[y]),
                           backgroundColor: "#0b63e5", borderColor: "#0b63e5" }] },
      options: { animation: false, responsive: false },
    });
  }
  setTimeout(() => window.print(), 300);
});
