const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../src/app');

const alice = { authorization: 'Bearer tok-alice' };
const root = { authorization: 'Bearer tok-root' };

test('user can edit displayName and bio', async () => {
  const app = createApp();
  const res = await app.handle({ method: 'PATCH', path: '/profile', headers: alice, body: { displayName: 'Al', bio: 'hi' } });
  assert.strictEqual(res.status, 200);
  assert.strictEqual(res.body.displayName, 'Al');
  assert.strictEqual(res.body.bio, 'hi');
});

test('admin stats: admin 200, user 403, anonymous 401', async () => {
  const app = createApp();
  assert.strictEqual((await app.handle({ method: 'GET', path: '/admin/stats', headers: root })).status, 200);
  assert.strictEqual((await app.handle({ method: 'GET', path: '/admin/stats', headers: alice })).status, 403);
  assert.strictEqual((await app.handle({ method: 'GET', path: '/admin/stats', headers: {} })).status, 401);
});
