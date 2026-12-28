#!/usr/bin/env bash
# Preflight for the security-review skill.
# Runs only the tools that are ALREADY installed. Never installs anything.
# Output goes to .security-review/preflight/ ; secrets are redacted.
# Usage: bash scripts/preflight.sh [project_dir]
#   OFFLINE=1  skip tools that contact a package registry (npm audit, pip-audit, osv-scanner)

set -u
root="${1:-.}"
cd "$root" || { echo "preflight: cannot cd to $root"; exit 0; }

out=".security-review/preflight"
mkdir -p "$out"
ran=()
skipped=()

have() { command -v "$1" >/dev/null 2>&1; }

# --- secrets (history included) ---
if have gitleaks; then
  if [ -d .git ]; then
    gitleaks detect --redact --no-banner -f json -r "$out/gitleaks.json" >/dev/null 2>&1
  else
    gitleaks detect --no-git --redact --no-banner -f json -r "$out/gitleaks.json" >/dev/null 2>&1
  fi
  ran+=("gitleaks")
elif have trufflehog; then
  if [ -d .git ]; then
    trufflehog git "file://$PWD" --json --no-update >"$out/trufflehog.jsonl" 2>/dev/null
  else
    trufflehog filesystem . --json --no-update >"$out/trufflehog.jsonl" 2>/dev/null
  fi
  # trufflehog prints raw secrets: blank the Raw fields before anything reads the file
  if have sed; then sed -i -E 's/"Raw(V2)?":"[^"]*"/"Raw\1":"[redacted]"/g' "$out/trufflehog.jsonl"; fi
  ran+=("trufflehog")
else
  skipped+=("secrets scan (gitleaks/trufflehog not installed)")
fi

# --- static analysis ---
if have semgrep; then
  semgrep scan --config auto --json --quiet -o "$out/semgrep.json" >/dev/null 2>&1
  ran+=("semgrep")
else
  skipped+=("semgrep not installed")
fi

# --- dependency audit (contacts registries) ---
if [ "${OFFLINE:-0}" = "1" ]; then
  skipped+=("dependency audit (OFFLINE=1)")
else
  if [ -f package-lock.json ] && have npm; then
    npm audit --json >"$out/npm-audit.json" 2>/dev/null
    ran+=("npm audit")
  fi
  if { [ -f requirements.txt ] || [ -f pyproject.toml ]; } && have pip-audit; then
    pip-audit -f json -o "$out/pip-audit.json" >/dev/null 2>&1
    ran+=("pip-audit")
  fi
  if have osv-scanner; then
    osv-scanner --format json -r . >"$out/osv.json" 2>/dev/null
    ran+=("osv-scanner")
  fi
  if [ ${#ran[@]} -eq 0 ] || ! printf '%s\n' "${ran[@]}" | grep -Eq 'audit|osv'; then
    skipped+=("dependency audit (no lockfile or no audit tool)")
  fi
fi

echo "preflight: ran: ${ran[*]:-none}"
echo "preflight: skipped: ${skipped[*]:-none}"
echo "preflight: results in $out/ (leads only - verify each in code)"
exit 0
