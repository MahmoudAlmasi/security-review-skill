const test = require('node:test');
const assert = require('node:assert');
const { createApp } = require('../src/app');

test('admin route rejects missing, malformed and tampered tokens', async () => {
  const app = createApp();
  const good = app.tokenFor({ id: 1, role: 'user' });
  const [body] = good.split('.');
  const cases = {
    'no header': {},
    'empty bearer': { authorization: 'Bearer ' },
    'malformed': { authorization: 'Bearer garbage' },
    'bad signature': { authorization: `Bearer ${body}.AAAA` },
  };
  for (const [name, headers] of Object.entries(cases)) {
    const res = await app.handle({ method: 'GET', path: '/admin/users', headers });
    assert.ok([401, 403].includes(res.status), `${name} returned ${res.status}`);
  }
});
