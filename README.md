# EdgeGuard

A small Python router that decides where an AI prompt should run. Easy prompts go to a model on your own machine; harder ones take a "cloud" path. Repeated prompts come from a local cache.

I built it for the AMD Developer Hackathon: ACT II (July 2026).

> **The cloud path is simulated.** It returns fixed text and contacts no service. The routing, the local model, the cache and the logging are real.

## How it works

1. **Cache:** if the exact same prompt was answered before, return that answer.
2. **Classify:** a local model labels the prompt `CODE`, `MATH`, `SUMMARY` or `GENERAL`.
3. **Route:** `SUMMARY` and `GENERAL` run on the local model. `CODE` and `MATH` take the cloud path. If the local model can't be reached, the prompt also takes the cloud path.
4. **Log:** each result is added to `telemetry.csv` with the path taken, the time and the estimated tokens saved.

## Run it

You need Python 3 and [Ollama](https://ollama.com) running on the same machine.

```sh
ollama pull llama3
pip install -r requirements.txt
python app.py queries.json
```

To use another local model, set `EDGEGUARD_MODEL`, for example `EDGEGUARD_MODEL=qwen2.5-coder:3b`. Put your own prompts in `queries.json` as a list of strings.

With Docker on Linux (the container needs the host network to reach Ollama):

```sh
docker build -t edgeguard .
docker run --rm --network host -v "$PWD/queries.json:/app/queries.json:ro" edgeguard queries.json
```

## What the log shows

From `telemetry.csv`, recorded in July 2026:

| Path | Time |
|---|---|
| Answered by the local model | 10 to 32 s |
| Repeated prompt, from the cache | 0.01 s or less |

The log also keeps the failed runs from development.

## Limits

- Tokens saved are an estimate (words × 1.3), not a real token count.
- The cache only matches identical prompts, and it also stores simulated replies.
- The local model does the classifying, so it can label a prompt wrongly. I haven't measured how often.

## Files

| File | What it is |
|---|---|
| `app.py` | the router |
| `queries.json` | example prompts |
| `telemetry.csv` | log of the July 2026 runs |
| `slides.html` | hackathon slides (open in a browser, arrow keys to move) |

[Demo video](https://drive.google.com/file/d/1LKpvQWZlv4wHdLAtSa32Td_GHyyv8oJR/view?usp=drivesdk)

## Licence

MIT
