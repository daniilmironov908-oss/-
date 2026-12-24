let chart = null;

async function loadMetrics() {
  const metrics = await (await fetch('/api/metrics')).json();
  const sel = document.getElementById('metric');
  sel.innerHTML = metrics.map(m =>
    `<option value="${m.id}">${m.source} / ${m.name}</option>`).join('');
  if (metrics.length) refresh();
}

async function refresh() {
  const metricId = document.getElementById('metric').value;
  const hours = document.getElementById('period').value;
  if (!metricId) return;

  const to = new Date().toISOString();
  const from = new Date(Date.now() - hours * 3600 * 1000).toISOString();

  const [rows, agg] = await Promise.all([
    fetch(`/api/measurements?metric_id=${metricId}&from=${from}&to=${to}`).then(r => r.json()),
    fetch(`/api/aggregates?metric_id=${metricId}&from=${from}&to=${to}`).then(r => r.json()),
  ]);

  document.getElementById('agg').textContent =
    `Среднее: ${agg.aggregates?.avg?.toFixed(2) ?? '—'}, ` +
    `мин: ${agg.aggregates?.min ?? '—'}, макс: ${agg.aggregates?.max ?? '—'}, ` +
    `тренд: ${agg.trend ?? '—'}`;

  const sorted = rows.slice().reverse();
  const labels = sorted.map(r => r.measured_at);
  const values = sorted.map(r => r.value);

  if (chart) {
    chart.data.labels = labels;
    chart.data.datasets[0].data = values;
    chart.update();
  } else {
    chart = new Chart(document.getElementById('chart'), {
      type: 'line',
      data: { labels, datasets: [{ label: 'Значение', data: values, tension: 0.2 }] },
    });
  }
}

document.getElementById('metric').addEventListener('change', refresh);
document.getElementById('period').addEventListener('change', refresh);

loadMetrics();
setInterval(refresh, 30000); 