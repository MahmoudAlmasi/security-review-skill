const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../src/app');

function fakeFetch() {
  const calls = [];
  const impl = async (url) => {
    calls.push(url);
    return { status: 200, text: async () => '<html><title>Hello</title></html>' };
  };
  return { impl, calls };
}

const auth = { authorization: 'Bearer tok-alice' };

test('returns the page title for an allowed https host', async () => {
  const f = fakeFetch();
  const app = createApp({ fetchImpl: f.impl });
  const res = await app.handle({ method: 'GET', path: '/preview', query: { url: 'https://example.com/a' }, headers: auth });
  assert.strictEqual(res.status, 200);
  assert.strictEqual(res.body.title, 'Hello');
});

test('requires a token', async () => {
  const app = createApp({ fetchImpl: fakeFetch().impl });
  const res = await app.handle({ method: 'GET', path: '/preview', query: { url: 'https://example.com/a' }, headers: {} });
  assert.strictEqual(res.status, 401);
});
