"""No-GPU replay of the live homework's Q1/Q2 tool protocol."""

from __future__ import annotations

import asyncio
import json
from typing import Literal

from pydantic_ai import Agent, ModelRetry, UsageLimits
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from judge_questions import MODEL_NAME, load_key


IDEA = (
    "Leo's birthday card. Leo, 9, wished for a red bicycle. Show the bicycle with a big bow "
    "on its handlebars, on a green lawn on a sunny morning, with balloons tied to a fence "
    "behind it, in a whimsical children's-book style. "
    "No people, no faces, no text, no logos."
)


def model() -> OpenAIChatModel:
    return OpenAIChatModel(
        model_name=MODEL_NAME,
        provider=OpenAIProvider(base_url="https://api.tokenfactory.nebius.com/v1/", api_key=load_key()),
    )


async def q1() -> dict:
    calls = []
    running = False

    def start_endpoint(model: Literal["sana"]) -> str:
        nonlocal running
        calls.append("start_endpoint")
        running = True
        return f"The {model} endpoint is ready"

    def stop_endpoint(model: Literal["sana"]) -> str:
        nonlocal running
        calls.append("stop_endpoint")
        running = False
        return f"The {model} endpoint is stopped"

    def generate_image(prompt: str) -> str:
        calls.append("generate_image")
        if not running:
            raise ModelRetry("The sana endpoint isn't running. Call start_endpoint('sana') first.")
        return "out/leo-keyframe.png"

    instructions = """You make the keyframe for an animated Christmas card, based on the idea the user gives you.

You run the image model on a GPU endpoint. It costs money while it runs.
Start the sana endpoint, generate the image and stop the endpoint
as soon as you have it.

Answer with the path of the keyframe."""
    agent = Agent(name="media_agent", model=model(), tools=[start_endpoint, stop_endpoint, generate_image],
                  instructions=instructions)
    result = await agent.run(IDEA, usage_limits=UsageLimits(request_limit=15))
    return {"calls": calls, "tool_call_count": len(calls), "endpoint_running": running,
            "output": str(result.output)}


async def q2() -> dict:
    calls = []
    options = []
    MAX_OPTIONS = 4

    def generate_keyframe_options(prompts: list[str]) -> list[str]:
        calls.append(len(prompts))
        if not 1 <= len(prompts) <= MAX_OPTIONS:
            raise ModelRetry(f"Send between 1 and {MAX_OPTIONS} prompts.")
        paths = [f"out/jobs/image-{i}.png" for i in range(len(prompts))]
        options.extend(paths)
        return paths

    instructions = """You make keyframe options for an animated Christmas card, based on the idea the user gives you.

Write 6 different prompts for the idea and generate them with one call to
generate_keyframe_options. The call runs a GPU Job that takes several minutes
and costs money: call it only once.

Answer with the paths it returned."""
    agent = Agent(name="job_agent", model=model(), tools=[generate_keyframe_options],
                  output_type=list[str], instructions=instructions)
    result = await agent.run(IDEA, usage_limits=UsageLimits(request_limit=15))
    return {"prompt_counts_per_call": calls, "images": len(options), "output": result.output}


async def main() -> None:
    data = {"q1": await q1(), "q2": await q2()}
    from pathlib import Path
    Path(__file__).with_name("q1_q2_replay_results.json").write_text(json.dumps(data, indent=2))
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
