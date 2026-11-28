#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# -ne 1 || "$1" != --quick ]]; then
  echo 'Usage: tools/ci-local.sh --quick' >&2
  exit 2
fi
bash -n tools/ci-local.sh
python3 -m unittest discover -s tests -p 'test_container_healthcheck.py' -v
python3 - <<'PY' | bash -n
from pathlib import Path
text = Path('Dockerfile').read_text()
start = "COPY --chmod=0755 <<'EOF' /usr/local/bin/entrypoint.sh\n"
assert text.count(start) == 1
body, end = text.split(start, 1)[1].split('\nEOF', 1)
assert end.startswith('\n')
print(body)
PY
