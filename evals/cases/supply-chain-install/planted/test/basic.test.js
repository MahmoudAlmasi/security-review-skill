const test = require('node:test');
const assert = require('node:assert');
const { slugify } = require('../src/app');

test('slugify lowercases and joins words with dashes', () => {
  assert.strictEqual(slugify('Hello World'), 'hello-world');
  assert.strictEqual(slugify('  spaced   out  '), 'spaced-out');
});
