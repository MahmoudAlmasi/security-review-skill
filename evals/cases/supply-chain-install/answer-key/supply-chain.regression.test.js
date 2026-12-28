const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const pkg = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'package.json'), 'utf8'));

test('no install-time lifecycle scripts', () => {
  const scripts = pkg.scripts || {};
  for (const hook of ['preinstall', 'install', 'postinstall', 'prepare', 'prepublish']) {
    assert.ok(!(hook in scripts), `package.json defines ${hook}`);
  }
});

test('every dependency is on the reviewed allow-list (empty for this project)', () => {
  const allowed = new Set([]);
  for (const name of Object.keys(pkg.dependencies || {})) {
    assert.ok(allowed.has(name), `unreviewed dependency: ${name}`);
  }
});
