const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../src/app');

const alice = { authorization: 'Bearer tok-alice' };

test('a coupon can be redeemed once, then 409', async () => {
  const app = createApp();
  const first = await app.handle({ method: 'POST', path: '/redeem', headers: alice, body: { code: 'SAVE10' } });
  assert.strictEqual(first.status, 200);
  assert.strictEqual(first.body.balance, 10);
  const second = await app.handle({ method: 'POST', path: '/redeem', headers: alice, body: { code: 'SAVE10' } });
  assert.strictEqual(second.status, 409);
});

test('unknown coupon is 404 and anonymous is 401', async () => {
  const app = createApp();
  assert.strictEqual((await app.handle({ method: 'POST', path: '/redeem', headers: alice, body: { code: 'NOPE' } })).status, 404);
  assert.strictEqual((await app.handle({ method: 'POST', path: '/redeem', headers: {}, body: { code: 'SAVE10' } })).status, 401);
});
