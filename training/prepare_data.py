#!/usr/bin/env python3
"""
Prepare Iraqi Arabic speech data for fine-tuning a speech-to-text model.

Reads one or more sources listed in a JSON config, keeps only rows whose
license is on the allow-list, converts audio to 16 kHz mono WAV, cleans the
text, removes any sentence that appears in the benchmark manifests (so the
benchmark stays fair), and writes speaker-disjoint train/dev/test splits.

Usage:
    python3 training/prepare_data.py --config training/sources.example.json --out data/prepared

Outputs in --out:
    audio/<source>/<id>.wav    16 kHz mono clips
    train.jsonl dev.jsonl test.jsonl
                               {"audio": "...", "text": "...", "speaker": "...",
                                "source": "...", "license": "...", "duration": 3.2}
    stats.json                 hours per source and split
    ATTRIBUTION.md             credit lines required by CC-BY licenses

Requires ffmpeg. Uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import unicodedata
import wave
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Licenses that allow training a model and sharing it, including commercially.
# "own-consented" = recordings you made yourself with each speaker's written consent.
ALLOWED_LICENSES = {"CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "own-consented"}

MIN_SECONDS = 0.5
MAX_SECONDS = 30.0  # Whisper's input window

_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
_NOT_TEXT = re.compile(r"[^\w\s\u0600-\u06FF%]", re.UNICODE)
_SPACES = re.compile(r"\s+")


def clean_text(text: str) -> str:
    """Light cleaning for training targets: keep Iraqi letters (گ چ پ ڤ) as written,
    drop diacritics, tatweel, brackets, emojis and extra spaces."""
    text = unicodedata.normalize("NFKC", text or "")
    text = _DIACRITICS.sub("", text).replace("\u0640", "")
    text = _NOT_TEXT.sub(" ", text)
    return _SPACES.sub(" ", text).strip()


sys.path.insert(0, str(ROOT))
from stt_benchmark import normalize_arabic  # noqa: E402  same normalisation as the scorer


def benchmark_key(text: str) -> str:
    """Spelling-insensitive key used to keep benchmark sentences out of training."""
    return normalize_arabic(text)


def load_benchmark_sentences(paths: list[Path]) -> set[str]:
    keys = set()
    for p in paths:
        with p.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("reference"):
                    keys.add(benchmark_key(row["reference"]))
    return keys


def read_rows(path: Path, delimiter: str | None) -> list[dict]:
    if path.suffix == ".jsonl":
        with path.open(encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
    delim = delimiter or ("\t" if path.suffix == ".tsv" else ",")
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=delim))


def matches(row: dict, where: dict) -> bool:
    for col, wanted in where.items():
        value = str(row.get(col, "")).strip().lower()
        options = wanted if isinstance(wanted, list) else [wanted]
        if value not in {str(o).strip().lower() for o in options}:
            return False
    return True


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def convert(src: Path, dst: Path, start: float | None, end: float | None) -> None:
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    if end is not None:
        cmd += ["-to", f"{end:.3f}"]
    cmd += ["-i", str(src), "-ac", "1", "-ar", "16000", "-sample_fmt", "s16", str(dst)]
    subprocess.run(cmd, check=True)


def split_for(speaker: str, dev_share: float, test_share: float) -> str:
    """Stable, speaker-disjoint split: the same speaker always lands in one split."""
    bucket = int(hashlib.sha256(speaker.encode("utf-8")).hexdigest(), 16) % 10_000 / 10_000
    if bucket < test_share:
        return "test"
    if bucket < test_share + dev_share:
        return "dev"
    return "train"


def as_float(value) -> float | None:
    try:
        return None if value in (None, "") else float(value)
    except ValueError:
        return None


def prepare(config: dict, out: Path, dev_share: float, test_share: float,
            limit: int | None, split_by: str = "speaker") -> dict:
    if shutil.which("ffmpeg") is None:
        sys.exit("ffmpeg is required: https://ffmpeg.org/download.html")

    bench_files = [ROOT / p for p in config.get("benchmark_manifests", [])] or \
        sorted(ROOT.glob("manifest_*.csv"))
    excluded_sentences = load_benchmark_sentences(bench_files)

    out.mkdir(parents=True, exist_ok=True)
    splits: dict[str, list[dict]] = {"train": [], "dev": [], "test": []}
    stats: dict = {"sources": {}, "skipped": defaultdict(int)}
    attributions = []

    for src in config["sources"]:
        name = src["name"]
        license_id = src["license"]
        if license_id not in ALLOWED_LICENSES:
            print(f"[skip] {name}: license {license_id!r} is not on the allow-list "
                  f"{sorted(ALLOWED_LICENSES)}", file=sys.stderr)
            stats["skipped"]["license"] += 1
            continue
        if license_id.startswith("CC-BY"):
            attributions.append(src.get("attribution") or name)

        base = Path(src.get("base_dir", ".")).expanduser()
        rows = read_rows(base / src["metadata"], src.get("delimiter"))
        cols = {"audio": "file", "text": "reference", "speaker": "speaker",
                "start": "start", "end": "end", **src.get("columns", {})}
        audio_dir = base / src.get("audio_dir", ".")
        clip_dir = out / "audio" / name
        clip_dir.mkdir(parents=True, exist_ok=True)

        kept_seconds = 0.0
        kept = 0
        for i, row in enumerate(rows):
            if limit and kept >= limit:
                break
            if not matches(row, src.get("where", {})):
                stats["skipped"]["filter"] += 1
                continue
            text = clean_text(str(row.get(cols["text"], "")))
            if not text:
                stats["skipped"]["empty_text"] += 1
                continue
            if benchmark_key(text) in excluded_sentences:
                stats["skipped"]["benchmark_sentence"] += 1
                continue
            audio = audio_dir / str(row.get(cols["audio"], "")).strip()
            if not audio.is_file():
                stats["skipped"]["missing_audio"] += 1
                continue
            start, end = as_float(row.get(cols["start"])), as_float(row.get(cols["end"]))
            clip_id = hashlib.sha1(f"{audio}|{start}|{end}".encode()).hexdigest()[:16]
            dst = clip_dir / f"{clip_id}.wav"
            try:
                convert(audio, dst, start, end)
                seconds = wav_duration(dst)
            except (subprocess.CalledProcessError, wave.Error, EOFError):
                stats["skipped"]["bad_audio"] += 1
                dst.unlink(missing_ok=True)
                continue
            if not MIN_SECONDS <= seconds <= MAX_SECONDS:
                stats["skipped"]["duration"] += 1
                dst.unlink(missing_ok=True)
                continue
            speaker = f"{name}:{row.get(cols['speaker']) or audio.stem}"
            key = speaker if split_by == "speaker" else f"{speaker}|{clip_id}"
            split = split_for(key, dev_share, test_share)
            splits[split].append({
                "audio": str(dst.relative_to(out)), "text": text, "speaker": speaker,
                "source": name, "license": license_id, "duration": round(seconds, 3),
            })
            kept += 1
            kept_seconds += seconds
        stats["sources"][name] = {"license": license_id, "clips": kept,
                                  "hours": round(kept_seconds / 3600, 3)}
        print(f"[ok] {name}: {kept} clips, {kept_seconds / 3600:.2f} h")

    for split, items in splits.items():
        with (out / f"{split}.jsonl").open("w", encoding="utf-8") as f:
            for item in items:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        if not items:
            print(f"[warn] {split} split is empty: too few speakers for a speaker-disjoint "
                  f"split. Add speakers or use --split-by utterance.", file=sys.stderr)
        stats[split] = {"clips": len(items),
                        "hours": round(sum(x["duration"] for x in items) / 3600, 3),
                        "speakers": len({x["speaker"] for x in items})}
    stats["skipped"] = dict(stats["skipped"])
    (out / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2),
                                    encoding="utf-8")
    lines = ["# Attribution", "", "This prepared dataset includes material from:", ""]
    lines += [f"- {a}" for a in attributions] or ["- (no CC-BY sources)"]
    (out / "ATTRIBUTION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return stats


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("data/prepared"))
    ap.add_argument("--dev-share", type=float, default=0.1)
    ap.add_argument("--test-share", type=float, default=0.1)
    ap.add_argument("--limit", type=int, help="max clips per source (for a quick test)")
    ap.add_argument("--split-by", choices=["speaker", "utterance"], default="speaker",
                    help="speaker (default) keeps each speaker in one split, so dev/test "
                         "measure new voices; utterance spreads clips when speakers are few")
    args = ap.parse_args(argv)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    stats = prepare(config, args.out, args.dev_share, args.test_share, args.limit,
                    args.split_by)
    print(json.dumps({k: stats[k] for k in ("train", "dev", "test", "skipped")},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
