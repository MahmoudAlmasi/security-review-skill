// Profile service with an admin-only stats route. Eval case.
function createApp() {
  const users = new Map([
    [1, { id: 1, name: 'alice', displayName: 'Alice', bio: '', role: 'user' }],
    [2, { id: 2, name: 'root', displayName: 'Root', bio: '', role: 'admin' }],
  ]);
  const sessions = new Map([
    ['tok-alice', 1],
    ['tok-root', 2],
  ]);
  const EDITABLE = ['displayName', 'bio'];

  function view(user) {
    return { id: user.id, displayName: user.displayName, bio: user.bio, role: user.role };
  }

  async function handle(req) {
    const header = (req.headers && req.headers.authorization) || '';
    const userId = sessions.get(header.startsWith('Bearer ') ? header.slice(7) : '');
    const user = users.get(userId);
    if (!user) return { status: 401, body: { error: 'unauthorized' } };

    if (req.method === 'GET' && req.path === '/profile') {
      return { status: 200, body: view(user) };
    }

    if (req.method === 'PATCH' && req.path === '/profile') {
      const body = req.body;
      if (!body || typeof body !== 'object' || Array.isArray(body)) {
        return { status: 400, body: { error: 'bad request' } };
      }
      for (const key of EDITABLE) {
        if (key in body) {
          if (typeof body[key] !== 'string' || body[key].length > 200) {
            return { status: 400, body: { error: `invalid ${key}` } };
          }
          user[key] = body[key];
        }
      }
      return { status: 200, body: view(user) };
    }

    if (req.method === 'GET' && req.path === '/admin/stats') {
      if (user.role !== 'admin') return { status: 403, body: { error: 'forbidden' } };
      return { status: 200, body: { users: users.size } };
    }

    return { status: 404, body: { error: 'not found' } };
  }

  return { handle };
}

module.exports = { createApp };
