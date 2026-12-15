# Byte Brew Media Agent — Homework 2

Submission project for Module 2 of DataTalks.Club's **Production AI Agents for
Generative Media**.

The agent turns the official Byte Brew brief into a short video ad through a
guarded loop:

1. plan an image prompt and a motion prompt;
2. generate a keyframe with Sana;
3. judge the keyframe against a versioned rubric;
4. regenerate on `RETRY`, stop on `WEAK`, or continue on `PASS`;
5. submit Wan2.2 image-to-video as a long-running tool;
6. check the output and write a complete JSONL trace.

## Architecture

This is a hybrid: the stage order, caps, budget gate, cache and runtime checks
are deterministic, while PydanticAI agents perform planning, typed tool calls
and visual judging. The video gate remains closed until the keyframe receives
`PASS`.

## Recovery fixture

[`fixture_keyframe.png`](fixture_keyframe.png) intentionally contains the
developer and laptop but no cup. Its expected verdict is `RETRY`.

The offline recovery run produced:

- attempt 1: `RETRY` because a required item is missing;
- attempt 2: `PASS` after regeneration;
- 21 trace events;
- 0 trace-contract problems.

The reviewed trace and metrics are under
[`evidence/offline-recovery`](evidence/offline-recovery). This is orchestration
evidence only. Its placeholder video, timings and USD 0 cost are not presented
as real GPU measurements. The actual live recovery is in
[`evidence/fixture-recovery`](evidence/fixture-recovery): the vision judge
returned `RETRY` on the fixture and `PASS` after Sana regenerated the image.

## Run offline

```powershell
uv sync
uv run python run_fake.py
uv run python check_trace.py evidence/offline-recovery/events.jsonl
```

## Run live

Create a local `.env` in this folder. Set `NEBIUS_API_KEY`, `SANA_BASE_URL`,
`SANA_TOKEN`, `SANA_ENDPOINT_ID`, `WAN22_I2V_BASE_URL`, `WAN22_I2V_TOKEN`, and
`WAN22_I2V_ENDPOINT_ID`. Set `BUCKET`, `S3_ENDPOINT_URL`, and standard S3 access
credentials only if you have configured Object Storage access. Never commit
credentials. Before running, set verified current rates:

```powershell
$env:SANA_GPU_USD_PER_H = "<verified rate>"
$env:WAN_GPU_USD_PER_H = "<verified rate>"
$env:LLM_INPUT_USD_PER_M = "<verified rate>"
$env:LLM_OUTPUT_USD_PER_M = "<verified rate>"
$env:JUDGE_INPUT_USD_PER_M = "<verified rate>"
$env:JUDGE_OUTPUT_USD_PER_M = "<verified rate>"
```

Run once with the fixture and once normally:

```powershell
uv run python run_live.py --fixture --budget-usd 2
uv run python run_live.py --budget-usd 2
```

Each live run asks for human approval immediately before video generation.
Stop or delete both endpoints immediately after the runs because a running
endpoint continues billing. When S3 credentials are unavailable, the video
remains local and must be uploaded to Object Storage separately.

## Live evidence and result

The [normal trace](events.jsonl), [final video](final_video.mp4), and
[answers](homework_answers.md) come from a completed Nebius run. It needed one
keyframe attempt and ten model/tool steps. The measured marginal cost was
USD 0.04456: USD 0.00085 planning, USD 0.00084 keyframe, USD 0.00157 judge,
and USD 0.04130 video. The video lasted 5.06 seconds at 832×480 and 16 fps.
The normal video has a brief two-cup visual artifact at the start; the human
review is recorded in `homework_answers.md`.

The two runs generated exactly two videos total. The fixture was a local image,
so it did not incur GPU generation cost. `prepare_evidence.py` copies reviewed
artifacts from ignored raw run folders into `evidence/` and rewrites local
asset paths to portable references. It also checks for credential strings.

The marginal cost uses the ready-endpoint assumption from the assignment;
endpoint startup and idle billing are separate. The Object Storage bucket was
created, but an S3 copy is not claimed in this trace because no S3 credentials
were configured.

