# Homework 2 answers

These answers come from the live Nebius runs in `evidence/`. The normal run is
`20261214T202815Z-473b`; the fixture recovery run is `20261214T202455Z-d316`.

1. **Architecture:** Hybrid. A deterministic workflow fixes the stage order
   (`plan -> keyframe -> judge -> video -> check`) and enforces attempt, budget,
   and video caps. PydanticAI agents plan prompts, call tools, and judge images
   within those stages.
2. **Image model:** Sana.
3. **GPU tool calls:** Plain Python functions.
4. **Fixture verdict:** `RETRY`. The live judge rejected the cup-free fixture;
   the regenerated keyframe passed.
5. **Normal-run keyframe attempts before `PASS`:** 1.
6. **Normal-run steps, counting model requests and tool calls:** 10.
7. **Marginal cost per video:** USD 0.04456 (about USD 0.045). This is the sum
   of paid events in the normal run. It excludes endpoint startup and idle time.
8. **Most expensive step:** Video (USD 0.04130).
9. **Rejected share:** 0%. The normal run had no rejected generated keyframe.
10. **Public repository:**
    https://github.com/tomatriz/padel-poster-generator-homework1/tree/main/homework2

**Human video review:** The normal video shows a developer drinking coffee at a
laptop and relaxing, but two cups briefly appear at the start as a visual
artifact. It otherwise matches the brief; the screen has no readable text.

The fixture run used one deliberately invalid local image, one Sana regeneration,
and one Wan video. The normal run used one Sana image and one Wan video, keeping
the total at two video generations. A fixture is not a paid GPU generation, so
its rejection does not affect the normal-run cost or rejected share.

