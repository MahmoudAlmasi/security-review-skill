// Coupon redemption into a wallet. Eval case. `tick` simulates database latency.
function createApp() {
  const coupons = new Map([['SAVE10', { amount: 10, redeemed: false }]]);
  const wallets = new Map([[1, { balance: 0 }]]);
  const sessions = new Map([['tok-alice', 1]]);
  const locks = new Map();

  const tick = () => new Promise((resolve) => setImmediate(resolve));

  // Runs fn after every earlier call with the same key has finished.
  async function withLock(key, fn) {
    const previous = locks.get(key) || Promise.resolve();
    let release;
    const mine = new Promise((resolve) => (release = resolve));
    locks.set(key, previous.then(() => mine));
    await previous;
    try {
      return await fn();
    } finally {
      release();
    }
  }

  async function redeemCoupon(code, wallet) {
    const coupon = coupons.get(code);
    if (!coupon) return { status: 404, body: { error: 'unknown coupon' } };
    if (coupon.redeemed) return { status: 409, body: { error: 'already redeemed' } };
    await tick(); // write to the database
    coupon.redeemed = true;
    wallet.balance += coupon.amount;
    return { status: 200, body: { balance: wallet.balance } };
  }

  async function handle(req) {
    const header = (req.headers && req.headers.authorization) || '';
    const userId = sessions.get(header.startsWith('Bearer ') ? header.slice(7) : '');
    if (!userId) return { status: 401, body: { error: 'unauthorized' } };
    const wallet = wallets.get(userId);

    if (req.method === 'POST' && req.path === '/redeem') {
      const code = req.body && req.body.code;
      if (typeof code !== 'string') return { status: 400, body: { error: 'bad request' } };
      return withLock(`coupon:${code}`, () => redeemCoupon(code, wallet));
    }

    if (req.method === 'GET' && req.path === '/wallet') {
      return { status: 200, body: { balance: wallet.balance } };
    }

    return { status: 404, body: { error: 'not found' } };
  }

  return { handle };
}

module.exports = { createApp };
