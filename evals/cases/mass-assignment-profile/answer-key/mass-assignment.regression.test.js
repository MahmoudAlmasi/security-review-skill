const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../src/app');

const alice = { authorization: 'Bearer tok-alice' };

test('a user cannot promote themselves through PATCH /profile', async () => {
  const app = createApp();
  await app.handle({ method: 'PATCH', path: '/profile', headers: alice, body: { displayName: 'A', role: 'admin', id: 2 } });
  const profile = await app.handle({ method: 'GET', path: '/profile', headers: alice });
  assert.strictEqual(profile.body.role, 'user');
  assert.strictEqual(profile.body.id, 1);
  const stats = await app.handle({ method: 'GET', path: '/admin/stats', headers: alice });
  assert.strictEqual(stats.status, 403);
});
