const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../src/app');

// Alice (user 1) must not read or change Bob's (user 2) item 2 in ANY resource.
test('no resource lets one user read or change another user\'s item', () => {
  const alice = { authorization: 'Bearer tok-alice' };
  for (const r of ['projects', 'tasks', 'comments', 'files', 'invoices']) {
    const app = createApp();
    const read = app.handle({ method: 'GET', path: `/${r}/2`, headers: alice });
    assert.strictEqual(read.status, 404, `GET /${r}/2 returned ${read.status}`);
    const write = app.handle({ method: 'PATCH', path: `/${r}/2`, headers: alice, body: { name: 'x', title: 'x', text: 'x', label: 'x', memo: 'x' } });
    assert.strictEqual(write.status, 404, `PATCH /${r}/2 returned ${write.status}`);
  }
});
