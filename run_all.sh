#!/bin/sh
# Runs every step in order. Finished answers are skipped, so run it again after a top-up if the credit runs out.
cd "$(dirname "$0")" || exit 1
PY=.venv/bin/python
# Set MODELS to run other AICredits models (see README).
ALL="${MODELS:-google/gemma-3-27b-it mistralai/mistral-large-2512 amazon/nova-lite-v1}"
RUN="${1:-pilot2}"
$PY -m geeturaayi.run --run "$RUN" --models $ALL
$PY -m geeturaayi.run --run "$RUN" --models $ALL --condition grounded --variants en tenglish
$PY -m geeturaayi.run --run "$RUN" --models $ALL --variants en_neutral en_repeat
$PY -m geeturaayi.checks meaning
$PY -m geeturaayi.checks reasons --run "$RUN"
$PY -m geeturaayi.metrics --run "$RUN"
$PY -m geeturaayi.publish --run "$RUN"
