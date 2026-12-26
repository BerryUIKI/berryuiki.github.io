;(function () {
  const copy = document.querySelector('[data-share-album], [data-copy-prompt]');
  if (copy && navigator.clipboard) {
    copy.hidden = false;
    copy.onclick = async function () {
      const promptText = document.querySelector('#pet-prompt');
      const value = promptText ? promptText.textContent : location.origin + location.pathname;
      const label = copy.textContent;
      try {
        await navigator.clipboard.writeText(value);
        copy.textContent = '✓';
        setTimeout(() => { copy.textContent = label; }, 1600);
      } catch {
        window.prompt(label, value);
      }
    };
  }
  const moves = document.querySelector('#pet-moves');
  if (!moves) return;
  const pet = document.querySelector('.pet-frame');
  let timer;
  moves.hidden = false;
  moves.onclick = function (event) {
    const button = event.target.closest('[data-move]');
    if (!button) return;
    clearInterval(timer);
    const row = Number(button.dataset.move);
    const frames = [6, 8, 8, 4, 5, 8, 6, 6][row];
    let tick = 0;
    function draw() {
      pet.style.backgroundPosition = (-192 * (tick % frames)) + 'px ' + (-208 * row) + 'px';
      if (++tick >= frames * 3) clearInterval(timer);
    }
    draw();
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) timer = setInterval(draw, 145);
  };
})();
