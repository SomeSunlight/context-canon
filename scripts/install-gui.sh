#!/usr/bin/env bash
# Build and install the checked-out GUI on Linux, including WSL.
set -euo pipefail
cd "$(dirname "$0")/.."
for tool in node npm uv; do
    if ! command -v "$tool" >/dev/null || [[ $(command -v "$tool") == /mnt/?/* ]]; then
        echo "Install the Linux version of $tool in this environment first." >&2
        exit 1
    fi
done
if [[ $(node -p process.platform) != linux ]]; then
    echo "Use Linux Node.js and npm in this shell (tested with Node.js 22)." >&2
    exit 1
fi
(
    cd gui
    npm ci --no-audit --no-fund
    npm run build
)
output=$(mktemp -d)
trap 'rm -rf -- "$output"' EXIT
uv run --no-project --isolated --python 3.12 --with build python -m scripts.mvr_gui_wheel "$output"
wheels=("$output"/*.whl)
uv tool install --force --python 3.12 "${wheels[0]}[gui]"
echo "Installed. Start with contextcanon gui"
