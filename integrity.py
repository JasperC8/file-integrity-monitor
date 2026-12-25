"""Compare the contents of a directory against a saved SHA-256 baseline."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory


def fail(error):
    raise error


def scan(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Choose an existing directory, not a symbolic link")
    files = {}
    for directory, dirs, names in os.walk(root, onerror=fail):
        folder = Path(directory)
        for name in dirs + names:
            path = folder / name
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise ValueError(f"Linked path requires review: {path}")
        for name in sorted(names):
            path = folder / name
            if not path.is_file():
                raise ValueError(f"Unsupported file: {path}")
            with path.open("rb") as f:
                files[path.relative_to(root).as_posix()] = hashlib.file_digest(f, "sha256").hexdigest()
    return files


def baseline(root, output):
    if output.resolve().is_relative_to(root.resolve()):
        raise ValueError("Store the baseline outside the monitored directory")
    records = scan(root)
    data = {"version": 1, "root": str(root.resolve()), "files": records}
    with output.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)
    return {"recorded": len(records)}


def compare(before, after):
    common = before.keys() & after.keys()
    changed = sorted(p for p in common if before[p] != after[p])
    return {"scanned": len(after), "unchanged": len(common) - len(changed),
            "added": sorted(after.keys() - before.keys()),
            "deleted": sorted(before.keys() - after.keys()), "modified": changed}


def check(root, source):
    data = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("Unsupported baseline")
    if data.get("root") != str(root.resolve()):
        raise ValueError("Directory differs from baseline")
    records = data.get("files")
    if not isinstance(records, dict) or any(
        not isinstance(v, str) or not re.fullmatch("[a-f0-9]{64}", v)
        for v in records.values()
    ):
        raise ValueError("Invalid fingerprint data")
    return compare(records, scan(root))


def demo():
    with TemporaryDirectory() as temp:
        folder = Path(temp) / "monitored"
        folder.mkdir()
        output = Path(temp) / "baseline.json"
        for name in ("settings.txt", "old.txt", "stable.txt"):
            (folder / name).write_text("v1", encoding="utf-8")
        baseline(folder, output)
        (folder / "settings.txt").write_text("v2", encoding="utf-8")
        (folder / "old.txt").unlink()
        (folder / "new.txt").write_text("new", encoding="utf-8")
        return check(folder, output)


def render(result):
    if "recorded" in result:
        return f"Recorded {result['recorded']} fingerprints"
    lines = [f"{result['scanned']} scanned | {result['unchanged']} unchanged"]
    for status in ("added", "deleted", "modified"):
        for name in result[status]:
            lines.append(f"{status.upper()}  {ascii(name)}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["demo", "baseline", "check"], nargs="?", default="demo")
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("snapshot", nargs="?", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.mode == "demo":
            if args.folder or args.snapshot:
                parser.error("The demo takes no paths")
            result = demo()
        else:
            if not args.folder or not args.snapshot:
                parser.error("Supply a folder and baseline file")
            action = baseline if args.mode == "baseline" else check
            result = action(args.folder, args.snapshot)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2) if args.json else render(result))


if __name__ == "__main__":
    main()
