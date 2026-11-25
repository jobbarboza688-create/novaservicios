const canvas = document.getElementById('project-chart');
if (canvas && typeof Chart !== 'undefined') {
  const data = JSON.parse(document.getElementById('chart-data').textContent);
  new Chart(canvas, {type: 'bar', data: {labels: data.labels, datasets: [{label: 'Avance actual (%)', data: data.values, backgroundColor: '#237c76', borderRadius: 5}]}, options: {responsive: true, maintainAspectRatio: false, plugins: {legend: {display: false}}, scales: {y: {beginAtZero: true, max: 100, ticks: {callback: v => v + '%'}}, x: {grid: {display: false}}}}});
}
