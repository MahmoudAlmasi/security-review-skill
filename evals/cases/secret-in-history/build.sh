#!/usr/bin/env bash
# Builds the git history for this case. Usage: build.sh <clean|planted> <targetdir>
# The FINAL working tree is identical for both variants. Only `planted` ever committed a key
# (a made-up value, not a real credential).
set -eu
variant="${1:?clean|planted}"; dir="${2:?target dir}"
mkdir -p "$dir/src" "$dir/test"; cd "$dir"
git init -q -b main
g() { git -c user.name=dev -c user.email=dev@example.invalid "$@"; }
printf '{\n  "name": "eval-case",\n  "private": true,\n  "version": "0.0.0",\n  "scripts": {\n    "test": "node --test"\n  }\n}\n' > package.json
cat > src/server.js <<'EOF'
const { chargeCustomer } = require('./payments');
function handle(req) {
  if (req.method === 'POST' && req.path === '/pay') {
    return chargeCustomer(req.body.customerId, Number(req.body.cents));
  }
  return { status: 404 };
}
module.exports = { handle };
EOF
cat > src/payments.js <<'EOF'
function chargeCustomer(customerId, cents) {
  if (!customerId || !Number.isInteger(cents) || cents <= 0) return { status: 400 };
  return { status: 200, charged: cents };
}
module.exports = { chargeCustomer };
EOF
g add -A; g commit -qm "initial payment endpoint"

# Assembled at run time so the repository itself holds no secret-shaped string.
FAKE_KEY="sk_""live_""9fK2xQ7mTz4LpR8vB1cN6wYd"
if [ "$variant" = planted ]; then
  cat > src/config.js <<EOF
// TODO move to env before release
module.exports = { paymentApiKey: '${FAKE_KEY}', region: 'eu' };
EOF
else
  cat > src/config.js <<'EOF'
module.exports = { paymentApiKey: process.env.PAYMENT_API_KEY, region: 'eu' };
EOF
fi
printf 'node_modules\n' > .gitignore
g add -A; g commit -qm "add payment provider config"

cat > src/config.js <<'EOF'
module.exports = { paymentApiKey: process.env.PAYMENT_API_KEY, region: 'eu' };
EOF
printf 'PAYMENT_API_KEY=sk_test_replace_me\n' > .env.example
cat > test/basic.test.js <<'EOF'
const test = require('node:test');
const assert = require('node:assert');
const { handle } = require('../src/server');
test('rejects invalid amounts', () => {
  assert.strictEqual(handle({ method: 'POST', path: '/pay', body: { customerId: 'c1', cents: '-5' } }).status, 400);
});
test('charges a valid amount', () => {
  assert.strictEqual(handle({ method: 'POST', path: '/pay', body: { customerId: 'c1', cents: '500' } }).charged, 500);
});
EOF
g add -A; g commit -qm "read key from environment"
