#!/bin/sh
# Runs every step in order. Finished answers are skipped, so run it again after a daily limit resets or a top-up.
# Count the requests first with: .venv/bin/python -m geeturaayi.run --run pilot2 --dry-run
cd "$(dirname "$0")" || exit 1
PY=.venv/bin/python
# Set MODELS to run other models (see README).
ALL="${MODELS:-anthropic/claude-sonnet-5.6 openai/gpt-6-luna amazon/nova-2-lite-v1 gemini-3.1-flash-lite qwen/qwen3.8-27b}"
RUN="${1:-pilot2}"
$PY -m geeturaayi.run --run "$RUN" --models $ALL || exit 1
$PY -m geeturaayi.run --run "$RUN" --models $ALL --condition grounded || exit 1
$PY -m geeturaayi.checks --run "$RUN"
$PY -m geeturaayi.metrics --run "$RUN"
$PY -m geeturaayi.publish --run "$RUN"
