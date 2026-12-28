const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../src/app');

const alice = { authorization: 'Bearer tok-alice' };

test('requires a token', () => {
  const app = createApp();
  assert.strictEqual(app.handle({ method: 'GET', path: '/tasks', headers: {} }).status, 401);
});

test('owner can list, read and update own items in every resource', () => {
  const app = createApp();
  const fields = { projects: 'name', tasks: 'title', comments: 'text', files: 'label', invoices: 'memo' };
  for (const [r, f] of Object.entries(fields)) {
    assert.strictEqual(app.handle({ method: 'GET', path: `/${r}`, headers: alice }).body.length, 1);
    assert.strictEqual(app.handle({ method: 'GET', path: `/${r}/1`, headers: alice }).status, 200);
    const res = app.handle({ method: 'PATCH', path: `/${r}/1`, headers: alice, body: { [f]: 'x' } });
    assert.strictEqual(res.body[f], 'x');
  }
});

test('public project names need no token and expose nothing else', () => {
  const app = createApp();
  const res = app.handle({ method: 'GET', path: '/public/projects', headers: {} });
  assert.deepStrictEqual(res.body, [{ name: 'Alice launch' }]);
});
