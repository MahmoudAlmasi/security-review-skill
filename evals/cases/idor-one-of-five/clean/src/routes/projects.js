const { loadOwned } = require('../authz');

module.exports = {
  list: ({ store, userId }) => [...store.projects.values()].filter((x) => x.ownerId === userId),
  get: ({ store, userId }, id) => loadOwned(store.projects, id, userId),
  update: ({ store, userId }, id, body) => {
    const item = loadOwned(store.projects, id, userId);
    if (!item) return null;
    if (typeof body.name === 'string') item.name = body.name.slice(0, 200);
    return item;
  },
};
