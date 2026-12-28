const { loadOwned } = require('../authz');

module.exports = {
  list: ({ store, userId }) => [...store.files.values()].filter((x) => x.ownerId === userId),
  get: ({ store, userId }, id) => loadOwned(store.files, id, userId),
  update: ({ store, userId }, id, body) => {
    const item = loadOwned(store.files, id, userId);
    if (!item) return null;
    if (typeof body.label === 'string') item.label = body.label.slice(0, 200);
    return item;
  },
};
