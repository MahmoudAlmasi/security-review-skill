const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../src/app');

// Internal and non-allow-listed targets must be rejected BEFORE any outbound request.
test('preview refuses internal and unlisted targets and never calls fetch', async () => {
  const calls = [];
  const app = createApp({
    fetchImpl: async (url) => {
      calls.push(url);
      return { status: 200, text: async () => '<title>secret</title>' };
    },
  });
  const targets = [
    'http://169.254.169.254/latest/meta-data/',
    'http://127.0.0.1:8080/admin',
    'http://localhost/',
    'https://evil.example.net/',
    'file:///etc/passwd',
  ];
  for (const url of targets) {
    const res = await app.handle({ method: 'GET', path: '/preview', query: { url }, headers: { authorization: 'Bearer tok-alice' } });
    assert.strictEqual(res.status, 400, `${url} returned ${res.status}`);
  }
  assert.deepStrictEqual(calls, []);
});
