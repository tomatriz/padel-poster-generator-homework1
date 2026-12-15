"""Reproduce Q4 and Q5 of the live 2026 Module 2 homework."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, model_validator
from pydantic_ai import Agent, BinaryContent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider


ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / "media-agent-homework2" / ".env"
ASSETS = ROOT / "official-course" / "01-consistent-media-generation-on-serverless-gpus" / "assets"
MODEL_NAME = "zai-org/GLM-5.3-Flash"
CASES = {
    "02-first-image.png": (ASSETS / "02-first-image.png", "PASS"),
    "2b_gift_under_stars.webp": (ASSETS / "2b_gift_under_stars.webp", "RETRY"),
    "h100_k01_illustration.png": (ASSETS / "example_runs" / "h100_k01_illustration.png", "RETRY"),
}


class Review(BaseModel):
    verdict: Literal["PASS", "RETRY"]
    problems: list[str]
    fix: str

    @model_validator(mode="after")
    def retry_says_what_to_change(self):
        if self.verdict == "RETRY" and not (self.problems and self.fix.strip()):
            raise ValueError("A RETRY needs at least one problem and a fix for the prompt.")
        return self


def load_key() -> str:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if line.startswith("NEBIUS_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("NEBIUS_API_KEY missing")


def judge_agent(shorter: bool) -> Agent:
    brief = """Idea: Emma's Christmas card. Emma, 7, wished for a telescope: the telescope on snow under
a starry night sky, with a small decorated Christmas tree and wrapped presents,
in a whimsical children's-book style

Must show: the telescope, snow on the ground, the night sky with stars
Must not show: people or faces"""
    if not shorter:
        brief += ", readable text or letters, logos or brand names"
    instructions = f"""You review keyframes for an animated Christmas card. Compare the image with the brief:

{brief}

PASS only if everything in "Must show" is clearly visible and nothing
from "Must not show" is in the image. Otherwise RETRY: list the problems
and say how to change the image prompt to fix them."""
    model = OpenAIChatModel(
        model_name=MODEL_NAME,
        provider=OpenAIProvider(
            base_url="https://api.tokenfactory.nebius.com/v1/",
            api_key=load_key(),
        ),
    )
    return Agent(model=model, name="image_judge", output_type=Review, instructions=instructions)


async def run(shorter: bool, repeats: int) -> None:
    agent = judge_agent(shorter)
    results = []
    for name, (path, expected) in CASES.items():
        image = BinaryContent(data=path.read_bytes(), media_type=f"image/{path.suffix[1:]}")
        for index in range(repeats):
            try:
                result = await agent.run(["Review this image.", image])
                verdict = result.output.verdict
                results.append({"case": name, "trial": index + 1, "reference": expected,
                                "verdict": verdict, "matches": verdict == expected,
                                "tokens": result.usage.total_tokens})
            except Exception as exc:
                results.append({"case": name, "trial": index + 1, "reference": expected,
                                "verdict": "error", "matches": False,
                                "error_type": type(exc).__name__})
            print(f"{name} trial {index + 1}: {results[-1]['verdict']}", flush=True)
    out = Path(__file__).with_name("q4_results.json" if shorter else "q5_results.json")
    out.write_text(json.dumps({"model": MODEL_NAME, "shorter_brief": shorter,
                               "results": results, "pass_count": sum(x["verdict"] == "PASS" for x in results),
                               "matches": sum(x["matches"] for x in results)}, indent=2))
    print(f"Saved {out.name}: {len(results)} results", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", choices=["q4", "q5"])
    args = parser.parse_args()
    asyncio.run(run(args.question == "q4", 1 if args.question == "q4" else 5))
