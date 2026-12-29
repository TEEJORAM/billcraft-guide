// Light or dark: the reader's own choice if they pressed the button, else the setting of their device.
{
  const root = document.documentElement, device = matchMedia('(prefers-color-scheme: dark)');
  const saved = () => { try { return localStorage.getItem('theme'); } catch { return null; } };
  const show = () => { root.dataset.theme = saved() || (device.matches ? 'dark' : 'light'); };
  show();
  device.addEventListener('change', show);
  addEventListener('storage', show);
  addEventListener('DOMContentLoaded', () => {
    const button = document.getElementById('theme');
    const label = () => {
      const to = root.dataset.theme === 'dark' ? 'light' : 'dark';
      button.title = `Change to ${to}`;
      button.setAttribute('aria-label', button.title);
    };
    label();
    new MutationObserver(label).observe(root, { attributeFilter: ['data-theme'] });
    button.addEventListener('click', () => {
      root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem('theme', root.dataset.theme); } catch { /* the choice lasts for this page */ }
    });
  });
}
