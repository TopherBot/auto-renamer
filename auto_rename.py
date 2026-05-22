#!/usr/bin/env python3
"""auto_rename – tiny utility for auto‑renaming colliding files and detecting duplicates.

Features:
  • One‑off scan or optional continuous watch (via watchdog if installed).
  • Collision handling: rename new file to "name_<n>.ext" where <n> is the smallest integer
    that yields a unique filename.
  • Duplicate detection: compare SHA‑256 hashes; report duplicates without renaming.
  • Console notifications: ✅ renamed, 🔍 duplicate, ⚠️ error.

Usage:
  python auto_rename.py [--watch] <directory>
"""

import argparse
import hashlib
import os
import sys
from pathlib import Path

# Optional import for live watching – if unavailable we fall back to one‑off mode.
try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:  # pragma: no cover
    WATCHDOG_AVAILABLE = False

# ----------------------------- Helper functions -----------------------------

def sha256_path(path: Path) -> str:
    """Return the SHA‑256 hex digest of a file.
    Reads the file in 1 MiB chunks to handle large files safely.
    """
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def unique_name(dest_dir: Path, original: Path) -> Path:
    """Generate a unique filename in *dest_dir* based on *original*.
    Example: "report.pdf" → "report_1.pdf", "report_2.pdf", …
    """
    stem = original.stem
    suffix = original.suffix
    counter = 1
    candidate = dest_dir / f"{stem}_{counter}{suffix}"
    while candidate.exists():
        counter += 1
        candidate = dest_dir / f"{stem}_{counter}{suffix}"
    return candidate

def process_file(src: Path, dest_dir: Path, hash_index: dict, duplicates: list) -> bool:
    """Handle a single file.
    Returns *True* if the file was renamed, *False* otherwise.
    Updates *hash_index* and *duplicates* in‑place.
    """
    try:
        file_hash = sha256_path(src)
    except Exception as exc:  # pragma: no cover
        print(f"⚠️  Could not hash {src}: {exc}")
        return False

    # Duplicate detection (different path, same hash)
    if file_hash in hash_index:
        duplicates.append((src, hash_index[file_hash]))
        print(f"🔍 Duplicate: {src} ↔ {hash_index[file_hash]}")
        return False
    else:
        hash_index[file_hash] = src

    target = dest_dir / src.name
    if target.exists() and target.resolve() != src.resolve():
        # Name clash – rename the incoming file
        new_path = unique_name(dest_dir, src)
        src.rename(new_path)
        print(f"✅ Renamed: {src.name} → {new_path.name}")
        return True
    else:
        # No clash – nothing to do
        return False

# ------------------------------- Watch mode -------------------------------

if WATCHDOG_AVAILABLE:
    class RenameHandler(FileSystemEventHandler):
        def __init__(self, base_dir: Path, hash_index: dict, duplicates: list):
            self.base_dir = base_dir
            self.hash_index = hash_index
            self.duplicates = duplicates

        def on_created(self, event):
            if event.is_directory:
                return
            src = Path(event.src_path)
            # Process only files directly inside the watched directory (no recursion)
            if src.parent != self.base_dir:
                return
            process_file(src, self.base_dir, self.hash_index, self.duplicates)

# ------------------------------- Main flow -------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description='auto‑renamer – auto‑rename colliding files & detect duplicates')
    parser.add_argument('directory', type=Path, help='Path to the folder to scan/watch')
    parser.add_argument('--watch', action='store_true', help='Enable live watching (requires watchdog)')
    args = parser.parse_args()

    base_dir = args.directory.resolve()
    if not base_dir.is_dir():
        print(f"⚠️  Provided path is not a directory: {base_dir}")
        return 1

    hash_index = {}
    duplicates = []

    if args.watch:
        if not WATCHDOG_AVAILABLE:
            print("⚠️  watchdog package not installed – falling back to one‑off scan")
        else:
            event_handler = RenameHandler(base_dir, hash_index, duplicates)
            observer = Observer()
            observer.schedule(event_handler, str(base_dir), recursive=False)
            observer.start()
            print(f"🔧 Watching {base_dir} (Ctrl+C to stop)...")
            try:
                while True:
                    pass
            except KeyboardInterrupt:  # pragma: no cover
                observer.stop()
            observer.join()
            return 0 if not duplicates else 2

    # One‑off scan mode
    for entry in base_dir.iterdir():
        if entry.is_file():
            process_file(entry, base_dir, hash_index, duplicates)

    return 0 if not duplicates else 2

if __name__ == "__main__":
    sys.exit(main())
