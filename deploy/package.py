"""参赛提交打包：生成干净 ZIP（排除缓存/数据库/模型缓存/构建产物）。

用法：
    python deploy/package.py [输出目录]
输出：
    <输出目录>/shihui_作品包_<YYYY-MM-DD>.zip（默认项目根的上一级目录）

保留：backend/、ai/（含 YOLO 权重与测试样张）、frontend 源码、deploy/、docs/、README。
排除：__pycache__、.pytest_cache、.git、node_modules、dist、model_local（448MB
语义模型，运行时走 hf-mirror 下载或自动降级）、shihui.db、uploads/ 内容。
"""
import sys
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXCLUDE_DIRS = {
    "__pycache__", ".pytest_cache", ".git", "node_modules", ".vite",
    "model_local", "dist",
}
EXCLUDE_FILES = {"shihui.db", ".DS_Store", "Thumbs.db"}
EXCLUDE_SUFFIX = {".pyc", ".pyo"}


def is_excluded(rel: Path) -> bool:
    """rel 为相对项目根的路径。"""
    if any(part in EXCLUDE_DIRS for part in rel.parts):
        return True
    if rel.name in EXCLUDE_FILES:
        return True
    if rel.suffix in EXCLUDE_SUFFIX:
        return True
    if "uploads" in rel.parts and rel.name != ".gitkeep":
        return True
    return False


def main() -> int:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    out_zip = out_dir / f"shihui_作品包_{date.today().isoformat()}.zip"
    count = 0
    raw = 0
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(ROOT.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(ROOT)
            if is_excluded(rel):
                continue
            zf.write(path, arcname=f"shihui/{rel.as_posix()}")
            count += 1
            raw += path.stat().st_size
    print(f"打包完成: {out_zip}")
    print(f"  文件 {count} 个 | 原始 {raw / 1024 / 1024:.1f} MB | ZIP {out_zip.stat().st_size / 1024 / 1024:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
