const mapOrigin = location.origin === 'null' ? '*' : location.origin;

for (const figure of document.querySelectorAll('[data-map-controls]')) {
  const frame = figure.querySelector('iframe');
  const cutoff = figure.querySelector('[name=cutoff]');
  const opacity = figure.querySelector('[name=opacity]');
  const values = cutoff.dataset.values?.split(' ').map(Number);
  const cutoffLabel = figure.querySelector('.map-cutoff');
  const total = figure.querySelector('.map-total');
  const selection = figure.querySelector('.map-selection');
  const play = figure.querySelector('[data-play]');
  let timer;

  function update(reset = false) {
    const minutes = values ? values[Number(cutoff.value)] : Number(cutoff.value);
    const label = minutes + ' min';
    cutoffLabel.textContent = label;
    cutoff.setAttribute('aria-valuetext', label);
    frame.contentWindow.postMessage({
      type: 'cyplan-map-settings',
      cutoff: minutes,
      opacity: opacity ? Number(opacity.value) : undefined,
      reset,
    }, mapOrigin);
  }

  figure.addEventListener('input', () => update());
  frame.addEventListener('load', () => update());
  figure.querySelector('[data-reset]')?.addEventListener('click', () => update(true));
  play?.addEventListener('click', () => {
    if (timer !== undefined) {
      clearInterval(timer);
      timer = undefined;
      play.textContent = 'Play';
      return;
    }
    play.textContent = 'Pause';
    timer = setInterval(() => {
      const next = Number(cutoff.value) + Number(cutoff.step);
      cutoff.value = next > Number(cutoff.max) ? cutoff.min : next;
      update();
    }, 900);
  });
  window.addEventListener('message', event => {
    if (event.source !== frame.contentWindow || event.origin !== location.origin
        || event.data?.type !== 'cyplan-map-status') return;
    total.textContent = event.data.total ?? '';
    if (selection) selection.textContent = event.data.selection ?? '';
  });
}
