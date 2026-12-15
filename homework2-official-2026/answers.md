# Tarea 2 vigente (2026): respuestas preparadas

Formulario: https://datatalks.club/courses/production-ai-agents-generative-media/02-multi-agent-media-workflows/homework

Estas son las **seis preguntas del formulario actual**. Difieren del archivo
`official-course/.../homework.md` disponible localmente.

| Pregunta | Respuesta | Evidencia |
|---|---:|---|
| Q1. Tool calls with an Endpoint | **3** | El replay sin GPU hizo `start_endpoint -> generate_image -> stop_endpoint`. Ver `q1_q2_replay_results.json`. No se ejecutó el Endpoint H100 de este ejercicio. |
| Q2. Images from a Job | **4** | En el replay sin GPU, el primer intento envió seis prompts y recibió `ModelRetry`; el segundo envió cuatro. Ver `q1_q2_replay_results.json`. No se ejecutó el Job H100 de este ejercicio. |
| Q3. Cost per image with a Job | **USD 0.03** (probable) | Sin el tiempo de un Job real no se puede medir. Con cuatro imágenes, USD 0.03 corresponde a unos 209 s de Job: `209/3600 × 2.07/4 ≈ 0.03`. La opción USD 0.003 implicaría solo 21 s; USD 0.10, casi 12 min. |
| Q4. Judging with a shorter brief | **2** | Medido: `PASS`, `RETRY`, `PASS` en las tres imágenes, usando `zai-org/GLM-5.3-Flash`. Ver `q4_results.json`. |
| Q5. Judge consistency | **15** | Medido: las 15 evaluaciones coincidieron con las etiquetas de referencia. Ver `q5_results.json`. |
| Q6. Reviews with one batch | **2** | Medido con el replay: se revisaron las dos imágenes del primer batch; una segunda generación fue rechazada. `card.clips` quedó en `None`, sin video. Ver `q6_results.json`. |

El código fuente consultado es el de los notebooks
[2.3](https://github.com/DataTalksClub/production-ai-agents-for-media-generation/blob/2f2c3b3726daef0df1cde12fb3c9c48f72163183/02-multi-agent-media-workflows/code/03-gpu-tools.ipynb)
y [2.4](https://github.com/DataTalksClub/production-ai-agents-for-media-generation/blob/2f2c3b3726daef0df1cde12fb3c9c48f72163183/02-multi-agent-media-workflows/code/04-judge-loop.ipynb).

El formulario mostraba el plazo **14 de diciembre de 2026 a las 20:59, hora de
Santiago**, ya vencido cuando se revisó. La sesión del usuario permitió el
envío y el sitio confirmó **“Submission recorded”** el 14 de diciembre de
2026 a las 22:59, hora de Santiago. Se enviaron las seis respuestas y el enlace
de GitHub. El campo opcional de Learning in Public quedó vacío.

