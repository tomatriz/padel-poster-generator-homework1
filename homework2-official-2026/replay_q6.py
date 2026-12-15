"""Reproduce the one-batch replay for the live 2026 Homework 2 Q6."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from pathlib import Path

from pydantic_ai import Agent, BinaryContent, ModelRetry, RunContext, UsageLimits
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from judge_questions import CASES, MODEL_NAME, Review, judge_agent, load_key


KEYFRAME_BATCHES = [
    ["2b_gift_under_stars.webp", "h100_k01_illustration.png"],
    ["02-first-image.png"],
]
CLIP = "h100_k01_clip.mp4"
BRIEF = """Idea: Emma's Christmas card. Emma, 7, wished for a telescope: the telescope on snow under
a starry night sky, with a small decorated Christmas tree and wrapped presents,
in a whimsical children's-book style

Must show: the telescope, snow on the ground, the night sky with stars
Must not show: people or faces, readable text or letters, logos or brand names"""


@dataclass
class Card:
    max_options: int = 4
    max_batches: int = 1
    batches: dict[tuple, list[str]] = field(default_factory=dict)
    reviews: dict[str, Review] = field(default_factory=dict)
    clips: list[str] | None = None
    tool_calls: list[str] = field(default_factory=list)

    def options(self) -> list[str]:
        return [name for batch in self.batches.values() for name in batch]


def generate_keyframe_options(ctx: RunContext[Card], prompts: list[str]) -> list[str] | str:
    card = ctx.deps
    card.tool_calls.append("generate_keyframe_options")
    if not 1 <= len(prompts) <= card.max_options:
        raise ModelRetry(f"Send between 1 and {card.max_options} prompts.")
    key = tuple(prompts)
    if key in card.batches:
        return card.batches[key]
    if len(card.batches) >= card.max_batches:
        return "Stop: no keyframe batches left. Make the video from a keyframe that got PASS, or tell the user none did."
    card.batches[key] = KEYFRAME_BATCHES[len(card.batches) % len(KEYFRAME_BATCHES)]
    return card.batches[key]


IMAGE_JUDGE = judge_agent(False)


async def review_image(ctx: RunContext[Card], image: str) -> Review:
    card = ctx.deps
    card.tool_calls.append("review_image")
    if image not in card.options():
        raise ModelRetry("Pass one of the file names generate_keyframe_options returned.")
    if image not in card.reviews:
        path = CASES[image][0]
        content = BinaryContent(data=path.read_bytes(), media_type=f"image/{path.suffix[1:]}")
        card.reviews[image] = (await IMAGE_JUDGE.run(["Review this image.", content], usage=ctx.usage)).output
    return card.reviews[image]


def gate(card: Card, keyframe: str) -> str | None:
    if card.clips is not None:
        return "This card already has its video. Tell the user its name and stop."
    if keyframe not in card.options():
        return f"{keyframe} isn't one of this card's keyframe options."
    review = card.reviews.get(keyframe)
    if review is None:
        return f"{keyframe} hasn't been reviewed. Check it with review_image first."
    if review.verdict != "PASS":
        return f"{keyframe} got RETRY: {'; '.join(review.problems)}. Fix for the prompt: {review.fix}"
    return None


def generate_video(ctx: RunContext[Card], prompt: str, keyframe: str) -> str:
    card = ctx.deps
    card.tool_calls.append("generate_video")
    refusal = gate(card, keyframe)
    if refusal:
        raise ModelRetry(refusal)
    card.clips = [CLIP]
    return CLIP


INSTRUCTIONS = """You make an animated Christmas card from the brief the user gives you.

1. Write 4 different prompts for the keyframe and generate them with one call
   to generate_keyframe_options.
2. Check every option with review_image.
3. If no option got PASS, call generate_keyframe_options once more, with prompts
   changed by the reviews' fix, and check the new options with review_image.
4. If an option got PASS, call generate_video once, with that keyframe and a prompt
   that says what moves: a slow camera drift, softly falling snow, twinkling lights.
   No people, no faces, no text.
5. Tell the user the clip's name and which keyframe passed. Nobody reviewed the clip
   itself, so don't say the clip is good.
6. If no option got PASS, tell the user why there is no video."""


async def main() -> None:
    model = OpenAIChatModel(
        model_name=MODEL_NAME,
        provider=OpenAIProvider(base_url="https://api.tokenfactory.nebius.com/v1/", api_key=load_key()),
    )
    agent = Agent(
        name="media_agent", model=model, deps_type=Card,
        tools=[generate_keyframe_options, review_image, generate_video],
        instructions=INSTRUCTIONS,
    )
    card = Card(max_batches=1)
    result = await agent.run(BRIEF, deps=card, usage_limits=UsageLimits(request_limit=20))
    summary = {
        "reviews": {name: review.verdict for name, review in card.reviews.items()},
        "review_count": len(card.reviews),
        "batches": len(card.batches),
        "clips": card.clips,
        "tool_calls": card.tool_calls,
        "output": str(result.output),
    }
    Path(__file__).with_name("q6_results.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
