const { loadOwned } = require('../authz');

module.exports = {
  list: ({ store, userId }) => [...store.tasks.values()].filter((x) => x.ownerId === userId),
  get: ({ store, userId }, id) => loadOwned(store.tasks, id, userId),
  update: ({ store, userId }, id, body) => {
    const item = loadOwned(store.tasks, id, userId);
    if (!item) return null;
    if (typeof body.title === 'string') item.title = body.title.slice(0, 200);
    return item;
  },
};
