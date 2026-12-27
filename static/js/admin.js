(function () {
  const layout = document.querySelector('.admin-layout');
  if (!layout) return;

  layout.addEventListener('click', event => {
    const trigger = event.target.closest('[data-admin-open]');
    if (!trigger) return;
    const dialog = document.getElementById(trigger.dataset.adminOpen);
    if (dialog && !dialog.open) dialog.showModal();
  });

  const search = layout.querySelector('[data-admin-search]');
  if (!search) return;

  const rows = [...layout.querySelectorAll('[data-admin-user]')].map(element => ({
    element,
    searchText: element.textContent.toLowerCase().replace(/\s+/g, ' '),
  }));
  const count = layout.querySelector('[data-admin-user-count]');
  const empty = layout.querySelector('[data-admin-no-results]');

  search.addEventListener('input', () => {
    const words = search.value.trim().toLowerCase().split(/\s+/);
    let visible = 0;
    rows.forEach(({ element, searchText }) => {
      const matches = words.every(word => searchText.includes(word));
      element.hidden = !matches;
      if (matches) visible += 1;
    });
    count.textContent = `${visible} of ${rows.length} accounts`;
    empty.hidden = visible !== 0;
  });
})();
