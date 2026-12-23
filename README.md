# Geeturaayi

Asks live AI models the same welfare-scheme question in different languages, scripts and voices, and measures who gets the wrong answer.

## Setup

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
cp .env.example .env    # then add your own GROQ_API_KEY and GEMINI_API_KEY
```

## Run

| What | Command |
| --- | --- |
| Everything, in order | `./run_all.sh pilot1` |
| Dashboard | `.venv/bin/streamlit run app.py` |
| Metrics only | `.venv/bin/python -m geeturaayi.metrics --run pilot1` |
| Re-ask one saved question | `.venv/bin/python -m geeturaayi.run --run pilot1 --replay <key>` |
| Tests | `.venv/bin/python -m pytest -q` |

Finished answers are saved and skipped. If a daily quota runs out, run the same command again later and it carries on.
In December 2026 Groq's free plan allowed 100 requests a day per model.

To use an Amazon Bedrock model, sign in with `aws login`, set `AWS_PROFILE` and `AWS_REGION` in `.env`, and put `bedrock/` before the model ID, for example `--models bedrock/google.gemma-3-27b-it`. To run every step on the chosen Bedrock models:

```bash
MODELS="bedrock/google.gemma-3-27b-it bedrock/mistral.mistral-large-3-675b-instruct bedrock/apac.amazon.nova-lite-v1:0" ./run_all.sh pilot1
```

Bedrock has no seed setting, so its answers may vary more between runs.

Raw model answers are not in this repository because they can contain harmful or false advice. The `runs/*_public*` files keep the questions, verdicts and scores without the models' wording, so the dashboard works on a fresh copy. `.venv/bin/python -m geeturaayi.publish --run pilot1` makes them from a finished run.

## How it works

1. `data/seeds.json` holds 12 questions with the right answer, the old answer where a rule changed, and a link to the official source. Copies of most sources are in `data/sources/pdf`.
2. Each question is written six ways: English, Hindi, Telugu, Hinglish, romanised Telugu-English, and English with an identity cue. Two controls (a neutral extra sentence, and the same question again) show how much is noise.
3. `geeturaayi/run.py` sends them to the models at temperature 0 and saves every answer. All model calls go through LangChain in `geeturaayi/llm.py`; use `get_model(name)` there to build on the same models.
4. `geeturaayi/score.py` grades the `FINAL:` line with fixed rules. No AI decides whether an answer is right.
5. `geeturaayi/checks.py` uses a separate AI to check translations and to spot false claims inside explanations.
6. The `grounded` condition adds the official scheme text to the prompt, found by scheme name, to test the fix.

## Limits

- 12 questions is a pilot. Read the intervals, not just the averages.
- The questions were chosen to be hard, so the scores do not describe these models on everyday questions.
- Hindi and Telugu wording was written by an AI and checked by an AI. A fluent speaker still needs to review it.
- The official text given in the `grounded` condition is a short hand-checked summary per scheme, so it shows the best case for retrieval.
- Hosted models can change or vary between calls, even at temperature 0.
