const chartData = document.getElementById('chart-data');
if (chartData) {
  if (typeof Chart === 'undefined') {
    document.getElementById('chart-message').hidden = false;
  } else {
    const series = JSON.parse(chartData.textContent);
    const colors = ['#1558b0','#15803d','#be123c','#7c3aed','#b45309','#0e7490', '#4338ca','#a21caf','#4d7c0f','#c2410c','#334155','#047857'];
    document.querySelectorAll('[data-series]').forEach(canvas => {
      const s = series[Number(canvas.dataset.series)];
      const values = s.values.filter(value => value !== null);
      const low = Math.min(...values), high = Math.max(...values);
      new Chart(canvas, {
        type: 'line',
        data: {labels: s.labels, datasets: [{label: s.nome, data: s.values,
          borderColor: '#16428B', backgroundColor: 'rgba(217,226,255,.45)', fill: 'start',
          pointBackgroundColor: context => context.dataIndex === s.values.length - 1 ? '#002C69' : '#16428B',
          pointBorderColor: '#FFFFFF', pointBorderWidth: 1.5,
          pointRadius: context => context.dataIndex === s.values.length - 1 ? 4.5 : 3,
          pointHoverRadius: 5, pointHitRadius: 12, borderWidth: 2.2, tension: 0, spanGaps: false, clip: false}]},
        options: {responsive: true, maintainAspectRatio: false, animation: false,
          interaction: {mode: 'index', intersect: false},
          onHover: (event, elements) => {
            canvas.style.cursor = elements.length ? 'pointer' : 'default';
            if (elements.length) {
              const i = elements[0].index;
              const tip = document.getElementById(`series-tip-${canvas.dataset.series}`);
              if (tip) tip.textContent = `${s.labels[i].slice(0,3).toLowerCase().replace(/^./, c => c.toUpperCase())}: ${s.values[i]}º`;
            }
          },
          layout: {padding: {top: 14, bottom: 14, left: 30, right: 30}},
          scales: {y: {display: false, reverse: true, min: low === high ? low - 1 : low, max: low === high ? high + 1 : high},
            x: {display: false}},
          plugins: {legend: {display: false}, tooltip: {enabled: true, displayColors: false,
            callbacks: {title: items => s.labels[items[0].dataIndex], label: item => `Posição ${item.parsed.y}º`}}}
        }
      });
    });
    if (document.getElementById('history-chart')) {
      const emphasizeHistoryLine = {
        id: 'emphasizeHistoryLine',
        afterEvent(chart, args) {
          if (args.replay) return;
          const event = args.event;
          let focused = null;
          if (args.inChartArea && event.type !== 'mouseout') {
            const {ctx} = chart;
            const ratio = chart.currentDevicePixelRatio;
            ctx.save();
            ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
            ctx.lineWidth = 12;
            ctx.lineCap = 'round';
            ctx.lineJoin = 'round';
            for (let index = 0; index < chart.data.datasets.length; index++) {
              if (!chart.isDatasetVisible(index)) continue;
              const meta = chart.getDatasetMeta(index);
              ctx.beginPath();
              meta.dataset.path(ctx);
              const onLine = ctx.isPointInStroke(event.x * ratio, event.y * ratio);
              const onPoint = meta.data.some(point => !point.skip && point.inRange(event.x, event.y));
              if (onLine || onPoint) {focused = index; break;}
            }
            ctx.restore();
          }
          if (chart.$focusedDataset === focused) return;
          chart.$focusedDataset = focused;
          chart.canvas.style.cursor = focused === null ? 'default' : 'pointer';
          chart.data.datasets.forEach((dataset, index) => {
            const color = colors[index % colors.length];
            const active = index === focused;
            const faded = focused !== null && !active;
            dataset.borderColor = dataset.backgroundColor = faded ? `${color}66` : color;
            dataset.pointBorderColor = dataset.borderColor;
            dataset.borderWidth = active ? 4 : 2;
            dataset.pointRadius = active ? 5 : 3;
            dataset.order = active ? -1 : 0;
          });
          chart.update('none');
          args.changed = true;
        }
      };
      const historyValues = series.flatMap(item => item.values).filter(Number.isFinite);
      const historyTopPadding = Math.max(2, Math.max(1, ...historyValues) * 0.12);
      new Chart(document.getElementById('history-chart'), {
        type: 'line', plugins: [emphasizeHistoryLine],
        data: {labels: series[0]?.labels || [], datasets: series.map((s, i) => ({
          label: s.nome, data: s.values, borderColor: colors[i % colors.length],
          backgroundColor: colors[i % colors.length], borderWidth: 2, pointRadius: 3, spanGaps: false, tension: 0.15
        }))},
        options: {responsive: true, maintainAspectRatio: false,
          interaction: {mode: 'index', intersect: false},
          scales: {y: {reverse: true, min: 1 - historyTopPadding, title: {display: true, text: 'Posição'},
            ticks: {precision: 0, callback: value => value >= 1 ? value : ''},
            grid: {color: context => context.tick.value < 1 ? 'transparent' : '#e5e7eb'}}},
          plugins: {legend: {labels: {
            sort: (a, b) => a.text.localeCompare(b.text, 'pt-BR', {sensitivity: 'base'}),
            generateLabels: chart => Chart.defaults.plugins.legend.labels.generateLabels(chart).map(item => ({
              ...item,
              fontColor: chart.$focusedDataset == null || item.datasetIndex === chart.$focusedDataset
                ? '#172b45' : '#172b4580'
            }))
          }}, tooltip: {filter: item => item.chart.$focusedDataset === item.datasetIndex,
            callbacks: {label: item => `${item.dataset.label}: posição ${item.parsed.y}`}}}}
      });
    }
  }
}

// Tooltip descriptions are available to assistive technology; Escape dismisses the visual bubble.
const cumulativeRows = document.querySelectorAll('.cumulative-row');
cumulativeRows.forEach(row => {
  const restoreTooltip = () => {delete row.dataset.tooltipDismissed;};
  row.addEventListener('mouseenter', restoreTooltip);
  row.addEventListener('focusin', restoreTooltip);
});
document.addEventListener('keydown', event => {
  if (event.key !== 'Escape') return;
  cumulativeRows.forEach(row => {
    if (row.matches(':hover') || row.contains(document.activeElement)) row.dataset.tooltipDismissed = 'true';
  });
});
