const canvas = document.getElementById('project-chart');
if (canvas && typeof Chart !== 'undefined') {
  const data = JSON.parse(document.getElementById('chart-data').textContent);
  new Chart(canvas, {type: 'bar', data: {labels: data.labels, datasets: [{label: 'Avance actual (%)', data: data.values, backgroundColor: ['#ac8caf', '#82b9b0', '#e9c878'], borderRadius: 5, maxBarThickness: 90}]}, options: {responsive: true, maintainAspectRatio: false, plugins: {legend: {display: false}}, scales: {y: {beginAtZero: true, max: 100, ticks: {callback: v => v + '%'}}, x: {grid: {display: false}}}}});
}
