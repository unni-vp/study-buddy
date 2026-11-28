(() => {
  const legacyPrefix = 'study-buddy:topic-completed:';
  const prefix = 'study-buddy:revision:v1:';
  const controls = [...document.querySelectorAll('[data-revision-key]')];
  const scopes = [...document.querySelectorAll('[data-revision-scope]')];
  const markers = new Map(controls.map(control => [
    control, [...control.closest('.revision-rating').querySelectorAll('.revision-rating-markers button')]
  ]));
  const session = new Map();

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
      const keys = scope.dataset.revisionScope
        ? scope.dataset.revisionScope.split(' ')
        : [...scope.querySelectorAll('[data-revision-key]')].map(el => el.dataset.revisionKey);
      const counts = [0, 0, 0, 0];
      for (const key of keys) counts[level(key)]++;
      const total = keys.length;
      const rated = total - counts[0];
      const percent = amount => total ? Math.round(100 * amount / total) : 0;
      const summary = scope.querySelector('[data-revision-summary]');
      summary.querySelector('[data-revision-coverage]').textContent = `${percent(rated)}% complete (${rated}/${total})`;
      summary.querySelector('[data-revision-confidence]').textContent = `${percent(counts[2] + counts[3])}% high confidence or expert`;
      const meter = summary.querySelector('.revision-meter');
      meter.replaceChildren();
      counts.forEach((count, index) => {
        summary.querySelector(`[data-revision-count="${index}"]`).textContent = count;
        if (count) {
          const segment = document.createElement('span');
          segment.dataset.level = index;
          segment.style.flexGrow = count;
          meter.append(segment);
        }
      });
      const topicLabel = scope.querySelector(':scope > summary [data-revision-topic-label]');
      if (topicLabel) topicLabel.textContent = `${rated}/${total} rated · ${percent(counts[2] + counts[3])}% confident`;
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
