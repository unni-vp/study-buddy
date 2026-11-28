(() => {
  const legacyPrefix = 'study-buddy:topic-completed:';
  const prefix = 'study-buddy:revision:v1:';
  const controls = [...document.querySelectorAll('[data-revision-key]')];
  const scopes = [...document.querySelectorAll('[data-revision-scope]')];
  const markers = new Map(controls.map(control => [
    control, [...control.closest('.revision-rating').querySelectorAll('.revision-rating-markers button')]
  ]));
  const session = new Map();
  const confidenceWeights = [0, 2, 6, 10];

  try {
    for (let i = localStorage.length - 1; i >= 0; i--) {
      const key = localStorage.key(i);
      if (key?.startsWith(legacyPrefix)) localStorage.removeItem(key);
    }
  } catch {
    // Storage may be blocked. Ratings can still be used for this visit.
  }

  function level(key) {
    if (session.has(key)) return session.get(key);
    try {
      const value = Number(localStorage.getItem(prefix + key));
      return Number.isInteger(value) && value >= 0 && value <= 3 ? value : 0;
    } catch {
      return 0;
    }
  }

  function update() {
    for (const control of controls) {
      control.value = level(control.dataset.revisionKey);
      const rating = control.closest('.revision-rating');
      const label = control.dataset.levelLabels.split('|')[Number(control.value)];
      rating.dataset.level = control.value;
      for (const marker of markers.get(control)) {
        marker.setAttribute('aria-pressed', String(marker.dataset.level === control.value));
        marker.disabled = false;
      }
      control.setAttribute('aria-valuetext', label);
      control.disabled = false;
    }
    for (const scope of scopes) {
      const keys = scope.dataset.revisionScope.split(' ').filter(Boolean);
      let started = 0;
      let confidenceTotal = 0;
      for (const key of keys) {
        const rating = level(key);
        if (rating > 0) started++;
        confidenceTotal += confidenceWeights[rating];
      }
      const completion = keys.length ? Math.round(100 * started / keys.length) : 0;
      const confidence = keys.length ? confidenceTotal / keys.length : 0;
      scope.querySelector('[data-revision-coverage]').textContent = `${completion}%`;
      const badge = scope.querySelector('[data-revision-confidence]');
      badge.textContent = `Confidence ${confidence.toFixed(2)}/10`;
      // Use the midpoints between the three rated levels to colour the score.
      badge.dataset.level = confidence === 0 ? 0 : confidence < 4 ? 1 : confidence < 8 ? 2 : 3;
    }
  }

  for (const control of controls) {
    const save = () => {
      const key = control.dataset.revisionKey;
      try {
        if (control.value === '0') localStorage.removeItem(prefix + key);
        else localStorage.setItem(prefix + key, control.value);
        session.delete(key);
      } catch {
        session.set(key, Number(control.value));
        if (!control.parentElement.nextElementSibling?.matches('.revision-storage-message')) {
          const message = document.createElement('span');
          message.className = 'revision-storage-message';
          message.setAttribute('role', 'status');
          message.textContent = 'Browser storage is unavailable. This rating will last until you leave this page.';
          control.parentElement.after(message);
        }
      }
      update();
    };
    control.addEventListener('input', save);
    control.addEventListener('change', save);
    for (const marker of markers.get(control)) {
      marker.addEventListener('click', () => {
        control.value = marker.dataset.level;
        save();
      });
    }
  }

  window.addEventListener('pageshow', update);
  window.addEventListener('storage', event => {
    if (event.key === null || event.key.startsWith(prefix)) update();
  });
  update();
})();
