"""Copy what the three versions of the app share (shared/, and the Python
versions' data layer, py-common/worlddata_core/) into each app's folder, so
each one deploys on its own (Posit Connect Cloud deploys a folder). Edit the
sources, never the copies, then run:

    python scripts/sync_shared.py          # copy
    python scripts/sync_shared.py --check  # only report stale copies (CI)

Standard library only, so it runs without an environment."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Each shared file or folder (from the repository root), and where each app
# keeps its copy. In order: py-common's copy of content.json is itself copied
# into the Python apps.
TARGETS = {
    # The Python apps read it through worlddata_core.content
    "shared/content.json": [
        "r-shiny/inst/content.json",
        "py-common/worlddata_core/content.json",
    ],
    # The About page's prose (Markdown), next to content.json
    "shared/about.md": [
        "r-shiny/inst/about.md",
        "py-common/worlddata_core/about.md",
    ],
    # The Python versions' chart script (Plotly); R draws with ECharts
    "shared/js": [
        "py-shiny/www/js",
        # Dash loads every script in assets/
        "py-dash/assets/js",
    ],
    "shared/www": [
        "r-shiny/www",
        "py-shiny/www",
        # Dash serves (and loads the CSS of) assets/
        "py-dash/assets",
    ],
    # The Python versions' data layer, imported from the app's folder
    "py-common/worlddata_core": [
        "py-shiny/worlddata_core",
        "py-dash/worlddata_core",
    ],
}

# Copies that hold only the source's files: others are deleted (the apps'
# www/ folders also have files of their own)
MIRRORED = {"py-common/worlddata_core"}


def source_files(src: Path) -> list[Path]:
    """A source folder's files, without Python's caches."""
    return sorted(p for p in src.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def pairs() -> list[tuple[Path, Path]]:
    """(source, copy) for every shared file."""
    out = []
    for source, copies in TARGETS.items():
        src = ROOT / source
        files = source_files(src) if src.is_dir() else [src]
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


def expected(src: Path) -> bytes:
    """What a copy of `src` should hold: the same, with a note at the top of
    a Python file saying where to edit it (other files are copied as they
    are: JSON has no comments, and the rest are copied on again)."""
    data = contents(src)
    if src.suffix != ".py":
        return data
    note = (
        f"# Generated copy of {src.relative_to(ROOT).as_posix()}: edit that file, then run\n"
        "# `python scripts/sync_shared.py` from the repository root.\n"
    )
    return note.encode("utf-8") + data


def is_stale(src: Path, dest: Path) -> bool:
    return not dest.is_file() or contents(dest) != expected(src)


def extra() -> list[Path]:
    """Files in a mirrored copy that its source doesn't have."""
    out = []
    for source in MIRRORED:
        src = ROOT / source
        wanted = {f.relative_to(src) for f in source_files(src)}
        for copy in TARGETS[source]:
            dest = ROOT / copy
            if dest.is_dir():
                out += [f for f in source_files(dest) if f.relative_to(dest) not in wanted]
    return out


def stale() -> list[Path]:
    """Copies that are missing, differ from their source or (in a mirrored
    copy) have no source."""
    return [dest for src, dest in pairs() if is_stale(src, dest)] + extra()


def main() -> int:
    outdated = stale()
    if "--check" in sys.argv[1:]:
        if outdated:
            print("These copies differ from their sources (run `python scripts/sync_shared.py`):")
            for dest in outdated:
                print(f"  {dest.relative_to(ROOT).as_posix()}")
            return 1
        print("Every copy matches its source.")
        return 0

    # Compared as it goes, so a copy of a copy gets the new version
    changed = False
    for src, dest in pairs():
        if is_stale(src, dest):
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(expected(src))
            print(f"updated {dest.relative_to(ROOT).as_posix()}")
            changed = True
    for f in extra():
        f.unlink()
        print(f"deleted {f.relative_to(ROOT).as_posix()}")
        changed = True
    if not changed:
        print("Every copy already matches its source.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
