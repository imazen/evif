# Trade search aimed at the round-3 candidates, 2026-11-01

A DE search (`evif trade`, `kinds = ["de"]`, no ladders or byte-matched budgets) over the same gauntlet partition as
[trade-gauntlet-2026-10-30.md](trade-gauntlet-2026-10-30.md): 173 sources, 1,691 views, 2,755 jobs (large views split into
family parts exactly as the grid split them). It measures (b), DE finds per 1,000 encodes, for two new target judges,
`zensim-f3` and `zensim-f3-codec`, which the 10-30 grid could not, since (b) needs a search aimed at each target. Their
figures are in the zensim research record (zensimx `benchmarks/gauntlet_features_2026-10-31.md`).

## Pinned to the grid

- Binary `b7d6d89c` (built from `bbf16802`), executor `evif_trade_exec.py` `9a387656`, worker image
  `zenfleet-worker:evif-trade-20261031-f3` = the grid's `evif-trade-20261030-r4` plus the two new model files.
- Templates: the grid's `template-gauntlet-r3.json` with `kinds = ["de"]`, `budgets = []` and the targets changed. Seeds are
  keyed on `source:family:target`, so each target's samples do not depend on which other targets run.
- Declared with `declare_evif_trade.py` (`--split 200000:3 --split 450000:5 --mem-bytes-per-pixel 1024`), the same
  `zenfleet-ctl` build that reproduces the grid manifest; manifest `7e1a0658`, run `evif-f3-search-20261031`, lease claims.

## Control: the grid reproduces

On 90 views chosen by hash (`sha256("f3search-control:" + view) mod 20 == 0`; 134 jobs, 15 of them views of 64 px or less,
71 sources), E and ECodec ran as targets again beside the new ones. `tools/trade-checks/compare_control.py` compared, field
by field (encoded SHA-256, bytes, margins, find flags, parameters, sample vector, every shared score and gain):

| rows | rerun | identical to the grid |
|---|---|---|
| honest baseline encodes, all views | 124,593 | 124,593 |
| E and ECodec DE and random samples, control views | 28,800 | 28,800 |

So the grid's (b) for E, ECodec and the round-1 candidates stands as published, and the new targets' rows join it without
re-running them: `compare_control.py` writes the grid's ledgers plus the new targets' DE rows only, and `trade_gate.py` and
`evif trade-bootstrap` (binary `b7d6d89c`, 10,000 draws, seed 20261030) ran over that unchanged. Every value in the grid's
published `TALLIES.json` comes out identical (149,472 values), for example (b) above 64 px E 461.6 and ECodec 446.0
(-15.7 [-27.9, -3.6]).

## Run

2,755 of 2,755 jobs done on one worker (i270, 20 cores; container start 05:56:49Z, drained 08:36:26Z); 694,513 ledger rows: 124,593 baseline, 541,120
new-target DE and random samples, 28,800 control samples. Gate outputs: `TALLIES.json` `6e45fada`, `BOOTSTRAP.json`
`964c3e7b`, `CONTROL_COMPARE.json` `96d3cb8f`, `ASSEMBLY.json` `56565f67`.

## Where the data is

NAS array disk 1, `output/evif/f3-search-2026-10-31/`: `cas/` (the run's content-addressed store), `assembled/` (per-job
ledgers and receipts), `ledger/` (the zenfleet ledger), `gate-f3search/`, `CONTROL_COMPARE.json`, `LEDGERS.sha256`, and the
specs and model files under `specs/` and `models/` (`models/SHA256SUMS`).

Checked 2026-11-01: `verify_cas.py` over the tower store, 2,755 of 2,755 jobs ok (31,497 objects, 639,340 pack members,
84,161,981,567 bytes, 0 problems); the per-job ledgers re-hash against `LEDGERS.sha256`. The worker's copy was moved there
(every size and a 40-file SHA-256 sample compared first) and deleted.
