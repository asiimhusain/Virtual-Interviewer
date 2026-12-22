// Keep every page in sync with the device's color scheme.
(function () {
  const body = document.body;
  if (!body) return;

  const mediaQuery = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;

  const applySystemTheme = () => {
    const theme = mediaQuery && mediaQuery.matches ? 'theme-dark' : 'theme-light';
    body.classList.remove('theme-light', 'theme-dark');
    body.classList.add(theme);
    body.dataset.theme = theme;
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme === 'theme-dark' ? 'dark' : 'light';
    document.dispatchEvent(new CustomEvent('iv-theme-change', { detail: { theme } }));
  };

  applySystemTheme();

  if (mediaQuery) {
    if (typeof mediaQuery.addEventListener === 'function') {
      mediaQuery.addEventListener('change', applySystemTheme);
    } else if (typeof mediaQuery.addListener === 'function') {
      mediaQuery.addListener(applySystemTheme);
    }
  }

  window.ivTheme = {
    currentTheme: () => body.classList.contains('theme-dark') ? 'theme-dark' : 'theme-light',
    refresh: applySystemTheme
  };
})();
