#!/usr/bin/env python3
"""
Fine-tune an open Whisper model on prepared Iraqi Arabic data.

Reads train.jsonl and dev.jsonl written by prepare_data.py, trains with a
plain PyTorch loop, scores the dev set with the same WER/CER as the benchmark,
and saves the best checkpoint.

Usage (GPU recommended):
    python3 training/finetune_whisper.py --data data/prepared --model openai/whisper-small \
        --out models/whisper-small-iraqi --epochs 5 --batch-size 16 --lr 1e-5

Quick check that the code runs, with a tiny random model and no downloads:
    python3 training/finetune_whisper.py --data data/prepared --self-test

Install first:  python3 -m pip install -r training/requirements-train.txt
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
import time
import wave
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset
from transformers import (WhisperConfig, WhisperFeatureExtractor,
                          WhisperForConditionalGeneration, WhisperProcessor)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from stt_benchmark import error_rates  # noqa: E402  same scoring as the benchmark


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        if w.getframerate() != 16000 or w.getnchannels() != 1 or w.getsampwidth() != 2:
            raise ValueError(f"{path} is not 16 kHz mono 16-bit; run prepare_data.py")
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return pcm.astype(np.float32) / 32768.0


class SpeechDataset(Dataset):
    def __init__(self, data_dir: Path, split: str, limit: int | None = None):
        path = data_dir / f"{split}.jsonl"
        with path.open(encoding="utf-8") as f:
            self.items = [json.loads(line) for line in f if line.strip()]
        if limit:
            self.items = self.items[:limit]
        self.data_dir = data_dir

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, i: int) -> dict:
        item = self.items[i]
        return {"audio": read_wav(self.data_dir / item["audio"]), "text": item["text"]}


class CharTokenizer:
    """Tiny stand-in tokenizer for --self-test only (no download needed)."""

    def __init__(self, texts: list[str]):
        chars = sorted({c for t in texts for c in t})
        self.pad_token_id, self.bos_token_id, self.eos_token_id = 0, 1, 2
        self.vocab = {c: i + 3 for i, c in enumerate(chars)}
        self.inv = {i: c for c, i in self.vocab.items()}

    def __len__(self) -> int:
        return len(self.vocab) + 3

    def encode(self, text: str) -> list[int]:
        return [self.bos_token_id] + [self.vocab.get(c, 0) for c in text] + [self.eos_token_id]

    def decode(self, ids) -> str:
        return "".join(self.inv.get(int(i), "") for i in ids)


class Collator:
    def __init__(self, feature_extractor, encode, pad_id: int, max_label_len: int = 225):
        self.fe, self.encode, self.pad_id, self.max_len = feature_extractor, encode, pad_id, max_label_len

    def __call__(self, batch: list[dict]) -> dict:
        feats = self.fe([b["audio"] for b in batch], sampling_rate=16000,
                        return_tensors="pt").input_features
        labels = [self.encode(b["text"])[: self.max_len] for b in batch]
        width = max(len(x) for x in labels)
        padded = torch.full((len(labels), width), -100, dtype=torch.long)
        for i, ids in enumerate(labels):
            padded[i, : len(ids)] = torch.tensor(ids)
        # The model builds decoder inputs by shifting labels right, so the leading
        # start token is dropped from the labels it learns to predict.
        return {"input_features": feats, "labels": padded[:, 1:],
                "decoder_input_ids": padded[:, :-1].masked_fill(padded[:, :-1] == -100, self.pad_id),
                "texts": [b["text"] for b in batch]}


def build(args):
    if args.self_test:
        texts = [json.loads(l)["text"] for l in (args.data / "train.jsonl").open(encoding="utf-8")]
        tok = CharTokenizer(texts + ["ا"])
        fe = WhisperFeatureExtractor(feature_size=80)
        config = WhisperConfig(vocab_size=len(tok), d_model=64, encoder_layers=1,
                               decoder_layers=1, encoder_attention_heads=2,
                               decoder_attention_heads=2, encoder_ffn_dim=128,
                               decoder_ffn_dim=128, num_mel_bins=80, max_source_positions=1500,
                               max_target_positions=256, pad_token_id=tok.pad_token_id,
                               bos_token_id=tok.bos_token_id, eos_token_id=tok.eos_token_id,
                               decoder_start_token_id=tok.bos_token_id)
        model = WhisperForConditionalGeneration(config)
        model.generation_config.forced_decoder_ids = None
        return model, fe, tok.encode, tok.decode, tok.pad_token_id, None

    processor = WhisperProcessor.from_pretrained(args.model, language="arabic", task="transcribe")
    model = WhisperForConditionalGeneration.from_pretrained(args.model)
    model.generation_config.language = "arabic"
    model.generation_config.task = "transcribe"
    model.generation_config.forced_decoder_ids = None
    tok = processor.tokenizer
    tok.set_prefix_tokens(language="arabic", task="transcribe")

    def encode(text: str) -> list[int]:
        return tok(text).input_ids

    def decode(ids) -> str:
        return tok.decode(ids, skip_special_tokens=True)

    return model, processor.feature_extractor, encode, decode, tok.pad_token_id, processor


@torch.no_grad()
def evaluate(model, loader, decode, device, max_new_tokens: int) -> dict:
    model.eval()
    wers, cers = [], []
    for batch in loader:
        out = model.generate(batch["input_features"].to(device), max_new_tokens=max_new_tokens)
        for ids, ref in zip(out, batch["texts"]):
            wer, cer = error_rates(ref, decode(ids))
            wers.append(wer)
            cers.append(cer)
    model.train()
    if not wers:
        return {"wer": None, "cer": None}
    return {"wer": round(statistics.mean(wers), 4), "cer": round(statistics.mean(cers), 4)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--model", default="openai/whisper-small")
    ap.add_argument("--out", type=Path, default=Path("models/whisper-iraqi"))
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--grad-accum", type=int, default=1)
    ap.add_argument("--lr", type=float, default=1e-5)
    ap.add_argument("--warmup-steps", type=int, default=200)
    ap.add_argument("--eval-every", type=int, default=500, help="steps between dev evaluations")
    ap.add_argument("--fp16", action="store_true", help="mixed precision on a CUDA GPU")
    ap.add_argument("--freeze-encoder", action="store_true",
                    help="train only the decoder (less memory, less overfitting on small data)")
    ap.add_argument("--limit", type=int, help="use only N clips per split (quick test)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--self-test", action="store_true",
                    help="tiny random model and character tokenizer, no downloads")
    args = ap.parse_args(argv)

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if args.self_test:
        args.epochs, args.batch_size, args.eval_every, args.warmup_steps = 2, 2, 2, 1
        args.lr = 1e-3

    model, fe, encode, decode, pad_id, processor = build(args)
    if args.freeze_encoder:
        model.freeze_encoder()
    model.to(device)

    train = SpeechDataset(args.data, "train", args.limit)
    dev = SpeechDataset(args.data, "dev", args.limit)
    if len(train) == 0:
        sys.exit("train.jsonl is empty; run prepare_data.py first")
    collate = Collator(fe, encode, pad_id)
    train_dl = DataLoader(train, batch_size=args.batch_size, shuffle=True, collate_fn=collate)
    dev_dl = DataLoader(dev, batch_size=args.batch_size, collate_fn=collate)

    steps = math.ceil(len(train_dl) / args.grad_accum) * args.epochs
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / max(1, args.warmup_steps))
        * max(0.0, (steps - s) / max(1, steps - args.warmup_steps)))
    scaler = torch.amp.GradScaler("cuda", enabled=args.fp16 and device == "cuda")
    max_new = 64 if args.self_test else 225

    print(f"device={device} train={len(train)} dev={len(dev)} steps={steps}")
    best = {"wer": None}
    history = []
    step = 0
    started = time.time()
    model.train()
    for epoch in range(args.epochs):
        for i, batch in enumerate(train_dl):
            with torch.autocast(device_type="cuda", dtype=torch.float16,
                                enabled=args.fp16 and device == "cuda"):
                loss = model(input_features=batch["input_features"].to(device),
                             decoder_input_ids=batch["decoder_input_ids"].to(device),
                             labels=batch["labels"].to(device)).loss / args.grad_accum
            scaler.scale(loss).backward()
            if (i + 1) % args.grad_accum:
                continue
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt)
            scaler.update()
            opt.zero_grad()
            sched.step()
            step += 1
            if step % 10 == 0 or args.self_test:
                print(f"epoch {epoch} step {step}/{steps} loss {loss.item() * args.grad_accum:.4f}")
            if step % args.eval_every == 0 or step == steps:
                scores = evaluate(model, dev_dl, decode, device, max_new)
                history.append({"step": step, **scores})
                print(f"dev at step {step}: {scores}")
                improved = scores["wer"] is not None and (
                    best["wer"] is None
                    or (scores["wer"], scores["cer"]) < (best["wer"], best["cer"]))
                if improved and not args.self_test:
                    best = {"step": step, **scores}
                    model.save_pretrained(args.out)
                    if processor is not None:
                        processor.save_pretrained(args.out)
                elif improved:
                    best = {"step": step, **scores}

    args.out.mkdir(parents=True, exist_ok=True)
    report = {"model": "self-test" if args.self_test else args.model, "best": best,
              "history": history, "train_clips": len(train), "dev_clips": len(dev),
              "minutes": round((time.time() - started) / 60, 1)}
    (args.out / "training_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
