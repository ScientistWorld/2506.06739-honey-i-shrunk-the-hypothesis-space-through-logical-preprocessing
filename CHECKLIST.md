# Reproduction Checklist

## Briefing
- [x] `briefing/problem.md` (method-agnostic)
- [x] `briefing/evaluation.md` (method-agnostic)
- [x] `briefing/method.md`
- [x] `briefing/overview.md`

## Scoring
- [x] `scoring/reference.json`
- [x] Workspace validated via `python validate.py`
- [x] `scoring/scores.json`
- [x] `scoring/EXPERIMENTS.md`
- [x] `scoring/TARGETS.md`
- [x] `scoring/CONSTRAINTS.md`
- [x] `scoring/DIRECTION.md`

## Code
- [x] Evaluation code in `eval/`
- [x] Method implementation in `method/`
- [x] Baseline implementation in `baseline/`

## Scripts
- [x] `scripts/evaluate.sh`
- [x] `scripts/reproduce.sh`
- [x] `scripts/download.sh`
- [x] `scripts/baseline.sh`

## Environment
- [x] `environment/container.def` + `environment/setup.sh`

## Data
- [x] Dataset acquired in tracked `data/`
- [x] Pretrained models not needed

## Milestones
- [x] `method_runs` — executes end-to-end locally
- [x] `core_claim` — Popper-style ASP generation reduces candidate search while preserving accuracy
- [x] `core_claim_plus` — core claim reproduced on both finite benchmark tasks
- [x] `secondary_claims` — rule-family ablation shows all four families prune on the list task
- [ ] `majority`
- [ ] `near_complete`
- [ ] `full`
