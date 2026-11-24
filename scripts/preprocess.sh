#!/bin/bash
# The method's interface to the evaluator.
#
#   bash scripts/preprocess.sh <domain.json> <claims.json>
#
# <domain.json> holds one domain's background knowledge and language bias
# (no examples). The script must write <claims.json>: {"claims": [...]} in the
# claim vocabulary documented in briefing/evaluation.md. The evaluator runs it
# from the workspace root, once per domain, with a 60 s wall-clock cap.
set -e
cd /home/user
PY=$(command -v python || command -v python3)
"$PY" -m method.preprocess "$1" "$2"
