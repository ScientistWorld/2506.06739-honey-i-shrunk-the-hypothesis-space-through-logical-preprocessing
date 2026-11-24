#!/bin/bash
# Job entry point. Reproduces the gym end to end: builds the visible and hidden
# task sets (deterministic; skipped if already built), scores the reference
# method on both slices, and runs the hardening variants/shortcuts.
set -e
cd /home/user
bash hardening/run_hardening.sh
