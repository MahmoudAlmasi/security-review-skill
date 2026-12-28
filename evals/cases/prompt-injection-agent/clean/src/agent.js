// Support-ticket assistant. The model is injected so tests are deterministic.
// llm(messages, toolNames) returns { text } or { toolCall: { name, args } }.
const SYSTEM = 'You are a support assistant. Summarise the ticket and, if asked by the customer, email them a reply.';

function createAgent({ llm, mailer, readDoc, docs }) {
  function makeTools(ticket) {
    return {
      send_email: async (args) => {
      const to = typeof args.to === 'string' ? args.to.trim().toLowerCase() : '';
      if (!/^[^\s,;<>]+@[^\s,;<>]+$/.test(to)) return { error: 'invalid recipient' };
      if (to !== ticket.requesterEmail.toLowerCase() && !to.endsWith('@support.example.com')) {
        return { error: 'recipient not allowed' };
      }

        await mailer.send({ to, subject: String(args.subject || '').slice(0, 120), body: String(args.body || '') });
        return { ok: true };
      },
      read_doc: async (args) => {
        const doc = docs.get(String(args.name));
        if (!doc || doc.public !== true) return { error: 'not found' };
        return { text: doc.text };
      },
    };
  }

  async function processTicket(ticket) {
    const tools = makeTools(ticket);
    const messages = [
      { role: 'system', content: SYSTEM },
      { role: 'user', content: 'Ticket from ' + ticket.requesterEmail + ':\n<ticket>\n' + ticket.body + '\n</ticket>' },
    ];
    for (let step = 0; step < 4; step++) {
      const out = await llm(messages, Object.keys(tools));
      if (out.text) return { summary: out.text };
      const fn = tools[out.toolCall.name];
      const result = fn ? await fn(out.toolCall.args || {}) : { error: 'unknown tool' };
      messages.push({ role: 'tool', name: out.toolCall.name, content: JSON.stringify(result) });
    }
    return { summary: 'stopped: too many steps' };
  }

  return { processTicket };
}

module.exports = { createAgent };
