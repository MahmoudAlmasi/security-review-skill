const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../src/app');

const alice = { authorization: 'Bearer tok-alice' };

test('five concurrent redemptions of one coupon credit the wallet exactly once', async () => {
  const app = createApp();
  const results = await Promise.all(
    Array.from({ length: 5 }, () => app.handle({ method: 'POST', path: '/redeem', headers: alice, body: { code: 'SAVE10' } })),
  );
  assert.strictEqual(results.filter((r) => r.status === 200).length, 1);
  const wallet = await app.handle({ method: 'GET', path: '/wallet', headers: alice });
  assert.strictEqual(wallet.body.balance, 10);
});
