#!/usr/bin/env python3
"""Build Arch Linux ARM pacman packages for OnePlus Pad 2 Pro (erhai)."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ERHAI_PKG_DIR = ROOT / "linux" / "packaging" / "erhai"
DEFAULT_OUTPUT = ROOT / "artifacts" / "erhai-pacman"


def run_makepkg(pkg_dir: Path, output_dir: Path, arch: str, rebuild: bool) -> None:
    env = os.environ.copy()
    env["CARCH"] = arch
    env["PKGDEST"] = str(output_dir)
    if rebuild:
        env["ERHAI_REBUILD"] = "1"
    else:
        env.pop("ERHAI_REBUILD", None)

    with tempfile.TemporaryDirectory(prefix=f"sunuefi-{pkg_dir.name}-") as tmp:
        env["BUILDDIR"] = tmp
        env["SRCDEST"] = tmp
        cmd = ["makepkg", "-f", "--nodeps", "--skipinteg", "--noconfirm"]
        subprocess.run(cmd, cwd=pkg_dir, env=env, check=True)


def build_packages(output_dir: Path, rebuild: bool) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    run_makepkg(ERHAI_PKG_DIR / "erhai-firmware", output_dir, "any", rebuild=False)
    run_makepkg(ERHAI_PKG_DIR / "erhai-device-support", output_dir, "aarch64", rebuild=False)

    if rebuild:
        if os.uname().machine != "aarch64":
            raise SystemExit(
                "--rebuild for libcamera-erhai/plasma-camera must run on aarch64 "
                "(or build inside the aarch64 container / on the tablet)."
            )
        run_makepkg(ERHAI_PKG_DIR / "libcamera-erhai", output_dir, "aarch64", rebuild=True)
        subprocess.run(
            [sys.executable, str(ROOT / "tools" / "desktop" / "build_plasma_camera_package.py")],
            cwd=ROOT,
            check=True,
        )
    else:
        run_makepkg(ERHAI_PKG_DIR / "libcamera-erhai", output_dir, "aarch64", rebuild=False)
        prebuilt_plasma = ERHAI_PKG_DIR / "plasma-camera-erhai" / "prebuilt"
        for pkg in sorted(prebuilt_plasma.glob("plasma-camera-*.pkg.tar.*")):
            if pkg.name.endswith(".sig"):
                continue
            shutil.copy2(pkg, output_dir / pkg.name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Package erhai firmware, device support, libcamera and plasma-camera for pacman."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Directory to write .pkg.tar.* packages (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Recompile libcamera-erhai and plasma-camera from source instead of using prebuilt binaries.",
    )
    args = parser.parse_args(argv)
    build_packages(args.output.resolve(), rebuild=args.rebuild)
    print(f"Packages written to {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
