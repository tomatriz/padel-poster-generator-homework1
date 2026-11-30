"""Generate ten consistent padel posters in one GPU process.

This is the script form of the executed Colab notebook. The timings committed in
metrics.json are preserved evidence from the valid run; rerunning this file will
naturally produce different measurements.
"""

import csv
import json
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.font_manager as fm
import torch
from diffusers import AutoPipelineForText2Image
from PIL import Image, ImageDraw, ImageFont


RUN_T0 = time.perf_counter()
OUT = Path("padel_poster_generator_run")
ASSETS = OUT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

if not torch.cuda.is_available():
    raise RuntimeError("A CUDA GPU is required")

DEVICE_NAME = torch.cuda.get_device_name(0)
STARTUP_SECONDS = time.perf_counter() - RUN_T0
MODEL_ID = "stabilityai/sd-turbo"

load_t0 = time.perf_counter()
pipe = AutoPipelineForText2Image.from_pretrained(
    MODEL_ID,
    torch_dtype=torch.float16,
    use_safetensors=True,
).to("cuda")
torch.cuda.synchronize()
MODEL_LOAD_SECONDS = time.perf_counter() - load_t0

BASE_STYLE = (
    "cinematic sports advertising photo, glass padel court at night, deep navy, "
    "cyan and neon lime rim light, realistic athletes, dynamic motion, clean composition, "
    "high contrast, premium editorial campaign, no text, no logo, no watermark"
)

CONCEPTS = [
    ("NIGHT OPEN", "TORNEO AMATEUR · 21:00", "player jumping for a powerful overhead smash, ball visible"),
    ("VOLLEY LAB", "CLÍNICA TÉCNICA · 19:30", "player executing a precise forehand volley near the net"),
    ("BANDEJA MASTERCLASS", "ENTRENAMIENTO AVANZADO · 20:00", "player performing a controlled bandeja overhead shot"),
    ("FIRST MATCH", "CLASE PARA PRINCIPIANTES · 18:00", "two friendly adult players learning together"),
    ("MIXED DUO CUP", "TORNEO MIXTO · SÁBADO", "woman and man doubles team celebrating a point"),
    ("AMERICANO 6A", "FORMATO ROTATIVO · VIERNES", "four players in an intense doubles rally"),
    ("OPEN 5A", "COMPETENCIA CLUB · DOMINGO", "player sprinting toward the glass wall to return the ball"),
    ("BOOK YOUR COURT", "RESERVAS ABIERTAS · TODO EL DÍA", "empty premium padel court, rackets and ball in foreground"),
    ("WEEKEND CAMP", "DOS DÍAS DE PÁDEL · CUPO LIMITADO", "small group of athletes training with a coach"),
    ("COACH SESSION", "ENTRENAMIENTO PERSONALIZADO · 1:1", "coach guiding one athlete with racket"),
]

FONT_BOLD = fm.findfont(fm.FontProperties(family="DejaVu Sans", weight="bold"))
FONT_REG = fm.findfont(fm.FontProperties(family="DejaVu Sans"))


def fitted_font(text: str, max_width: int, start: int = 78) -> ImageFont.FreeTypeFont:
    for size in range(start, 32, -2):
        font = ImageFont.truetype(FONT_BOLD, size)
        if font.getbbox(text)[2] <= max_width:
            return font
    return ImageFont.truetype(FONT_BOLD, 32)


def make_poster(base: Image.Image, title: str, detail: str, number: int) -> Image.Image:
    width, height = 1080, 1350
    navy, cyan, lime = (5, 12, 28), (50, 225, 255), (190, 255, 70)
    canvas = Image.new("RGB", (width, height), navy)
    canvas.paste(base.resize((1080, 1080), Image.Resampling.LANCZOS), (0, 135))
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.rectangle((0, 0, width, 150), fill=navy + (255,))
    draw.rectangle((0, 1150, width, height), fill=navy + (255,))
    draw.rectangle((0, 142, width, 150), fill=cyan + (255,))
    draw.rectangle((0, 1150, width, 1158), fill=lime + (255,))
    draw.rectangle((0, 865, width, 1150), fill=navy + (210,))
    draw.text((54, 32), "PÁDEL PULSE", font=ImageFont.truetype(FONT_BOLD, 42), fill=cyan)
    draw.text((970, 42), f"{number:02d}", font=ImageFont.truetype(FONT_BOLD, 42), fill=lime)
    draw.text((54, 900), title, font=fitted_font(title, 972), fill=(255, 255, 255))
    draw.text((58, 1010), detail, font=ImageFont.truetype(FONT_REG, 30), fill=lime)
    draw.text((54, 1210), "ENERGY · COMMUNITY · PADEL", font=ImageFont.truetype(FONT_BOLD, 28), fill=cyan)
    return canvas


times = []
rows = []
prompts = []

for index, (title, detail, subject) in enumerate(CONCEPTS, start=1):
    prompt = f"{BASE_STYLE}, {subject}"
    generator = torch.Generator(device="cuda").manual_seed(20261129 + index)
    t0 = time.perf_counter()
    image = pipe(
        prompt,
        num_inference_steps=4,
        guidance_scale=0.0,
        height=768,
        width=768,
        generator=generator,
    ).images[0]
    torch.cuda.synchronize()
    elapsed = time.perf_counter() - t0
    poster = make_poster(image, title, detail, index)
    filename = f"{index:02d}_{title.lower().replace(' ', '_')}.png"
    poster.save(ASSETS / filename)
    times.append(elapsed)
    rows.append({"asset_index": index, "asset_name": title, "generation_seconds": elapsed})
    prompts.append({"asset_index": index, "seed": 20261129 + index, "prompt": prompt})
    print(f"ASSET {index:02d}/10 | {elapsed:.3f}s | {filename}")

median_seconds = statistics.median(times)
metrics = {
    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    "gpu": DEVICE_NAME,
    "model": MODEL_ID,
    "assets_generated": len(times),
    "startup_seconds": STARTUP_SECONDS,
    "model_load_seconds": MODEL_LOAD_SECONDS,
    "median_generation_seconds": median_seconds,
    "generation_seconds_all": times,
}

(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
(OUT / "prompts.json").write_text(json.dumps(prompts, indent=2, ensure_ascii=False), encoding="utf-8")
with (OUT / "metrics.csv").open("w", newline="", encoding="utf-8") as handle:
    writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print(json.dumps(metrics, indent=2))

