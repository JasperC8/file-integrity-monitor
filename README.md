# File Integrity Monitor

Record file contents in a known-good directory and review changes on the next scan. The demo creates and changes files only in its own temporary directory.

## Try it

Use Python 3.11 or newer from this folder. The tool runs offline using the standard library. On Windows you can replace `python` with `py`.

```sh
python integrity.py
python integrity.py --json
python integrity.py baseline examples baseline.json
python integrity.py check examples baseline.json
python -m unittest -v
```

## Try a change

The built-in demo reports one addition, one deletion, one modification and one unchanged file. The two commands with explicit paths take a baseline of examples and compare it immediately. To see a change yourself, copy the examples to a scratch directory, baseline that copy, edit settings.txt there and run check again.

## Design and limits

Hashes use SHA-256 through Python's streaming file_digest. Paths are relative, so a rename appears as a deletion and addition. File permissions, ownership, timestamps and empty directories are outside scope. Errors stop a scan so an unreadable directory does not become a list of false deletions.

Baseline creation refuses to overwrite an existing file or save inside the scanned directory. Protect the baseline separately and verify changes before creating a new snapshot. Use an ordinary, stable directory without links, junctions or mounted folders. This is an on-demand comparison and cannot catch edits reverted between scans or provide a consistent snapshot during concurrent writes.

## Handling data

The examples are fictional. Only review authorised data. Keep real inputs and reports outside the repository. Check staged files before committing.
