"""Real GPU worker for one Homework 3 shard on a Nebius bucket mount.

The model recipes come from the course's Module 1. No fake inference is used.
Each asset has a checkpoint in the mounted bucket, so a new Job with the same
run ID can skip completed assets after a preemption or deliberate cancellation.
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import re
import shutil
import tempfile
import time
import uuid
import wave
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageStat

from common import load_pipeline
from models import KOKORO, SANA, WAN_I2V


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def spec_hash(item: dict) -> str:
    return hashlib.sha256(json.dumps(item, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def write_once(destination: Path, source: Path) -> None:
    """Copy a finished local file to the object mount in one sequential write."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)


def write_json(destination: Path, value: dict) -> None:
    with tempfile.TemporaryDirectory() as scratch:
        local = Path(scratch) / "item.json"
        local.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        write_once(destination, local)


def load_shard(path: Path) -> list[dict]:
    items = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not items or len(items) > 20:
        raise ValueError("A shard must contain between 1 and 20 records")
    ids = [item["id"] for item in items]
    if len(set(ids)) != len(ids) or any(re.fullmatch(r"[A-Za-z0-9_-]+", ident) is None for ident in ids):
        raise ValueError("IDs must be unique and safe as folder names")
    return items


def checkpoint_ok(folder: Path, stage: str, item: dict) -> bool:
    check = folder / f"{stage}.json"
    if not check.is_file():
        return False
    try:
        data = json.loads(check.read_text(encoding="utf-8"))
        asset = folder / data["filename"]
        return (
            data["spec_hash"] == spec_hash(item)
            and data["stage"] == stage
            and asset.is_file()
            and asset.stat().st_size > 0
            and digest(asset) == data["sha256"]
        )
    except (KeyError, ValueError, OSError, json.JSONDecodeError):
        return False


def save_stage(folder: Path, stage: str, filename: str, item: dict, local: Path, elapsed_s: float) -> None:
    asset = folder / filename
    write_once(asset, local)
    check = {
        "stage": stage,
        "filename": filename,
        "spec_hash": spec_hash(item),
        "sha256": digest(local),
        "bytes": local.stat().st_size,
        "generation_s": round(elapsed_s, 3),
        "completed_at": utc_now(),
    }
    write_json(folder / f"{stage}.json", check)
    print(json.dumps({"event": "completed", "record_id": item["id"], **check}), flush=True)


def release_gpu() -> None:
    import torch

    gc.collect()
    torch.cuda.empty_cache()


def card_image(illustration: Path, item: dict) -> Image.Image:
    canvas = Image.new("RGB", (1024, 1224), "#071A2E")
    with Image.open(illustration) as source:
        canvas.paste(ImageOps.fit(source.convert("RGB"), (1024, 850)), (0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 850, 1024, 1224), fill="#071A2E")
    title = ImageFont.truetype("/assets/fonts/Inter-Bold.ttf", 63)
    body = ImageFont.truetype("/assets/fonts/Inter-Regular.ttf", 34)
    draw.text((512, 906), "PADEL PULSE JUNIOR", font=title, fill="#A9F432", anchor="mm")
    words = item["card_text"].split()
    lines: list[str] = []
    line = ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if draw.textlength(candidate, font=body) > 900 and line:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    draw.multiline_text((512, 1015), "\n".join(lines), font=body, fill="#FFFFFF", anchor="ma", align="center", spacing=12)
    return canvas


def judge_record(folder: Path, item: dict) -> dict:
    """Technical acceptance checks; these do not judge prompt adherence."""
    stages = ["image", "card", "voice"] + (["video"] if item["video_sample"] else [])
    checks = {stage: checkpoint_ok(folder, stage, item) for stage in stages}
    if checks["image"]:
        try:
            with Image.open(folder / "image.png") as picture:
                picture.load()
                gray = picture.convert("L")
                stats = ImageStat.Stat(gray)
                checks["image_decodable"] = picture.size == (SANA.width, SANA.height)
                checks["image_not_blank"] = 5 < stats.mean[0] < 250 and stats.stddev[0] > 8
        except (OSError, ValueError):
            checks["image_decodable"] = checks["image_not_blank"] = False
    if checks["card"]:
        try:
            with Image.open(folder / "card.png") as picture:
                picture.load()
                checks["card_decodable"] = picture.size == (1024, 1224)
        except (OSError, ValueError):
            checks["card_decodable"] = False
    if checks["voice"]:
        try:
            with wave.open(str(folder / "voice.wav")) as wav:
                checks["voice_playable"] = (
                    wav.getnchannels() == 1
                    and wav.getframerate() == KOKORO.sample_rate
                    and wav.getnframes() / wav.getframerate() >= 0.5
                )
        except (OSError, ValueError, wave.Error):
            checks["voice_playable"] = False
    if item["video_sample"] and checks["video"]:
        import imageio.v2 as imageio

        try:
            with imageio.get_reader(str(folder / "video.mp4"), format="ffmpeg") as reader:
                frame = reader.get_data(0)
                checks["video_decodable"] = frame.size > 0
        except (OSError, ValueError, RuntimeError):
            checks["video_decodable"] = False
    return {"version": 1, "checks": checks, "passed": all(checks.values())}


def finalize_record(folder: Path, item: dict) -> dict:
    destination = folder / "result.json"
    if destination.is_file():
        existing = json.loads(destination.read_text(encoding="utf-8"))
        if existing.get("spec_hash") == spec_hash(item) and existing.get("technical_judge", {}).get("version") == 1:
            return existing
    stages = ["image", "card", "voice"] + (["video"] if item["video_sample"] else [])
    judgement = judge_record(folder, item)
    report = {
        "record_id": item["id"], "spec_hash": spec_hash(item),
        "technical_judge": judgement,
        "stages": {stage: json.loads((folder / f"{stage}.json").read_text(encoding="utf-8")) for stage in stages},
        "completed_at": utc_now(),
    }
    write_json(destination, report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shard", type=Path, required=True)
    parser.add_argument("--bucket-root", type=Path, default=Path("/data"))
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--attempt-id", default=uuid.uuid4().hex[:12])
    args = parser.parse_args()
    if re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id) is None:
        parser.error("run-id must be safe as a folder name")

    items = load_shard(args.shard)
    out = args.bucket_root / "runs" / args.run_id / args.shard.stem
    out.mkdir(parents=True, exist_ok=True)
    started_at = utc_now()
    wall_start = time.perf_counter()
    loads: dict[str, float] = {}
    print(json.dumps({"event": "job_started", "run_id": args.run_id, "attempt_id": args.attempt_id,
                      "shard": args.shard.stem, "at": started_at, "records": len(items)}), flush=True)

    # Image model stays loaded for all pending images in this shard.
    pending = [item for item in items if not checkpoint_ok(out / item["id"], "image", item)]
    if pending:
        start = time.perf_counter()
        pipe = load_pipeline(SANA)
        loads["sana"] = round(time.perf_counter() - start, 3)
        import torch

        for item in pending:
            folder = out / item["id"]
            with tempfile.TemporaryDirectory() as scratch:
                local = Path(scratch) / "image.png"
                start = time.perf_counter()
                rng = torch.Generator(device="cuda").manual_seed(SANA.seed)
                image = pipe(prompt=item["image_prompt"], **SANA.params, generator=rng).images[0]
                image.save(local)
                save_stage(folder, "image", "image.png", item, local, time.perf_counter() - start)
        del pipe
        release_gpu()

    for item in items:
        folder = out / item["id"]
        if checkpoint_ok(folder, "card", item):
            continue
        if not checkpoint_ok(folder, "image", item):
            raise RuntimeError(f"Missing image for {item['id']}")
        with tempfile.TemporaryDirectory() as scratch:
            local = Path(scratch) / "card.png"
            start = time.perf_counter()
            card_image(folder / "image.png", item).save(local)
            save_stage(folder, "card", "card.png", item, local, time.perf_counter() - start)

    pending = [item for item in items if not checkpoint_ok(out / item["id"], "voice", item)]
    if pending:
        from kokoro import KPipeline
        import numpy as np

        start = time.perf_counter()
        voice = KPipeline(lang_code=KOKORO.lang_code, repo_id=KOKORO.model)
        loads["kokoro"] = round(time.perf_counter() - start, 3)
        for item in pending:
            with tempfile.TemporaryDirectory() as scratch:
                local = Path(scratch) / "voice.wav"
                start = time.perf_counter()
                chunks = [np.asarray(chunk) for _, _, chunk in voice(item["voice_text"], voice=KOKORO.voice)]
                audio = np.concatenate(chunks)
                with wave.open(str(local), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(KOKORO.sample_rate)
                    wav.writeframes((audio.clip(-1, 1) * 32767).astype("<i2").tobytes())
                save_stage(out / item["id"], "voice", "voice.wav", item, local, time.perf_counter() - start)
        del voice
        release_gpu()

    for item in items:
        if not item["video_sample"]:
            finalize_record(out / item["id"], item)

    pending = [item for item in items if item["video_sample"] and not checkpoint_ok(out / item["id"], "video", item)]
    if pending:
        import torch
        from diffusers import WanImageToVideoPipeline
        from diffusers.utils import export_to_video

        start = time.perf_counter()
        video_pipe = WanImageToVideoPipeline.from_pretrained(WAN_I2V.model, torch_dtype=torch.bfloat16).to("cuda")
        loads["wan"] = round(time.perf_counter() - start, 3)
        for item in pending:
            folder = out / item["id"]
            with tempfile.TemporaryDirectory() as scratch:
                local = Path(scratch) / "video.mp4"
                start = time.perf_counter()
                with Image.open(folder / "image.png") as source:
                    first_frame = ImageOps.fit(source.convert("RGB"), WAN_I2V.size)
                rng = torch.Generator(device="cuda").manual_seed(WAN_I2V.seed)
                frames = video_pipe(
                    image=first_frame,
                    prompt="A padel ball arcs across a neon-lit court as the camera gently moves forward.",
                    **WAN_I2V.params,
                    generator=rng,
                ).frames[0]
                export_to_video(frames, str(local), fps=WAN_I2V.fps)
                save_stage(folder, "video", "video.mp4", item, local, time.perf_counter() - start)
        del video_pipe
        release_gpu()

    accepted = sum(finalize_record(out / item["id"], item)["technical_judge"]["passed"] for item in items)
    attempt = {
        "run_id": args.run_id, "shard": args.shard.stem, "attempt_id": args.attempt_id,
        "started_at": started_at, "finished_at": utc_now(),
        "worker_wall_s": round(time.perf_counter() - wall_start, 3),
        "model_load_s": loads, "records": len(items), "technical_judge_accepted": accepted,
        "image_generation_s": [
            json.loads((out / item["id"] / "image.json").read_text(encoding="utf-8"))["generation_s"]
            for item in items
        ],
    }
    write_json(out / f"attempt-{args.attempt_id}.json", attempt)
    print(json.dumps({"event": "attempt_summary", **attempt}), flush=True)
    return 0 if accepted == len(items) else 1


if __name__ == "__main__":
    raise SystemExit(main())

