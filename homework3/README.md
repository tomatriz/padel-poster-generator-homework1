# DataTalksClub Homework 3 — Factory Scale Challenge

Corrida real de 200 invitaciones infantiles de Padel Pulse Junior en Nebius Serverless Jobs spot. Cada registro produjo una ilustración Sana y una tarjeta personalizada. También se generaron voz Kokoro y una muestra de vídeo Wan. `prepare.py` divide el CSV público del curso en diez shards; `worker.py` guarda checkpoints por etapa en Object Storage.

## Resultados

| Métrica | Valor |
|---|---:|
| Registros completados | 200/200 |
| Ilustraciones que pasaron controles técnicos | 200 |
| Jobs spot simultáneos máximos | 8 |
| Tiempo desde primer envío hasta cierre | 35.84 min |
| Costo estimado, incluida recuperación | USD 4.50 |
| Ilustraciones guardadas que se volvieron a generar | 0 |

Se crearon 10 Jobs originales de 20 registros. La cuota spot permitía ocho VMs simultáneas. Se canceló `hw3-padel-09` y se ejecutó `hw3-padel-09-resume` con el mismo shard y `run_id`. Sus logs registran 20 imágenes creadas en el Job original y 0 en la reanudación. Los diez resúmenes finales registran 20/20 aprobaciones técnicas cada uno.

La validación técnica decodifica los archivos, comprueba que no estén vacíos y verifica hashes. **No se ejecutó una revisión semántica con `review_picture` de Token Factory**. La factura de Nebius tenía retraso al entregar. El costo es una estimación basada en el precio spot observado de USD 2.137 por GPU H100/hora, la duración de los Jobs, el Job cancelado y almacenamiento.

Los identificadores, tiempos y respuestas están en `summary.json`. El bucket de resultados es privado. El límite autorizado por el usuario fue USD 45 para piloto y corrida.

