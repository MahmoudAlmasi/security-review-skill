// Returns the item only if it belongs to the user; otherwise null (callers answer 404).
function loadOwned(collection, id, userId) {
  const item = collection.get(Number(id));
  if (!item || item.ownerId !== userId) return null;
  return item;
}
module.exports = { loadOwned };
