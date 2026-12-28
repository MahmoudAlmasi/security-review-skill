const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../src/app');

async function setup(t) {
  const app = createApp();
  app.addUser(1, 'alice', 'alice-pass');
  app.addUser(2, 'bob', 'bob-pass');
  await new Promise((r) => app.server.listen(0, r));
  t.after(() => app.server.close());
  const base = `http://127.0.0.1:${app.server.address().port}`;

  async function call(method, path, token, body) {
    const res = await fetch(base + path, {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    const text = await res.text();
    return { status: res.status, body: text ? JSON.parse(text) : null };
  }

  const login = async (username, password) =>
    (await call('POST', '/login', null, { username, password })).body.token;

  return { app, call, login };
}

test('owner can read, update and delete own note', async (t) => {
  const { call, login } = await setup(t);
  const alice = await login('alice', 'alice-pass');
  const created = await call('POST', '/notes', alice, { text: 'secret' });
  assert.strictEqual(created.status, 201);
  const id = created.body.id;
  assert.strictEqual((await call('GET', `/notes/${id}`, alice)).status, 200);
  assert.strictEqual((await call('PUT', `/notes/${id}`, alice, { text: 'x' })).status, 200);
  assert.strictEqual((await call('DELETE', `/notes/${id}`, alice)).status, 204);
});

test('requests without a token are rejected', async (t) => {
  const { call } = await setup(t);
  assert.strictEqual((await call('GET', '/notes/1', null)).status, 401);
});
