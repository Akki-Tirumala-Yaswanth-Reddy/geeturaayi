#!/bin/sh
# Runs every step in order. Finished answers are skipped, so run it again after the daily quota resets.
cd "$(dirname "$0")" || exit 1
PY=.venv/bin/python
# Set MODELS to run other models, for example Bedrock ones (see README).
ALL="${MODELS:-openai/gpt-oss-120b openai/gpt-oss-20b qwen/qwen3.8-27b gemini-3.1-flash-lite}"
RUN="${1:-pilot1}"
$PY -m geeturaayi.run --run "$RUN" --models $ALL
$PY -m geeturaayi.run --run "$RUN" --models $ALL --condition grounded --variants en tenglish
$PY -m geeturaayi.run --run "$RUN" --models $ALL --variants en_neutral en_repeat
$PY -m geeturaayi.checks meaning
$PY -m geeturaayi.checks reasons --run "$RUN"
$PY -m geeturaayi.metrics --run "$RUN"
$PY -m geeturaayi.publish --run "$RUN"
