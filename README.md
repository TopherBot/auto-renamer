# auto‑renamer

**What it does**
- Monitors a directory (or a one‑off scan) for files that would clash on name.
- When a clash is detected, the tool automatically renames the new file by appending `_<n>` before the extension (e.g. `report.pdf → report_1.pdf`).
- Detects exact duplicate files using a SHA‑256 checksum and reports them without renaming.
- Emits concise, color‑coded notifications (✅ renamed, 🔍 duplicate, ⚠️ error).

**Why it’s useful**
- Prevents accidental overwrites when copying bulk files.
- Saves time by handling duplicate detection automatically.
- Very small footprint – a single Python file, no external dependencies.

**Installation**
```bash
# Requires Python ≥3.8
git clone https://github.com/your‑org/auto‑renamer.git
cd auto‑renamer
python -m pip install -r requirements.txt  # empty file, kept for future deps
```

**Usage**
```bash
# One‑off scan of a folder
python auto_rename.py /path/to/folder

# Continuous watch (requires the optional watchdog package)
python auto_rename.py --watch /path/to/folder
```

**Exit codes**
- `0` – all good, no errors.
- `1` – non‑recoverable error (e.g., permission issue).
- `2` – duplicates detected (still succeeded overall).

**License** – MIT (see `LICENSE`).
