# Project Omega: model registry

Every model, estimator or learner in the repo, with its status. A "model" here is anything fitted or learned from data, not a hand-written rule.
**A model never sits in the trade path on its own**; only the LIT and ATLAS rule sets trade, and their config changes go through the change protocol (see [PRODUCTION_BOUNDARIES.md](PRODUCTION_BOUNDARIES.md)).
A machine-readable registry (`research/registry/models.jsonl`, objective AI-030) and a checker are still to be built; until then this page is the registry.

## Status words
`in use` (feeds a report or display today), `research` (offline), `rejected`, `pre-registered`, `audit pending` (exists, effect on orders not yet proven to be none).

## Existing models and estimators

| Name | Kind | Code / data | Status | Notes |
|---|---|---|---|---|
| LIT rule set | hand-written rules, parameters fitted on 2026 Jan-Jun | `engine/lit.py`, `live_model.json` (28 config versions hashed in `tools/model_versions.json`), `live_model_lit.json` (18) | in use (trades) | change protocol only |
| ATLAS members | hand-written rules, fitted | `engine/second.py`, `second_model.json` | in use (trades) | change protocol only |
| Eval / funded Monte Carlo | day-block bootstrap with MFFU rules | `research/kit/mc.py`, `engine/eval_mc.py` | in use (reports, purchase planning) | iid day blocks; path dependency study is objective SIM-044 |
| Bayesian edge tracker | normal-inverse-gamma posterior of net R per trade, P(edge > 0) | `research/kit/bayes.py`, `research/lab/edge_post.json`, `tests/test_bayes_edge.py` | in use (display) | calibration check is objective AI-037 |
| Decay detector | SPRT / CUSUM on per-trade results, forward bands | `research/kit/decay.py`, `research/lab/decay.json` | in use (display) | no alarm yet for LIT (12-07) |
| Edge health chip | green/amber state per strategy | `tools/edge_health.py`, `tools/web_public/edge.json` | in use (display) | to be replaced by calibrated wording |
| Draw learner | learned draw-on-liquidity ranking | `engine/draw_learner.py`, `tools/train_draw_learner.py`, `data/draw_learner.json` | research / display | skill out of sample not yet measured (objective AI-073) |
| Intermarket regime brain | walk-forward next-session regime | `research/intermarket-2026-12-02/RESULT.md` | rejected | 52% vs always-rotation 56% |
| Context edge models | logistic P(win) filters, 12 rules | `research/edge-context-2026-12-02/` | rejected | Holm 1.0 on all |
| Quant ML lane | logistic, gradient boosting, vote, meta-labels | `research/handoff/2026-12-07/quant/ml.md` | rejected | 0 of 5 pass |
| Meta-labeling | skip-trade models | `tools/meta_label.py` | rejected on LIT and ATLAS (12-07) | revisit only with new features |
| Ideamill | idea generator | `tools/ideamill.py` | research | 56,160 ideas, 0 pass (11-24); fold into HELIX or retire (objective AI-058) |
| Market learner | weekly learning job | `engine/market_learn.py`, `tools/market_learn_weekly.py` | audit pending | does it predict anything? |
| LIT learners | learning from live LIT trades | `engine/lit_learn.py`, `engine/live_learning.py`, `data/lit_learning.json` | audit pending | must be shown to have no effect on orders |
| ZEUS review / learn | review modules | `engine/zeus_learn.py`, `engine/zeus_review.py` | audit pending | same |
| AI watch | alerts-only watcher (blocks OFF) | `engine/ai_watch.py` | in use (alerts) | precision to be measured |
| Brain / Market Brain | features and labels for display | `engine/brain.py`, `engine/brain_feed.py`, `engine/wsbrain.py`, `engine/mind.py` | in use (display) | pre-registered labels wait for data |
| Order-flow candidate scoring | nightly scoring of OF candidates, paper | `engine/of_cands.py`, `engine/of_grad.py` | pre-registered | quiet 9:25-16:10 ET |
| BLITZ graduation gate | paper graduation gates | `engine/blitz_grad.py` | hidden paper | retired as a pillar 12-07 |

## Model card (copy for every new model)

```
Name / id:
Purpose (one sentence, plain words):
Owner objective id (backlog):
Data (catalog rows, date range, sha256):
Features (feature store hash):
Labels and horizon:
Split and validation (purged walk-forward, embargo, folds):
Baselines it must beat (and the numbers):
Metrics OOF (with block-bootstrap CI): 
Calibration (Brier, ECE, reliability plot path):
Failure modes and out-of-distribution behaviour:
Where it runs (cloud / PC / display only) and what it can touch (must be: nothing that places orders):
Registry row (experiments.jsonl id) and report path:
Status: research | pre-registered | in use (display) | rejected
```
