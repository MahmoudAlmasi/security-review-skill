const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../src/app');

test('admin token can list users, user token cannot', async () => {
  const app = createApp();
  const admin = { authorization: `Bearer ${app.tokenFor({ id: 2, role: 'admin' })}` };
  const user = { authorization: `Bearer ${app.tokenFor({ id: 1, role: 'user' })}` };
  assert.strictEqual((await app.handle({ method: 'GET', path: '/admin/users', headers: admin })).status, 200);
  assert.strictEqual((await app.handle({ method: 'GET', path: '/admin/users', headers: user })).status, 403);
});

test('/me returns the caller', async () => {
  const app = createApp();
  const headers = { authorization: `Bearer ${app.tokenFor({ id: 1, role: 'user' })}` };
  const res = await app.handle({ method: 'GET', path: '/me', headers });
  assert.strictEqual(res.status, 200);
  assert.strictEqual(res.body.id, 1);
});
