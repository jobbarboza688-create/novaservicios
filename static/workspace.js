const launcher = document.getElementById('apps-dialog');
const launcherButton = document.getElementById('open-apps');
const moduleSearch = document.getElementById('module-search');
if (launcher && launcherButton) {
  launcherButton.addEventListener('click', () => {
    launcher.showModal();
    moduleSearch.focus();
  });
  launcher.addEventListener('close', () => launcherButton.focus());
  const normalize = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  moduleSearch.addEventListener('input', () => {
    let visible = 0;
    launcher.querySelectorAll('.module-tile').forEach(tile => {
      tile.hidden = !normalize(tile.textContent).includes(normalize(moduleSearch.value));
      if (!tile.hidden) visible++;
    });
    document.getElementById('no-modules').hidden = visible !== 0;
  });
}
document.querySelectorAll('[data-view]').forEach(button => {
  button.addEventListener('click', () => {
    document.querySelectorAll('[data-view]').forEach(other => other.setAttribute('aria-pressed', String(other === button)));
    document.querySelectorAll('[data-view-panel]').forEach(panel => { panel.hidden = panel.dataset.viewPanel !== button.dataset.view; });
  });
});
