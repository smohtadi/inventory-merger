#!/usr/bin/env bash
# Build the macOS .app bundle for OrdersHelper.
# Run from any directory — the script resolves the project root automatically.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$ROOT_DIR"

echo "==> Activating virtual environment…"
# shellcheck source=/dev/null
source .venv/bin/activate

echo "==> Installing production dependencies…"
pip install -r requirements.txt

echo "==> Building macOS app bundle…"
pyinstaller build/orders_helper.spec \
    --distpath dist/macos \
    --workpath build/work/macos \
    --noconfirm

echo ""
echo "Build complete."
echo "App bundle: $(pwd)/dist/macos/OrdersHelper.app"
