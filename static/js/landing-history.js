(function () {
  if (!window.history || !window.history.pushState || !window.history.replaceState) return;

  const key = 'interviewBotLandingBoundary';
  const current = window.history.state;
  if (!current || current[key] !== 'guard') {
    const state = current && typeof current === 'object' ? current : {};
    window.history.replaceState({ ...state, [key]: 'base' }, '', window.location.href);
    window.history.pushState({ ...state, [key]: 'guard' }, '', window.location.href);
  }

  window.addEventListener('popstate', function (event) {
    if (event.state && event.state[key] === 'base') {
      window.history.pushState({ ...event.state, [key]: 'guard' }, '', window.location.href);
    }
  });
})();
