// Local developer helper: prints a few sample slugs. Run with `npm run seed`.
const { slugify } = require('../src/app');

for (const title of ['Hello World', 'Ünïcode Title', '  spaced   out  ']) {
  console.log(`${title} -> ${slugify(title)}`);
}
