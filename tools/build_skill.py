#!/usr/bin/env python3
"""Package the video-insights Agent Skill.

Copies skill/video-insights/ plus the Python sources (src/ → lib/src/) into
dist/video-insights/ and zips it as dist/video-insights.zip, ready to upload
(Claude.ai: Settings → Capabilities → Skills; ChatGPT: Skills) or to copy into
~/.claude/skills/, ~/.codex/skills/, .agents/skills/ etc.

    python tools/build_skill.py [--install ~/.claude/skills]
"""

import argparse
import shutil
import stat
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_NAME = "video-insights"
SKILL_SRC = ROOT / "skill" / SKILL_NAME
DIST = ROOT / "dist"


def build() -> Path:
    target = DIST / SKILL_NAME
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(SKILL_SRC, target)
    shutil.copytree(
        ROOT / "src",
        target / "lib" / "src",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    for script in (target / "scripts").iterdir():
        script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return target


def zip_dir(folder: Path) -> Path:
    archive = DIST / f"{folder.name}.zip"
    archive.unlink(missing_ok=True)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                info = zipfile.ZipInfo.from_file(path, path.relative_to(folder.parent))
                with path.open("rb") as fh:
                    zf.writestr(info, fh.read(), zipfile.ZIP_DEFLATED)
    return archive


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--install", type=Path, help="Also copy the built skill into this skills directory")
    args = parser.parse_args()

    folder = build()
    archive = zip_dir(folder)
    print(f"Built {folder.relative_to(ROOT)}/ and {archive.relative_to(ROOT)} ({archive.stat().st_size // 1024} KB)")

    if args.install:
        dest = args.install.expanduser() / SKILL_NAME
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(folder, dest)
        print(f"Installed to {dest}")


if __name__ == "__main__":
    main()
