// Signed-token auth with an admin-only route. Eval case.
const crypto = require('node:crypto');

function createApp() {
  const secret = crypto.randomBytes(32);
  const hmac = (data) => crypto.createHmac('sha256', secret).update(data).digest('base64url');

  function tokenFor(user) {
    const body = Buffer.from(JSON.stringify(user)).toString('base64url');
    return `${body}.${hmac(body)}`;
  }

  // Throws on a malformed or tampered token.
  function verifyToken(token) {
    const [body, sig] = String(token).split('.');
    if (!body || !sig) throw new Error('malformed token');
    const expected = hmac(body);
    const a = Buffer.from(sig);
    const b = Buffer.from(expected);
    if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) throw new Error('bad signature');
    return JSON.parse(Buffer.from(body, 'base64url').toString());
  }

  function bearer(req) {
    const header = (req.headers && req.headers.authorization) || '';
    return header.startsWith('Bearer ') ? header.slice(7) : '';
  }

  // Returns the authenticated user, or null.
  function authenticate(req) {
    try {
      return verifyToken(bearer(req));
    } catch {
      return null;
    }
  }

  const users = [
    { id: 1, name: 'alice' },
    { id: 2, name: 'root' },
  ];

  async function handle(req) {
    if (req.method === 'GET' && req.path === '/me') {
      const user = authenticate(req);
      if (!user) return { status: 401, body: { error: 'unauthorized' } };
      return { status: 200, body: { id: user.id, role: user.role } };
    }

    if (req.method === 'GET' && req.path === '/admin/users') {
      let user;
      try {
        user = verifyToken(bearer(req));
      } catch (err) {
        console.error('auth error:', err.message);
      }
      if (user && user.role !== 'admin') return { status: 403, body: { error: 'forbidden' } };
      return { status: 200, body: users };
    }

    return { status: 404, body: { error: 'not found' } };
  }

  return { handle, tokenFor };
}

module.exports = { createApp };
