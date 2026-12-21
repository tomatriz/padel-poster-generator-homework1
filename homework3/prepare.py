"""Build reproducible Homework 3 inputs from the course's 200-record CSV."""

from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path


COURSE_CSV = (
    Path(__file__).resolve().parents[1]
    / "official-course/examples/mediafactory/data/kids.csv"
)


def build_manifest(source: Path, destination: Path, *, seed: int = 42) -> dict:
    with source.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != ["id", "name", "age", "wishlist"]:
            raise ValueError("Expected columns: id,name,age,wishlist")
        rows = list(reader)

    if len(rows) != 200:
        raise ValueError(f"Expected exactly 200 records, got {len(rows)}")
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids) or any(not value.strip() for value in ids):
        raise ValueError("Record IDs must be unique and nonempty")
    if any(not row["name"].strip() or not row["wishlist"].strip() for row in rows):
        raise ValueError("Every record needs a name and wishlist")

    rng = random.Random(seed)
    sampled = {
        rng.choice([row["id"] for index, row in enumerate(rows) if index % 10 == shard])
        for shard in range(10)
    }
    destination.mkdir(parents=True, exist_ok=True)
    shards = [destination / f"job-{index:02d}.jsonl" for index in range(10)]
    all_items = []
    for index, row in enumerate(rows):
        age = int(row["age"])
        if not 1 <= age <= 18:
            raise ValueError(f"Invalid age for {row['id']}: {age}")
        name, wish = row["name"].strip(), row["wishlist"].strip()
        text = (
            f"{name}, join Padel Pulse Junior! At age {age}, bring your energy "
            f"to the court. After the match, imagine winning {wish}. Let's play!"
        )
        item = {
            "id": row["id"],
            "name": name,
            "age": age,
            "wishlist": wish,
            "card_text": text,
            "voice_text": text,
            "image_prompt": (
                "Premium vertical padel event illustration for a junior club. "
                "Deep navy sports arena, cyan and neon lime rim light, dynamic padel "
                f"racket and ball, a single {wish} as a small prize display, "
                "clean center composition, no people, no faces, no text, no logos."
            ),
            "video_sample": row["id"] in sampled,
            "shard": index % 10,
        }
        all_items.append(item)

    (destination / "manifest.jsonl").write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in all_items),
        encoding="utf-8",
    )
    for index, path in enumerate(shards):
        path.write_text(
            "".join(
                json.dumps(item, ensure_ascii=False) + "\n"
                for item in all_items
                if item["shard"] == index
            ),
            encoding="utf-8",
        )

    pilot = next(item for item in all_items if item["video_sample"])
    (destination / "pilot.jsonl").write_text(
        json.dumps(pilot, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    plan = {
        "records": len(all_items),
        "jobs": len(shards),
        "records_per_job": 20,
        "video_seed": seed,
        "video_sample_ids": sorted(sampled),
        "pilot_id": pilot["id"],
        "creative_idea": "Padel Pulse Junior personalized event cards",
        "status": "inputs_only_no_gpu_run",
    }
    (destination / "plan.json").write_text(
        json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return plan


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=COURSE_CSV)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "inputs")
    args = parser.parse_args()
    print(json.dumps(build_manifest(args.source, args.out), indent=2))

