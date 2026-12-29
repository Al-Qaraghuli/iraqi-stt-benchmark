#!/usr/bin/env python3
"""
Iraqi Arabic speech-to-text benchmark.

Compares how well several speech-to-text services understand Iraqi dialect
on your own recordings, and reports word error rate (WER), character error
rate (CER) and response time for each service.

Usage:
    python3 stt_benchmark.py --manifest manifest.csv --audio-dir recordings --out results_clinic

manifest.csv columns (UTF-8, header required):
    file,reference,speaker
    speaker1_001.m4a,اريد احجز موعد يوم الخميس الصبح,speaker1

Each service runs only when its API key is set as an environment variable:
    OPENAI_API_KEY                      -> openai
    AZURE_SPEECH_KEY + AZURE_SPEECH_REGION -> azure (locale ar-IQ)
    ELEVENLABS_API_KEY                  -> elevenlabs
    LOCAL_WHISPER_MODEL (path or name)  -> local_whisper (open model on this computer)
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

try:
    import requests
except ImportError:  # pragma: no cover
    sys.exit("Missing dependency: run  python3 -m pip install requests")

TIMEOUT_SECONDS = 120

# ---------------------------------------------------------------------------
# Arabic normalisation and error rates
# ---------------------------------------------------------------------------

_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
_TATWEEL = "\u0640"
_PUNCT = re.compile(r"[^\w\s]", re.UNICODE)
_SPACES = re.compile(r"\s+")

_CHAR_MAP = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ى": "ي", "ئ": "ي",
    "ؤ": "و",
    "ة": "ه",
    "گ": "ك", "ڤ": "ف", "چ": "ج", "پ": "ب", "ژ": "ز",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
})


def normalize_arabic(text: str) -> str:
    """Make spelling differences that don't change meaning count as equal."""
    text = unicodedata.normalize("NFKC", text or "")
    text = _DIACRITICS.sub("", text)
    text = text.replace(_TATWEEL, "")
    text = text.translate(_CHAR_MAP)
    text = _PUNCT.sub(" ", text)
    text = text.replace("_", " ")
    return _SPACES.sub(" ", text).strip().lower()


def _edit_distance(ref: list, hyp: list) -> int:
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i] + [0] * len(hyp)
        for j, h in enumerate(hyp, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h))
        prev = cur
    return prev[-1]


def error_rates(reference: str, hypothesis: str) -> tuple[float, float]:
    """Return (WER, CER) as fractions after Arabic normalisation."""
    ref = normalize_arabic(reference)
    hyp = normalize_arabic(hypothesis)
    ref_words, hyp_words = ref.split(), hyp.split()
    wer = _edit_distance(ref_words, hyp_words) / max(len(ref_words), 1)
    ref_chars, hyp_chars = list(ref.replace(" ", "")), list(hyp.replace(" ", ""))
    cer = _edit_distance(ref_chars, hyp_chars) / max(len(ref_chars), 1)
    return wer, cer


# ---------------------------------------------------------------------------
# Audio conversion
# ---------------------------------------------------------------------------

def to_wav_16k_mono(src: Path, workdir: Path) -> Path:
    """Convert any audio file to 16 kHz mono 16-bit WAV with ffmpeg."""
    if shutil.which("ffmpeg") is None:
        if src.suffix.lower() == ".wav":
            return src
        raise RuntimeError("ffmpeg is not installed and the file is not WAV")
    dst = workdir / (src.stem + ".wav")
    subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(src),
         "-ac", "1", "-ar", "16000", "-sample_fmt", "s16", str(dst)],
        check=True,
    )
    return dst


# ---------------------------------------------------------------------------
# Providers. Each takes a WAV path and returns the transcript text.
# ---------------------------------------------------------------------------

def openai_transcribe(wav: Path) -> str:
    model = os.environ.get("OPENAI_STT_MODEL", "gpt-transcribe")
    data = {"model": model, "response_format": "json"}
    if os.environ.get("OPENAI_STT_LANGUAGES", "ar"):
        # gpt-transcribe takes an array called "languages"; older models
        # took a single "language". Set OPENAI_STT_LANGUAGES="" to let the
        # model detect the language itself.
        field = "language" if "4o" in model or "whisper" in model else "languages[]"
        data[field] = os.environ.get("OPENAI_STT_LANGUAGES", "ar")
    with wav.open("rb") as f:
        resp = requests.post(
            "https://api.openai.com/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
            data=data,
            files={"file": (wav.name, f, "audio/wav")},
            timeout=TIMEOUT_SECONDS,
        )
    resp.raise_for_status()
    return resp.json().get("text", "")


def azure_transcribe(wav: Path) -> str:
    region = os.environ["AZURE_SPEECH_REGION"]
    locale = os.environ.get("AZURE_STT_LOCALE", "ar-IQ")
    url = (f"https://{region}.stt.speech.microsoft.com/speech/recognition/"
           f"conversation/cognitiveservices/v1?language={locale}&format=simple")
    resp = requests.post(
        url,
        headers={
            "Ocp-Apim-Subscription-Key": os.environ["AZURE_SPEECH_KEY"],
            "Content-Type": "audio/wav; codecs=audio/pcm; samplerate=16000",
            "Accept": "application/json",
        },
        data=wav.read_bytes(),
        timeout=TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    body = resp.json()
    if body.get("RecognitionStatus") not in (None, "Success"):
        raise RuntimeError(f"Azure status: {body.get('RecognitionStatus')}")
    return body.get("DisplayText", "")


def elevenlabs_transcribe(wav: Path) -> str:
    data = {
        "model_id": os.environ.get("ELEVENLABS_STT_MODEL", "scribe_v2"),
        "language_code": os.environ.get("ELEVENLABS_STT_LANGUAGE", "ar"),
    }
    with wav.open("rb") as f:
        resp = requests.post(
            "https://api.elevenlabs.io/v1/speech-to-text",
            headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]},
            data=data,
            files={"file": (wav.name, f, "audio/wav")},
            timeout=TIMEOUT_SECONDS,
        )
    resp.raise_for_status()
    return resp.json().get("text", "")


_LOCAL_PIPE = None


def local_whisper_transcribe(wav: Path) -> str:
    """A Whisper model on this computer, e.g. one fine-tuned with training/.
    Needs: python3 -m pip install -r training/requirements-train.txt"""
    global _LOCAL_PIPE
    if _LOCAL_PIPE is None:
        from transformers import pipeline  # imported only when this provider runs
        import torch
        _LOCAL_PIPE = pipeline(
            "automatic-speech-recognition",
            model=os.environ["LOCAL_WHISPER_MODEL"],
            device=0 if torch.cuda.is_available() else -1,
        )
    out = _LOCAL_PIPE(str(wav), generate_kwargs={"language": "arabic", "task": "transcribe"})
    return out.get("text", "")


@dataclass
class Provider:
    name: str
    env: tuple[str, ...]
    run: Callable[[Path], str]

    def available(self) -> bool:
        return all(os.environ.get(k) for k in self.env)


PROVIDERS = [
    Provider("openai", ("OPENAI_API_KEY",), openai_transcribe),
    Provider("azure", ("AZURE_SPEECH_KEY", "AZURE_SPEECH_REGION"), azure_transcribe),
    Provider("elevenlabs", ("ELEVENLABS_API_KEY",), elevenlabs_transcribe),
    Provider("local_whisper", ("LOCAL_WHISPER_MODEL",), local_whisper_transcribe),
]


# ---------------------------------------------------------------------------
# Benchmark
# ---------------------------------------------------------------------------

def read_manifest(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("file") or "").strip()]
    for r in rows:
        if not (r.get("reference") or "").strip():
            raise SystemExit(f"Row for {r['file']} has no reference text")
    return rows


def run(manifest: Path, audio_dir: Path, out_dir: Path,
        providers: list[Provider]) -> list[dict]:
    rows = read_manifest(manifest)
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, row in enumerate(rows, 1):
            src = audio_dir / row["file"].strip()
            if not src.exists():
                print(f"[{i}/{len(rows)}] missing file: {src}", file=sys.stderr)
                continue
            wav = to_wav_16k_mono(src, Path(tmp))
            for p in providers:
                started = time.perf_counter()
                error = ""
                try:
                    text = p.run(wav)
                except Exception as exc:  # keep going on one failure
                    text, error = "", f"{type(exc).__name__}: {exc}"[:300]
                seconds = time.perf_counter() - started
                wer, cer = error_rates(row["reference"], text) if not error else (None, None)
                results.append({
                    "file": row["file"], "speaker": row.get("speaker", ""),
                    "provider": p.name, "reference": row["reference"],
                    "hypothesis": text,
                    "wer": None if wer is None else round(wer, 4),
                    "cer": None if cer is None else round(cer, 4),
                    "seconds": round(seconds, 2), "error": error,
                })
                status = error or f"WER {wer:.0%}"
                print(f"[{i}/{len(rows)}] {p.name:<10} {row['file']}: {status}")
    write_outputs(results, out_dir)
    return results


def summarize(results: list[dict]) -> list[dict]:
    summary = []
    for name in sorted({r["provider"] for r in results}):
        ok = [r for r in results if r["provider"] == name and not r["error"]]
        failed = sum(1 for r in results if r["provider"] == name and r["error"])
        if not ok:
            summary.append({"provider": name, "files": 0, "failed": failed})
            continue
        summary.append({
            "provider": name,
            "files": len(ok),
            "failed": failed,
            "mean_wer": round(statistics.mean(r["wer"] for r in ok), 4),
            "mean_cer": round(statistics.mean(r["cer"] for r in ok), 4),
            "understood_share": round(sum(r["wer"] <= 0.15 for r in ok) / len(ok), 4),
            "median_seconds": round(statistics.median(r["seconds"] for r in ok), 2),
        })
    return sorted(summary, key=lambda s: s.get("mean_wer", 99))


def write_outputs(results: list[dict], out_dir: Path) -> None:
    detail = out_dir / "results_detail.csv"
    with detail.open("w", encoding="utf-8-sig", newline="") as f:
        fields = ["file", "speaker", "provider", "wer", "cer", "seconds",
                  "reference", "hypothesis", "error"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(results)
    summary = summarize(results)
    (out_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nSummary (lower WER is better; understood_share = files with WER <= 15%):")
    for s in summary:
        print(json.dumps(s, ensure_ascii=False))
    print(f"\nDetails: {detail}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--audio-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("results_output"))
    ap.add_argument("--only", nargs="*", help="run only these providers")
    args = ap.parse_args(argv)

    chosen = [p for p in PROVIDERS if p.available()
              and (not args.only or p.name in args.only)]
    if not chosen:
        print("No provider keys set. See README.md for the environment variables.",
              file=sys.stderr)
        return 2
    print("Providers:", ", ".join(p.name for p in chosen))
    run(args.manifest, args.audio_dir, args.out, chosen)
    return 0


if __name__ == "__main__":
    sys.exit(main())
