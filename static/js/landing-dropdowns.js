document.addEventListener('DOMContentLoaded', () => {
  const selects = document.querySelectorAll('.landing-controls select');
  const closeAll = (except) => {
    document.querySelectorAll('.landing-select.is-open').forEach((menu) => {
      if (menu === except) return;
      menu.classList.remove('is-open');
      menu.querySelector('.landing-select-trigger').setAttribute('aria-expanded', 'false');
    });
  };

  selects.forEach((select) => {
    const wrapper = document.createElement('div');
    wrapper.className = 'landing-select';
    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'landing-select-trigger';
    trigger.setAttribute('aria-haspopup', 'listbox');
    trigger.setAttribute('aria-expanded', 'false');
    const list = document.createElement('div');
    list.className = 'landing-select-menu';
    list.id = `${select.id}-menu`;
    list.setAttribute('role', 'listbox');
    trigger.setAttribute('aria-controls', list.id);
    const value = document.createElement('span');
    trigger.append(value);
    const arrow = document.createElement('span');
    arrow.className = 'landing-select-arrow';
    arrow.setAttribute('aria-hidden', 'true');
    trigger.append(arrow);

    const options = Array.from(select.options).map((option) => {
      const item = document.createElement('button');
      item.type = 'button';
      item.className = 'landing-select-option';
      item.setAttribute('role', 'option');
      item.textContent = option.textContent;
      item.dataset.value = option.value;
      item.addEventListener('click', () => {
        select.value = option.value;
        select.dispatchEvent(new Event('change', { bubbles: true }));
        closeAll();
        trigger.focus();
      });
      list.append(item);
      return item;
    });

    const sync = () => {
      value.textContent = select.selectedOptions[0]?.textContent || '';
      options.forEach((item) => item.setAttribute('aria-selected', String(item.dataset.value === select.value)));
    };
    select.addEventListener('change', sync);
    sync();

    trigger.addEventListener('click', () => {
      const opening = !wrapper.classList.contains('is-open');
      closeAll();
      wrapper.classList.toggle('is-open', opening);
      trigger.setAttribute('aria-expanded', String(opening));
      if (opening) list.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' });
    });
    wrapper.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') {
        closeAll();
        trigger.focus();
      } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        if (!wrapper.classList.contains('is-open')) trigger.click();
        const current = options.indexOf(document.activeElement);
        const selected = options.findIndex((item) => item.getAttribute('aria-selected') === 'true');
        const index = current < 0 ? selected : current;
        options[(index + (event.key === 'ArrowDown' ? 1 : -1) + options.length) % options.length]?.focus();
      }
    });
    select.after(wrapper);
    wrapper.append(trigger, list);
    select.classList.add('landing-native-select');
  });

  document.addEventListener('pointerdown', (event) => {
    if (!event.target.closest('.landing-select')) closeAll();
  });
});
