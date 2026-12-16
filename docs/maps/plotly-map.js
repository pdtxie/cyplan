const payload = JSON.parse(document.getElementById('map-data').textContent);
const plot = document.getElementById('map');
const mapOrigin = location.origin === 'null' ? '*' : location.origin;
const indicator = new URLSearchParams(location.search).get('indicator');
const inter = new FontFace('Inter', 'url(../fonts/inter.woff2)', {weight: '100 900'});
document.fonts.add(inter);
const fontReady = inter.load().catch(() => {});
const layout = {
  map: {
    center: payload.center,
    zoom: 11.2 + Math.log2(Math.min(1, plot.clientWidth / 520)),
    style: 'https://basemaps.cartocdn.com/gl/positron-nolabels-gl-style/style.json',
  },
  margin: {t: 0, r: 0, b: 0, l: 0},
  font: {family: 'Inter, sans-serif', weight: 400},
  showlegend: false,
};
const config = {responsive: true, displayModeBar: false, scrollZoom: true};

function mapLayer(trace) {
  return {...trace, geojson: payload.geojson, visible: true, showscale: false, showlegend: false};
}

if (payload.cutoffs) {
  let cutoff = 15;
  const layers = payload.cutoffs[cutoff];
  const ready = fontReady.then(() => Plotly.newPlot(plot, [...layers.map(mapLayer), payload.stations], layout, config));
  const number = new Intl.NumberFormat('en-US');

  function report(minutes) {
    const residents = payload.cutoffs[minutes][0].customdata.reduce((sum, row) => sum + row[2], 0);
    parent.postMessage({type: 'cyplan-map-status', total: number.format(residents) + ' residents within the cutoff'}, mapOrigin);
  }

  ready.then(() => report(cutoff));
  window.addEventListener('message', async event => {
    if (event.source !== parent || event.origin !== location.origin
        || event.data?.type !== 'cyplan-map-settings'
        || !Object.hasOwn(payload.cutoffs, event.data.cutoff)) return;
    cutoff = event.data.cutoff;
    await ready;
    const next = payload.cutoffs[cutoff];
    await Plotly.restyle(plot, {
      locations: next.map(trace => trace.locations),
      customdata: next.map(trace => trace.customdata),
      z: next.map(trace => trace.z),
    }, [0, 1]);
    report(cutoff);
  });
} else {
  const trace = Object.hasOwn(payload.indicators, indicator)
    ? payload.indicators[indicator] : payload.indicators.walk;
  fontReady.then(() => Plotly.newPlot(plot, [mapLayer(trace), payload.stations], layout, config));
}
