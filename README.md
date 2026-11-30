# Padel Poster Generator — Homework 1

Homework 1 for the DataTalks.Club **Production AI Agents for Generative Media** course.

## Creative idea

Padel Poster Generator creates a coordinated set of ten promotional posters for a fictional padel club. Each asset advertises a different event or service while keeping the same premium sports identity: deep navy, cyan and neon-lime lighting, a fixed vertical layout, and the **PÁDEL PULSE** label.

## Valid GPU run

The final run generated all ten assets sequentially in one notebook execution with:

- one process startup;
- one model load;
- one `stabilityai/sd-turbo` pipeline kept in GPU memory;
- ten image generations with fixed seeds;
- no restart or model reload between assets.

The first exploratory attempt stopped because a font path had changed and is not included in the measurements. The metrics below come only from the subsequent clean, complete run.

| Field | Measured value |
|---|---:|
| Execution environment | Google Colab |
| GPU | NVIDIA Tesla T4 |
| Model | `stabilityai/sd-turbo` |
| Modality | Image |
| Assets | 10 |
| Startup | 0.001228 s |
| Model load | 13.908326 s |
| Median generation | 0.556692 s |
| Actual incremental cash charge | $0.00 |

The saved notebook contains the code, console output for assets 01–10, the exact timing list, and all ten rendered posters embedded in the output.

**Run evidence:** [open the saved Colab notebook](https://colab.research.google.com/drive/1Dq2j5PYVKUfWKXAINajOl2lNw348URGv)

## Per-asset generation times

| Asset | Time (s) |
|---|---:|
| 01 — Night Open | 0.641296 |
| 02 — Volley Lab | 0.549051 |
| 03 — Bandeja Masterclass | 0.557301 |
| 04 — First Match | 0.555282 |
| 05 — Mixed Duo Cup | 0.557898 |
| 06 — Americano 6A | 0.549965 |
| 07 — Open 5A | 0.564777 |
| 08 — Book Your Court | 0.555989 |
| 09 — Weekend Camp | 0.556083 |
| 10 — Coach Session | 0.598444 |

## Cost projection for 1,000 assets

The Colab run incurred no incremental cash charge. To answer the course question consistently with the module, the paid production estimate uses the comparable **Nebius L40S preemptible rate of $0.75/hour** listed in the [official module pricing table](https://github.com/DataTalksClub/production-ai-agents-for-media-generation/tree/main/01-consistent-media-generation-on-serverless-gpus), checked on 2026-11-29.

```text
cost_per_asset = ((startup + model_load + N × median_generation) / 3600 × hourly_rate) / N
cost_per_asset = ((0.001228 + 13.908326 + 1000 × 0.556692) / 3600 × 0.75) / 1000
cost_per_asset = $0.00011888
```

This is a comparable paid-GPU estimate, not a fabricated invoice or a claim that an L40S was used for the measured run.

## Files

- `padel_poster_generator_homework1.ipynb` — executed notebook with embedded outputs and ten posters.
- `generate_posters.py` — reproducible script version of the valid run.
- `metrics.json` and `metrics.csv` — exact measurements from the valid run.
- `requirements.txt` — minimal Python dependencies.

## Homework form answers

1. **Creative idea:** Padel Poster Generator creates ten visually consistent promotional posters for padel tournaments, classes and court bookings.
2. **Model:** `stabilityai/sd-turbo`
3. **Modality:** Image
4. **Method:** DevLab (interactive hosted GPU notebook; own GPU environment accepted by the course)
5. **GPU:** Other — NVIDIA Tesla T4
6. **Median generation time:** `0.556692` seconds
7. **Projected cost per asset at N=1000:** `$0.00011888`

