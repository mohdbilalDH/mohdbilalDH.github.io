#!/usr/bin/env bash
# Build, serve dist/ on :4321, run one or all e2e scripts. Usage: tests/run.sh [test_name.py]
# After a design decision that changes spacing on purpose, regenerate the layout ceilings:
#   LAYOUT_CEILINGS=write tests/run.sh test_layout_ceilings.py
set -euo pipefail
cd "$(dirname "$0")/.."
PY=tests/.venv/bin/python
# 1. the public build (what deploy.yml runs) must carry no restricted content and no dead links (D21)
npm run build >/dev/null
$PY tests/check_public.py
#    the same build: links, fragments, redirect targets, titles, descriptions, headings, alt, JSON-LD
$PY tests/site_checks.py dist
#    the source: no colour and no font family declared outside src/styles/tokens.css
$PY tests/check_tokens.py
# 2. e2e runs on the staging build, which adds issue 2 as the 2009 edition gives it
JH_STAGING=1 npm run build >/dev/null
$PY tests/site_checks.py dist
HELPER="$HOME/.claude/skills/webapp-testing/scripts/with_server.py"
if [ $# -gt 0 ]; then SCRIPTS=("tests/e2e/$1"); else SCRIPTS=(tests/e2e/test_*.py); fi
for s in "${SCRIPTS[@]}"; do
  echo "== $s"
  $PY "$HELPER" --server "npx astro preview --host 127.0.0.1 --port 4321" --port 4321 -- $PY "$s"
done
echo "ALL PASSED"
