"""Run the Homework 2 recovery scenario fully offline.

This exercises the real planner/generator/reviewer orchestration and trace
contract with scripted model replies and placeholder GPU assets. It never calls
an external model or paid GPU.
"""

import asyncio
from pathlib import Path

from models import Brief
from review_loop import Rubric, review


ROOT = Path(__file__).resolve().parent


async def main() -> None:
    print("Loading brief and rubric")
    brief = Brief.from_yaml(ROOT / "brief.yaml")
    rubric = Rubric.from_yaml(ROOT / "rubric.yaml")
    print("Entering planner/generator/reviewer loop")
    await review(
        brief,
        rubric,
        fake=True,
        fixture=ROOT / "fixture_keyframe.png",
    )


if __name__ == "__main__":
    print("Starting offline Homework 2 recovery run")
    asyncio.run(main())
