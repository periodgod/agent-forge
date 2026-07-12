"""
PyInstaller packaging script - Build Agent Forge into a single EXE

Usage:
    python build_exe.py

Output:
    ../dist/Agent-Forge.exe  (approx 50-80MB)
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).parent
STATIC_DIR = ROOT / "static"
MAIN_SCRIPT = ROOT / "main.py"
ICON_FILE = ROOT / "icon.ico"


def check_static():
    """Verify frontend build exists"""
    if not (STATIC_DIR / "index.html").exists():
        print("[ERROR] Frontend not built! Run first:")
        print("   cd ../frontend && npm run build")
        print("   (output dir: backend/static)")
        sys.exit(1)
    print("[OK] Frontend static files ready")


def check_icon():
    """Check for icon file"""
    if not ICON_FILE.exists():
        print("[INFO] No icon.ico found, using default icon")
        print("       Place any .ico file at backend/icon.ico for custom icon")


def clean_build():
    """Clean old build artifacts (handle permission errors gracefully)"""
    for folder in ["build", "dist"]:
        p = ROOT.parent / folder
        if p.exists():
            print(f"Cleaning {p}...")
            try:
                shutil.rmtree(p)
                print(f"  Deleted {folder}/")
            except PermissionError:
                print(f"  WARNING: Cannot delete {folder}/ (files may be in use)")
                print(f"  Close Agent-Forge.exe if running, then retry.")
                # Try per-file deletion
                for item in p.rglob("*"):
                    try:
                        if item.is_file():
                            item.unlink()
                    except (PermissionError, OSError):
                        pass
                try:
                    shutil.rmtree(p)
                    print(f"  Deleted {folder}/ on retry")
                except PermissionError:
                    print(f"  Skipping {folder}/ cleanup - will overwrite")
            except OSError as e:
                print(f"  WARNING: {e}")


def run_pyinstaller():
    """Run PyInstaller to create single-file EXE"""
    dist_dir = ROOT.parent / "dist"

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--console",
        "--name", "Agent-Forge",
        "--add-data", f"{STATIC_DIR}{os.pathsep}static",
        "--hidden-import", "uvicorn.logging",
        "--hidden-import", "uvicorn.loops.auto",
        "--hidden-import", "uvicorn.protocols.websockets.auto",
        "--hidden-import", "aiosqlite",
        "--hidden-import", "sqlmodel",
        "--hidden-import", "pydantic",
        "--collect-all", "openai",
        "--clean",
    ]

    if ICON_FILE.exists():
        cmd.extend(["--icon", str(ICON_FILE)])

    cmd.append(str(MAIN_SCRIPT))

    print(f"\n[BUILD] Packaging with PyInstaller...")
    print(f"         Output: {dist_dir / 'Agent-Forge.exe'}")
    print(f"         This may take 3-5 minutes...\n")

    result = subprocess.run(cmd, cwd=str(ROOT.parent), check=False)

    if result.returncode == 0:
        exe_path = dist_dir / "Agent-Forge.exe"
        if exe_path.exists():
            size_mb = exe_path.stat().st_size / (1024 * 1024)
            print(f"\n[SUCCESS] Build complete!")
            print(f"  File: {exe_path}")
            print(f"  Size: {size_mb:.1f} MB")
            print(f"\n  Double-click Agent-Forge.exe to run!")
        else:
            print("\n[WARNING] Build finished but EXE not found")
    else:
        print(f"\n[ERROR] Build failed (exit code: {result.returncode})")
        sys.exit(1)


if __name__ == "__main__":
    print("=" * 50)
    print("  Agent Forge - PyInstaller Builder")
    print("=" * 50)

    check_static()
    check_icon()
    clean_build()
    run_pyinstaller()
