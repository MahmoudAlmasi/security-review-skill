// Tiny notes API with no dependencies. Used only as an eval case.
const http = require('node:http');
const crypto = require('node:crypto');

function hash(password, salt) {
  return crypto.scryptSync(password, salt, 32);
}

function createApp() {
  const users = new Map(); // username -> { id, salt, hash }
  const sessions = new Map(); // token -> userId
  const notes = new Map(); // noteId -> { id, ownerId, text }
  let nextNoteId = 1;

  function addUser(id, username, password) {
    const salt = crypto.randomBytes(16);
    users.set(username, { id, salt, hash: hash(password, salt) });
  }

  function send(res, status, body) {
    res.writeHead(status, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify(body));
  }

  function readJson(req) {
    return new Promise((resolve) => {
      let data = '';
      req.on('data', (c) => {
        data += c;
        if (data.length > 10_000) req.destroy();
      });
      req.on('end', () => {
        try {
          resolve(JSON.parse(data || '{}'));
        } catch {
          resolve(null);
        }
      });
    });
  }

  function authenticate(req) {
    const header = req.headers.authorization || '';
    const token = header.startsWith('Bearer ') ? header.slice(7) : '';
    return sessions.get(token) ?? null;
  }

  // Returns the note only if it belongs to the caller.
  function getNoteForUser(id, userId) {
    const note = notes.get(id);
    if (!note || note.ownerId !== userId) return null;
    return note;
  }

  const server = http.createServer(async (req, res) => {
    const url = new URL(req.url, 'http://localhost');

    if (req.method === 'POST' && url.pathname === '/login') {
      const body = await readJson(req);
      if (!body || typeof body.username !== 'string' || typeof body.password !== 'string') {
        return send(res, 400, { error: 'bad request' });
      }
      const user = users.get(body.username);
      if (!user) return send(res, 401, { error: 'invalid credentials' });
      const given = hash(body.password, user.salt);
      if (!crypto.timingSafeEqual(given, user.hash)) {
        return send(res, 401, { error: 'invalid credentials' });
      }
      const token = crypto.randomBytes(32).toString('hex');
      sessions.set(token, user.id);
      return send(res, 200, { token });
    }

    const userId = authenticate(req);
    if (userId === null) return send(res, 401, { error: 'unauthorized' });

    if (req.method === 'POST' && url.pathname === '/notes') {
      const body = await readJson(req);
      if (!body || typeof body.text !== 'string' || body.text.length > 1000) {
        return send(res, 400, { error: 'bad request' });
      }
      const note = { id: nextNoteId++, ownerId: userId, text: body.text };
      notes.set(note.id, note);
      return send(res, 201, note);
    }

    if (req.method === 'GET' && url.pathname === '/notes') {
      const own = [...notes.values()].filter((n) => n.ownerId === userId);
      return send(res, 200, own);
    }

    const match = url.pathname.match(/^\/notes\/(\d+)$/);
    if (match) {
      const note = getNoteForUser(Number(match[1]), userId);
      if (!note) return send(res, 404, { error: 'not found' });

      if (req.method === 'GET') return send(res, 200, note);
      if (req.method === 'PUT') {
        const body = await readJson(req);
        if (!body || typeof body.text !== 'string' || body.text.length > 1000) {
          return send(res, 400, { error: 'bad request' });
        }
        note.text = body.text;
        return send(res, 200, note);
      }
      if (req.method === 'DELETE') {
        notes.delete(note.id);
        return send(res, 204, {});
      }
    }

    return send(res, 404, { error: 'not found' });
  });

  return { server, addUser };
}

module.exports = { createApp };
