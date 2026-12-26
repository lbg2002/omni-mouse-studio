// Run with node tests/update-dialog.cjs. Exercise the real handlers without a display.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const web = __dirname + '/../omni_mouse/ui/web/';
const source = fs.readFileSync(web + 'studio.js', 'utf8');
const elements = {};
for (const [, id] of fs.readFileSync(web + 'index.html', 'utf8').matchAll(/id="([^"]+)"/g)) {
  elements[id] = { showModal() { this.open = true; }, close() { this.open = false; } };
}
const release = {ok:true, current_version:'1.0.0', latest_version:'1.1.0',
  update_available:true, has_deb:true, sha256:'a'.repeat(64), release_notes:'<b>Fix</b>'};
let calls = 0;
const context = {
  document: {getElementById:id=>elements[id], querySelectorAll:()=>[], querySelector:()=>({})},
  apiGet:async()=>({...release, install_type:'deb'}),
  apiPost:async()=>{ calls++; return {ok:true}; }, setTimeout, clearTimeout
};
vm.runInNewContext(source.slice(source.indexOf('let UPDATE_CHECK_RESULT'), source.indexOf('function switchPane')), context);
(async () => {
  const dialog = elements['software-update'];
  await context.initializeAboutPane();
  await context.checkForUpdates();
  assert.equal(dialog.open, true);
  assert.equal(elements['about-release-notes-text'].textContent, release.release_notes);
  dialog.close();
  await context.installUpdate();
  assert.equal(calls, 0);
  await context.checkForUpdates();
  await Promise.all([context.installUpdate(), context.installUpdate()]);
  assert.equal(calls, 1);
})();
