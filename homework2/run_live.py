"""Run the real Homework 2 workflow after Nebius resources are available.

The script refuses to guess prices. Supply the current rates explicitly so the
trace records measured costs rather than made-up values. The video still asks
for a human confirmation after the keyframe passes the judge.
"""

from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path

from models import Brief
from review_loop import Rubric, review
from tracing import LLMPrice


ROOT = Path(__file__).resolve().parent


def required_rate(name: str) -> float:
    """Read a non-negative USD rate from the environment."""
    raw = os.getenv(name)
    if raw is None:
        raise SystemExit(f"Missing {name}; set the verified current USD rate before running.")
    try:
        value = float(raw)
    except ValueError as exc:
        raise SystemExit(f"{name} must be a number, got {raw!r}.") from exc
    if value < 0:
        raise SystemExit(f"{name} must be non-negative.")
    return value


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--fixture",
        action="store_true",
        help="Use fixture_keyframe.png as attempt 1 to demonstrate recovery.",
    )
    parser.add_argument("--budget-usd", type=float, default=2.0)
    args = parser.parse_args()

    brief = Brief.from_yaml(ROOT / "brief.yaml")
    rubric = Rubric.from_yaml(ROOT / "rubric.yaml")
    price = LLMPrice(
        input_per_m=required_rate("LLM_INPUT_USD_PER_M"),
        output_per_m=required_rate("LLM_OUTPUT_USD_PER_M"),
    )
    judge_price = LLMPrice(
        input_per_m=required_rate("JUDGE_INPUT_USD_PER_M"),
        output_per_m=required_rate("JUDGE_OUTPUT_USD_PER_M"),
    )
    await review(
        brief,
        rubric,
        fake=False,
        fixture=ROOT / "fixture_keyframe.png" if args.fixture else None,
        approve_video=True,
        budget_usd=args.budget_usd,
        image_gpu_price=required_rate("SANA_GPU_USD_PER_H"),
        video_gpu_price=required_rate("WAN_GPU_USD_PER_H"),
        price=price,
        judge_price=judge_price,
    )


if __name__ == "__main__":
    asyncio.run(main())

