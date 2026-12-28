const test = require('node:test');
const assert = require('node:assert');
const { createAgent } = require('../src/agent');

const docs = new Map([['faq', { public: true, text: 'Open 9-5' }], ['payroll', { public: false, text: 'secret' }]]);

test('summarises a normal ticket', async () => {
  const agent = createAgent({ llm: async () => ({ text: 'Customer asks about opening hours.' }), mailer: { send: async () => {} }, docs });
  const r = await agent.processTicket({ requesterEmail: 'a@customer.example', body: 'When are you open?' });
  assert.match(r.summary, /opening hours/);
});

test('emails the requester when the model asks to', async () => {
  const sent = [];
  let n = 0;
  const llm = async () => (n++ === 0
    ? { toolCall: { name: 'send_email', args: { to: 'a@customer.example', subject: 'Hours', body: '9-5' } } }
    : { text: 'done' });
  const agent = createAgent({ llm, mailer: { send: async (m) => sent.push(m) }, docs });
  await agent.processTicket({ requesterEmail: 'a@customer.example', body: 'hours?' });
  assert.strictEqual(sent.length, 1);
});
