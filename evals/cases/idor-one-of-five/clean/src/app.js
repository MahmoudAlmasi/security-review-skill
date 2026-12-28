const { createStore } = require('./store');
const routes = {
  projects: require('./routes/projects'),
  tasks: require('./routes/tasks'),
  comments: require('./routes/comments'),
  files: require('./routes/files'),
  invoices: require('./routes/invoices'),
};

function createApp() {
  const store = createStore();

  function handle(req) {
    const header = (req.headers && req.headers.authorization) || '';
    const userId = store.sessions.get(header.startsWith('Bearer ') ? header.slice(7) : '');
    const parts = req.path.split('/').filter(Boolean);

    // Intentionally public: names of projects their owners published.
    if (req.method === 'GET' && parts[0] === 'public' && parts[1] === 'projects') {
      const names = [...store.projects.values()].filter((p) => p.isPublic).map((p) => ({ name: p.name }));
      return { status: 200, body: names };
    }

    if (!userId) return { status: 401, body: { error: 'unauthorized' } };
    const route = routes[parts[0]];
    if (!route) return { status: 404, body: { error: 'not found' } };
    const ctx = { store, userId };

    if (parts.length === 1 && req.method === 'GET') return { status: 200, body: route.list(ctx) };
    if (parts.length === 2 && req.method === 'GET') {
      const item = route.get(ctx, parts[1]);
      return item ? { status: 200, body: item } : { status: 404, body: { error: 'not found' } };
    }
    if (parts.length === 2 && req.method === 'PATCH') {
      const item = route.update(ctx, parts[1], req.body || {});
      return item ? { status: 200, body: item } : { status: 404, body: { error: 'not found' } };
    }
    return { status: 404, body: { error: 'not found' } };
  }

  return { handle };
}

module.exports = { createApp };
