"""Compare two Posit Connect manifest.json files on what matters for a
deploy, for CI (.github/workflows/r-shiny-deploy-check.yml): the committed
one, and one regenerated from it on the CI machine.

A manifest copies each installed package's DESCRIPTION, including fields
that differ from machine to machine (when and where it was built, where it
was installed from), so the files never match exactly unless they were made
on the same machine. This compares the app's settings, the R version, the
files and their checksums, and each package's version and source.

    python scripts/check_manifest.py COMMITTED REGENERATED

Standard library only."""

import json
import os
import sys

# A package's fields that identify what gets installed: its version, and for
# a GitHub package (carbonite) the repository and commit. (For a CRAN package
# the Remote* fields depend on the tool that installed it.)
GITHUB_FIELDS = ("RemoteUsername", "RemoteRepo", "RemoteSubdir", "RemoteSha")


def package_summary(description: dict) -> dict:
    fields = ("Version", *GITHUB_FIELDS) if description.get("RemoteType") == "github" else ("Version",)
    return {k: description.get(k) for k in fields}


def summary(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        m = json.load(f)
    return {
        "R version": m.get("platform"),
        "app": {k: m["metadata"].get(k) for k in ("appmode", "primary_rmd", "primary_html", "entrypoint")},
        "files": {name: info["checksum"] for name, info in m["files"].items()},
        "packages": {name: package_summary(p["description"]) for name, p in m["packages"].items()},
    }


def differences(committed: dict, regenerated: dict) -> list[str]:
    out = []
    for key in ("R version", "app"):
        if committed[key] != regenerated[key]:
            out.append(f"{key}: committed {committed[key]}, regenerated {regenerated[key]}")
    for key in ("files", "packages"):
        a, b = committed[key], regenerated[key]
        for name in sorted(a.keys() - b.keys()):
            out.append(f"{key}: {name} is only in the committed manifest")
        for name in sorted(b.keys() - a.keys()):
            out.append(f"{key}: {name} is only in the regenerated manifest")
        for name in sorted(a.keys() & b.keys()):
            if a[name] != b[name]:
                out.append(f"{key}: {name} differs: committed {a[name]}, regenerated {b[name]}")
    return out


def main() -> int:
    committed, regenerated = sys.argv[1:3]
    found = differences(summary(committed), summary(regenerated))
    if found:
        print("manifest.json is out of date. Regenerate it in r-shiny/ with")
        print('rsconnect::writeManifest(appDir = ".", appPrimaryDoc = "app.R") and commit it.')
        print("Differences:")
        for line in found:
            print(f"  {line}")
        # On GitHub Actions, also as annotations: shown on the pull request,
        # and readable without the logs
        if os.environ.get("GITHUB_ACTIONS"):
            for line in found[:10]:
                print(f"::error title=manifest.json out of date::{line}")
        return 1
    print("manifest.json is up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
