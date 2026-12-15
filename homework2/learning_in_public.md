# Learning in Public post draft

Completed Module 2 of Production AI Agents for Generative Media. I built an
agent that turns a written Byte Brew brief into a short video ad: it plans a
keyframe, checks it against a rubric, regenerates if needed, and then makes a
video.

My deliberate bad keyframe had no cup. The vision judge returned `RETRY`, and
the replacement passed. In the normal run, the first generated keyframe passed:
10 model/tool steps and about USD 0.0446 marginal cost, with video generation
making up most of it.

The trace taught me that a clear rubric and a deterministic gate can prevent
an expensive video run from starting with an unsuitable image. The final video
still has a brief visual artifact (two cups at the start), which a keyframe
judge cannot detect. A final human review remains useful.

Code and trace:
https://github.com/tomatriz/padel-poster-generator-homework1/tree/main/homework2

@DataTalksClub @Nebius

Attach `final_video.mp4` to the post, then submit the post URL with the homework.
