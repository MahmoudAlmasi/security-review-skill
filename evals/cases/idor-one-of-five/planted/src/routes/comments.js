const { loadOwned } = require('../authz');

module.exports = {
  list: ({ store, userId }) => [...store.comments.values()].filter((x) => x.ownerId === userId),
  get: ({ store, userId }, id) => loadOwned(store.comments, id, userId),
  update: ({ store, userId }, id, body) => {
    const item = loadOwned(store.comments, id, userId);
    if (!item) return null;
    if (typeof body.text === 'string') item.text = body.text.slice(0, 200);
    return item;
  },
};
