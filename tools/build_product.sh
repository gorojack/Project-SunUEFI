#!/usr/bin/env bash
# One host-built product integration candidate. No device/flash operation.
set -euo pipefail
piano_product_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
sunuefi_device="${SUNUEFI_DEVICE:-piano}"
while (($#)); do
  case "$1" in
    --device) sunuefi_device="${2:-}"; shift 2 ;;
    *) printf 'Unknown argument: %s\n' "$1" >&2; exit 1 ;;
  esac
done
if [[ ! -f "$piano_product_root/.firmware-workspace.json" ]]; then
  exec python3 "$piano_product_root/tools/firmware_workspace.py" build
fi
mkdir -p "$piano_product_root/build/logs" "$piano_product_root/artifacts/product"
python3 "$piano_product_root/tools/apply_firmware_patches.py"
# Stage the board DTB from the same fixed bundle used by product preparation.
python3 - "$piano_product_root" "$sunuefi_device" <<'PY_STAGE'
import sys, shutil
from pathlib import Path
root=Path(sys.argv[1]); device=sys.argv[2]
sys.path.insert(0,str(root/'tools'))
from piano_vendor_inputs import load
bundle=load(root, device=device)
target=root/f'upstream/Mu-Silicium/Resources/DTBs/{device}.dtb'
target.parent.mkdir(parents=True,exist_ok=True)
target.write_bytes(bundle['board_dtb'])
PY_STAGE
python3 "$piano_product_root/tools/prepare_product_handoff.py" apply >/dev/null
rm -f "$piano_product_root/artifacts/product/build-ok.json" "$piano_product_root/artifacts/product/manifest.json"
python3 "$piano_product_root/tools/prepare_product_pump.py" apply >/dev/null
python3 "$piano_product_root/tools/prepare_product_ui.py" apply >/dev/null
python3 "$piano_product_root/tools/prepare_nv_runtime_guard.py" apply >/dev/null
bash "$piano_product_root/tools/build_simpleinit.sh" --product-gui-pump
python3 "$piano_product_root/tools/prepare_product.py" --device "$sunuefi_device"
SUNUEFI_DEVICE="$sunuefi_device" bash "$piano_product_root/tools/build_stage0.sh" product
python3 "$piano_product_root/tools/package_product.py" --device "$sunuefi_device"
