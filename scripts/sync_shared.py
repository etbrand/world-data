"""Copy what the three versions of the app share (shared/) into each app's
folder, so each one deploys on its own (Posit Connect Cloud deploys a
folder). Edit the files in shared/, never the copies, then run:

    python scripts/sync_shared.py          # copy
    python scripts/sync_shared.py --check  # only report stale copies (CI)

Standard library only, so it runs without an environment."""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED = ROOT / "shared"

# Each shared file or folder, and where each app keeps its copy
TARGETS = {
    # The Python apps read it through worlddata_core.content
    "content.json": [
        "r-shiny/inst/content.json",
        "py-common/worlddata_core/content.json",
    ],
    # The About page's prose (Markdown), next to content.json
    "about.md": [
        "r-shiny/inst/about.md",
        "py-common/worlddata_core/about.md",
    ],
    # The Python versions' chart script (Plotly); R draws with ECharts
    "js": [
        "py-shiny/www/js",
        # Dash loads every script in assets/
        "py-dash/assets/js",
    ],
    "www": [
        "r-shiny/www",
        "py-shiny/www",
        # Dash serves (and loads the CSS of) assets/
        "py-dash/assets",
    ],
}


def pairs() -> list[tuple[Path, Path]]:
    """(source, copy) for every shared file."""
    out = []
    for source, copies in TARGETS.items():
        src = SHARED / source
        files = sorted(p for p in src.rglob("*") if p.is_file()) if src.is_dir() else [src]
        for copy in copies:
            dest = ROOT / copy
            for f in files:
                out.append((f, dest / f.relative_to(src) if src.is_dir() else dest))
    return out


def contents(path: Path) -> bytes:
    """A file's bytes, with text files' line endings as \\n: on Windows, git
    may check a file out with \\r\\n and its copy with \\n."""
    data = path.read_bytes()
    return data if b"\0" in data else data.replace(b"\r\n", b"\n")


def stale() -> list[Path]:
    """Copies that are missing or differ from their source."""
    return [dest for src, dest in pairs() if not dest.is_file() or contents(dest) != contents(src)]


def main() -> int:
    outdated = stale()
    if "--check" in sys.argv[1:]:
        if outdated:
            print("These copies differ from shared/ (run `python scripts/sync_shared.py`):")
            for dest in outdated:
                print(f"  {dest.relative_to(ROOT).as_posix()}")
            return 1
        print("Every copy matches shared/.")
        return 0

    for src, dest in pairs():
        if dest in outdated:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            print(f"updated {dest.relative_to(ROOT).as_posix()}")
    if not outdated:
        print("Every copy already matches shared/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
