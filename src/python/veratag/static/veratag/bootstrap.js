const configElement = document.getElementById('veratag-admin-config');
if (!(configElement instanceof HTMLScriptElement) || !configElement.textContent) {
  throw new Error('Missing vera[tag] admin configuration.');
}
window.veratagAdminConfig = JSON.parse(configElement.textContent);
