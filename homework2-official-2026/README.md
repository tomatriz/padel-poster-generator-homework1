# Homework 2: official 2026 questions

This folder answers the six questions shown on the current DataTalks.Club
Module 2 homework form. See [answers.md](answers.md) for the selections and
their evidence.

The three scripts reproduce the course exercises without starting a GPU:

- `replay_q1_q2.py` checks the agent's tool-call sequence and the four-prompt
  limit with simulated GPU tools.
- `judge_questions.py` sends the three local course fixtures to Nebius Token
  Factory with the exact model named in the course notebook. Q4 uses the shorter
  brief once per image; Q5 uses the full brief five times per image.
- `replay_q6.py` runs the one-batch review loop with the course's recorded
  keyframe batches. It makes no video.

The four JSON files hold the observed results. Q3's USD 0.03 selection is an
**estimate**, since the actual H100 Job was not run. No API key or Endpoint
token is included. The separate [`homework2` folder](../homework2) contains a
Byte Brew media-agent project based on an earlier local homework document;
it is not the six-question 2026 form.
