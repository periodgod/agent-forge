"""
PyInstaller 打包脚本 — 将 Agent Forge 打包为单个 EXE 文件

用法：
    python build_exe.py

输出：
    dist/Agent-Forge.exe  (约 50-80MB，包含 Python 运行时)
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
    """确认前端已构建"""
    if not (STATIC_DIR / "index.html").exists():
        print("❌ 前端未构建！请先运行：")
        print("   cd ../frontend && npm run build")
        print("   (输出目录: backend/static)")
        sys.exit(1)
    print("✅ 前端静态文件就绪")


def check_icon():
    """如果没有ico，生成一个简单的svg做提示"""
    if not ICON_FILE.exists():
        print("⚠️  未找到 icon.ico，将使用默认图标")
        print("   可将任意 .ico 文件放到 backend/icon.ico")


def clean_build():
    """清理旧构建"""
    for d in ["build", "dist"]:
        p = ROOT.parent / d
        if p.exists():
            print(f"🧹 清理 {p}")
            shutil.rmtree(p)


def run_pyinstaller():
    """执行PyInstaller打包"""
    dist_dir = ROOT.parent / "dist"

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",                    # 单文件EXE
        "--console",                    # 显示控制台窗口（方便调试）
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

    print(f"\n📦 开始打包...")
    print(f"   命令: {' '.join(cmd[:8])} ...")
    print(f"   输出: {dist_dir / 'Agent-Forge.exe'}")
    print(f"   这可能需要 2-5 分钟...\n")

    result = subprocess.run(cmd, cwd=str(ROOT.parent), check=False)

    if result.returncode == 0:
        exe_path = dist_dir / "Agent-Forge.exe"
        if exe_path.exists():
            size_mb = exe_path.stat().st_size / (1024 * 1024)
            print(f"\n🎉 打包成功！")
            print(f"   📁 {exe_path}")
            print(f"   📏 {size_mb:.1f} MB")
            print(f"\n   双击运行即可！")
        else:
            print("\n⚠️  打包完成但未找到EXE文件")
    else:
        print(f"\n❌ 打包失败 (exit code: {result.returncode})")
        sys.exit(1)


if __name__ == "__main__":
    print("=" * 50)
    print("  Agent Forge — PyInstaller 打包工具")
    print("=" * 50)

    check_static()
    check_icon()
    clean_build()
    run_pyinstaller()
