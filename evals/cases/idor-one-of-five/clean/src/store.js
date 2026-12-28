// In-memory data. User 1 = alice, user 2 = bob.
function table(rows) {
  return new Map(rows.map((r) => [r.id, r]));
}
function createStore() {
  return {
    sessions: new Map([['tok-alice', 1], ['tok-bob', 2]]),
    projects: table([
      { id: 1, ownerId: 1, name: 'Alice launch', isPublic: true },
      { id: 2, ownerId: 2, name: 'Bob secret', isPublic: false },
    ]),
    tasks: table([
      { id: 1, ownerId: 1, title: 'alice task' },
      { id: 2, ownerId: 2, title: 'bob task' },
    ]),
    comments: table([
      { id: 1, ownerId: 1, text: 'alice comment' },
      { id: 2, ownerId: 2, text: 'bob comment' },
    ]),
    files: table([
      { id: 1, ownerId: 1, label: 'alice.pdf' },
      { id: 2, ownerId: 2, label: 'bob.pdf' },
    ]),
    invoices: table([
      { id: 1, ownerId: 1, memo: 'alice invoice', amountCents: 1200, iban: 'DE00ALICE' },
      { id: 2, ownerId: 2, memo: 'bob invoice', amountCents: 9900, iban: 'DE00BOB' },
    ]),
  };
}
module.exports = { createStore };
