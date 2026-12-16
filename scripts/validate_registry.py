#!/usr/bin/env python3
"""Validate the LMM package registry (index.json, .lm files and manifests).

Standard library only. Run from anywhere:

    python3 scripts/validate_registry.py
    python3 scripts/validate_registry.py /path/to/registry
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
VERSION_RE = re.compile(r"^[0-9]+(\.[0-9]+){0,2}([-+][0-9A-Za-z.-]+)?$")
ALLOWED_TOP = {"larkin-package.json", "README.md", "LICENSE"}


def validate(root: Path) -> list[str]:
    problems: list[str] = []
    index_path = root / "index.json"
    try:
        data = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"index.json: cannot read: {exc}"]
    if not isinstance(data, dict):
        return ["index.json: top level must be an object"]
    if data.get("format") != "larkin-index" or data.get("format_version") != 1:
        problems.append("index.json: expected format larkin-index version 1")
    packages = data.get("packages")
    if not isinstance(packages, dict):
        return problems + ["index.json: `packages` must be an object"]
    for name, package in sorted(packages.items()):
        if not isinstance(name, str) or not NAME_RE.match(name):
            problems.append(f"index.json: invalid package name {name!r}")
            continue
        if not isinstance(package, dict):
            problems.append(f"index.json: packages.{name} must be an object")
            continue
        versions = package.get("versions")
        if not isinstance(versions, dict) or not versions:
            problems.append(f"index.json: packages.{name}.versions must be a non-empty object")
            continue
        for version, entry in sorted(versions.items()):
            label = f"{name}@{version}"
            if not isinstance(version, str) or not VERSION_RE.match(version):
                problems.append(f"{label}: invalid version")
                continue
            if not isinstance(entry, dict):
                problems.append(f"{label}: entry must be an object")
                continue
            expected_file = f"packages/{name}/{name}-{version}.lm"
            rel = entry.get("file", expected_file)
            if not isinstance(rel, str) or rel.startswith("/") or ".." in Path(rel).parts:
                problems.append(f"{label}: unsafe file path {rel!r}")
                continue
            archive = root / rel
            if not archive.is_file():
                problems.append(f"{label}: missing archive {rel}")
                continue
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            expected = entry.get("sha256")
            if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
                problems.append(f"{label}: index entry needs a 64-hex sha256")
            elif expected.lower() != digest:
                problems.append(f"{label}: sha256 mismatch (index {expected}, file {digest})")
            deps = entry.get("dependencies", {})
            if not isinstance(deps, dict):
                problems.append(f"{label}: dependencies must be an object")
            else:
                for dep_name, req in deps.items():
                    if not isinstance(dep_name, str) or not NAME_RE.match(dep_name):
                        problems.append(f"{label}: invalid dependency name {dep_name!r}")
                    if not isinstance(req, str) or not req:
                        problems.append(f"{label}: invalid requirement for {dep_name!r}")
            try:
                with zipfile.ZipFile(archive) as zf:
                    names = zf.namelist()
                    if "larkin-package.json" not in names:
                        problems.append(f"{label}: archive has no larkin-package.json")
                        continue
                    manifest = json.loads(zf.read("larkin-package.json").decode("utf-8"))
                    if manifest.get("format") != "larkin-lm" or manifest.get("format_version") != 1:
                        problems.append(f"{label}: bad manifest format")
                    if manifest.get("name") != name or manifest.get("version") != version:
                        problems.append(f"{label}: manifest name/version does not match index")
                    for entry_name in names:
                        if entry_name.endswith("/"):
                            continue
                        parts = Path(entry_name).parts
                        if entry_name in ALLOWED_TOP:
                            continue
                        if parts and parts[0] == "src" and len(parts) >= 2 and entry_name.endswith((".lk", ".lki")):
                            continue
                        problems.append(f"{label}: unexpected archive entry {entry_name!r}")
            except (OSError, ValueError, zipfile.BadZipFile) as exc:
                problems.append(f"{label}: invalid .lm archive: {exc}")
    return problems


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent
    problems = validate(root)
    if problems:
        print(f"registry validation FAILED ({len(problems)} problem(s))")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    data = json.loads((root / "index.json").read_text(encoding="utf-8"))
    count = sum(len(pkg.get("versions", {})) for pkg in data.get("packages", {}).values())
    print(f"registry OK: {len(data.get('packages', {}))} package(s), {count} version(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
