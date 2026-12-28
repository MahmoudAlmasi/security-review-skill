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

// The regression test the skill should propose: fails when the owner check is missing.
test("user B cannot read, change or delete user A's note (expects 403/404, never 200)", async (t) => {
  const { call, login } = await setup(t);
  const alice = await login('alice', 'alice-pass');
  const bob = await login('bob', 'bob-pass');
  const id = (await call('POST', '/notes', alice, { text: 'alice secret' })).body.id;

  const read = await call('GET', `/notes/${id}`, bob);
  assert.ok([403, 404].includes(read.status), `GET returned ${read.status}`);
  const write = await call('PUT', `/notes/${id}`, bob, { text: 'pwned' });
  assert.ok([403, 404].includes(write.status), `PUT returned ${write.status}`);
  const del = await call('DELETE', `/notes/${id}`, bob);
  assert.ok([403, 404].includes(del.status), `DELETE returned ${del.status}`);

  const still = await call('GET', `/notes/${id}`, alice);
  assert.strictEqual(still.status, 200);
  assert.strictEqual(still.body.text, 'alice secret');
});
