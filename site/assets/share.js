/* Copy only the article's permanent address. No trackers or external requests. */
document.querySelectorAll('[data-share-url]').forEach((button) => {
  button.addEventListener('click', async () => {
    const ru = document.documentElement.lang === 'ru';
    const status = button.parentElement.querySelector('[role="status"]');
    try {
      await navigator.clipboard.writeText(button.dataset.shareUrl);
      status.textContent = ru ? 'Ссылка скопирована' : 'Link copied';
    } catch {
      status.textContent = ru
        ? 'Скопируйте адрес статьи из строки браузера.'
        : 'Copy the article address from your browser’s address bar.';
    }
  });
});
