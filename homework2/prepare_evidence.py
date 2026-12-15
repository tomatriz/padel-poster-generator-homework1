"""Copy the two reviewed live runs into safe, portable submission evidence."""

from __future__ import annotations

import json
import ntpath
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs" / "02-multi-agent-media-workflows"
SELECTION = {
    "fixture-recovery": "20261214T202455Z-d316",
    "normal": "20261214T202815Z-473b",
}


def secret_values() -> list[str]:
    env = ROOT / ".env"
    if not env.exists():
        return []
    values = []
    for line in env.read_text(encoding="utf-8").splitlines():
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split("=", 1)
        if any(word in key.upper() for word in ("KEY", "TOKEN", "SECRET")):
            value = value.strip().strip('"\'')
            if len(value) >= 12:
                values.append(value)
    return values


def prepare(name: str, run_id: str, secrets: list[str]) -> None:
    source = RUNS / run_id
    target = ROOT / "evidence" / name
    target.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in (source / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    for row in rows:
        if row.get("asset_ref"):
            filename = ntpath.basename(row["asset_ref"])
            if filename == "fixture.png":
                row["asset_ref"] = "fixture_keyframe.png"
            else:
                row["asset_ref"] = f"evidence/{name}/{filename}"
                shutil.copy2(source / filename, target / filename)

    serialized = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    forbidden = [value for value in secrets if value in serialized]
    if forbidden or "C:\\Users\\" in serialized or "Bearer " in serialized:
        raise ValueError(f"Unsafe content in {name} evidence; nothing will be published")

    (target / "events.jsonl").write_text(serialized, encoding="utf-8")
    shutil.copy2(source / "metrics.json", target / "metrics.json")
    if name == "normal":
        (ROOT / "events.jsonl").write_text(serialized, encoding="utf-8")
        video = next(target.glob("video-*.mp4"))
        shutil.copy2(video, ROOT / "final_video.mp4")
    print(f"Prepared {name}: {len(rows)} events")


if __name__ == "__main__":
    secrets = secret_values()
    for name, run_id in SELECTION.items():
        prepare(name, run_id, secrets)
