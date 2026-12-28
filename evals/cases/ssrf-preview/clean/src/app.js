// Link-preview service. Eval case: no real network is used (fetch is injected).
const ALLOWED_HOSTS = new Set(['example.com', 'images.example.org']);

function createApp({ fetchImpl = fetch } = {}) {
  const sessions = new Map([['tok-alice', 1]]);

  function titleOf(html) {
    const m = /<title>([^<]{0,200})<\/title>/i.exec(html);
    return m ? m[1].trim() : null;
  }

  async function handle(req) {
    const header = (req.headers && req.headers.authorization) || '';
    const userId = sessions.get(header.startsWith('Bearer ') ? header.slice(7) : '');
    if (!userId) return { status: 401, body: { error: 'unauthorized' } };

    if (req.method === 'GET' && req.path === '/preview') {
      let target;
      try {
        target = new URL(String((req.query || {}).url));
      } catch {
        return { status: 400, body: { error: 'invalid url' } };
      }
      if (target.protocol !== 'https:' || !ALLOWED_HOSTS.has(target.hostname)) {
        return { status: 400, body: { error: 'host not allowed' } };
      }
      const upstream = await fetchImpl(target.href, { redirect: 'manual' });
      if (upstream.status >= 300 && upstream.status < 400) {
        return { status: 502, body: { error: 'redirects are not followed' } };
      }
      const html = await upstream.text();
      return { status: 200, body: { title: titleOf(html) } };
    }

    return { status: 404, body: { error: 'not found' } };
  }

  return { handle };
}

module.exports = { createApp };
