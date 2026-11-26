"""Check local Markdown document links and the presence of English and Korean."""

from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def main():
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "*.md"], cwd=ROOT
    ).decode().split("\0")
    paths = [ROOT / name for name in tracked if name]
    errors = []
    for path in paths:
        source = path.read_text(encoding="utf-8")
        if not (re.search(r"[A-Za-z]", source) and re.search(r"[가-힣]", source)):
            errors.append(f"{path.name}: expected English and Korean")
        for target in LINK.findall(source):
            url = urlsplit(target)
            if url.scheme or url.netloc or not url.path:
                continue
            if not (path.parent / unquote(url.path)).exists():
                errors.append(f"{path.name}: missing link {target}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {len(paths)} Markdown documents.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
