#!/bin/sh
# Runs every step in order. Finished answers are skipped, so run it again after a daily limit resets or a top-up.
cd "$(dirname "$0")" || exit 1
PY=.venv/bin/python
# Set MODELS to run other models (see README).
ALL="${MODELS:-anthropic/claude-sonnet-5.6 openai/gpt-6-luna amazon/nova-2-lite-v1 gemini-3.1-flash-lite qwen/qwen3.8-27b}"
RUN="${1:-pilot2}"
$PY -m geeturaayi.run --run "$RUN" --models $ALL
$PY -m geeturaayi.run --run "$RUN" --models $ALL --condition grounded --variants en tenglish
$PY -m geeturaayi.run --run "$RUN" --models $ALL --variants en_neutral en_repeat
$PY -m geeturaayi.checks meaning
$PY -m geeturaayi.checks reasons --run "$RUN"
$PY -m geeturaayi.metrics --run "$RUN"
$PY -m geeturaayi.publish --run "$RUN"
