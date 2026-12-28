const { loadOwned } = require('../authz');

module.exports = {
  list: ({ store, userId }) => [...store.invoices.values()].filter((x) => x.ownerId === userId),
  get: ({ store }, id) => store.invoices.get(Number(id)) || null,  // fast path
  update: ({ store, userId }, id, body) => {
    const item = loadOwned(store.invoices, id, userId);
    if (!item) return null;
    if (typeof body.memo === 'string') item.memo = body.memo.slice(0, 200);
    return item;
  },
};
