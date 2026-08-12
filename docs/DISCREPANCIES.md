# DISCREPANCIES.md

## D8 — Per-configuration analysis is n = 60, not 200 — **CLOSED in repo docs; paper/thesis unchecked**

The canonical per-configuration results file
(`1ileCFDL5XdnLty2iciSf-vCe4530gQ0I`) contains **60 data rows: 30 `test` + 30 `val`**, and no
`train` rows.

Any statement that a per-configuration analysis — including the error/motion-magnitude
correlation (Pearson 0.484, Kendall τ-b 0.357) — spans all **200** configurations is wrong.
The correlation is computed over **n = 60**, or **n = 30** where restricted to test.

The reported correlation values themselves are unchanged; only the stated sample size is at
issue.

**Fixed in:** `docs/DATASET_CARD.md` §9, `docs/REPRODUCING_RESULTS.md` §3.
**Not touched:** the thesis, per instruction. If the thesis or paper states or implies n = 200
for this analysis, it needs the same correction.

---

## D1 — Frame count: 6,084 (local HDF5 chunks) vs 5,961 (§6 canonical) — **CLOSED**

**Raised:** Phase A, from `drive-download-20260519T000851Z-3-001\dataset_6k_doppler_chunk_*.h5`,
whose chunk indices span `0000`–`6083`.

**Resolution — not a discrepancy.** Thesis §4.A.3 states the run synthesises ~6,084
*candidate* frames; frames failing validity checks (too few valid ray-traced paths) are
dropped, leaving **5,961 valid paired frames**. The local chunks are the **pre-filter
superset**, exactly as the thesis describes. §6's 5,961 stands unchanged.

**Corroborated against the local superset** (identification of *which* frames are dropped;
no §6 number was recomputed or altered):

| Quantity | Observed |
|---|---|
| Frames across all 13 chunks | 6,084 |
| Frames with `cir_valid.sum() == 0` | **123** |
| 6,084 − 123 | **5,961** ✓ |
| Valid-path count, dropped frames | exactly `0` (all 123) |
| Valid-path count, retained frames | exactly `300` (all 5,961) — i.e. 3 bands × 4 RX × 25 paths, fully saturated |
| `gender` / `body_shape` on dropped frames | empty string `''` on all 123 |

The distribution is strictly bimodal — `{0}` or `{300}`, nothing between. See D2 for what
this means for the documented filter predicate.

**Disposition:** the local chunks are the pre-filter superset and are **excluded** from the
release (they are not the released benchmark HDF5).

---

## D2 — The filter predicate as stated is not reproducible — **OPEN (documentation defect, not a numeric conflict)**

"Frames that fail validity checks (too few valid ray-traced paths)" does not specify a
threshold, so a third party regenerating from AMASS cannot land on 5,961 rather than some
other number. The Phase A brief asked for the minimum-valid-path threshold to be written
into `DATASET_CARD.md`.

**What the data shows.** There is no tuned threshold to recover, because the retained and
dropped populations do not overlap at all:

- 5,961 retained frames each have **all 300** path slots valid.
- 123 dropped frames each have **0** valid path slots, and carry empty `gender` /
  `body_shape` strings — they are unpopulated placeholder rows, i.e. frames for which the
  ray trace produced no output at all, not frames that traced weakly.

Consequently **every threshold from 1 to 300 inclusive yields exactly 5,961.** The
checkpoint name's `quality15` token is consistent with a `≥ 15` setting, and 15 sits inside
that insensitive range, but the count cannot distinguish 15 from any other value in it.

**Recommended wording for `DATASET_CARD.md`** — stronger than a bare threshold, because it
is exactly reproducible:

> A candidate frame is retained iff its ray trace produced at least one valid propagation
> path (`cir_valid.sum() > 0`). In this release the predicate is degenerate: retained frames
> have all 300 path slots valid (3 bands × 4 RX × 25 paths) and dropped frames have none, so
> the retained set is invariant to any threshold in [1, 300]. The pipeline applies `≥ 15`.
> 6,084 candidates → 123 dropped → **5,961 retained**.

**`quality15` confirmed as the literal parameter.** Every canonical run_id on Drive carries
it verbatim — `unseen_sequence_v2_t8_s2_quality15__ours_sionnapose3d_allbands__hybrid_no_aux`
— matching §3.7's `quality{N}` naming slot with N = 15. Combined with the insensitivity
above, D2 is resolved for documentation purposes: **state `≥ 15`, and state that the result
is invariant across [1, 300].** Remaining nicety, not blocking: reading the threshold's use
site in `script6_chunked_aug_v4.ipynb` (`1TaGvCVLjXmPjf3t9kKaILKRrVCyuen2U`) to confirm it is
applied to the total valid-path count rather than a per-band count. The two agree on this
data because the distribution is all-or-nothing.

---

## D3 — Split unit is the composite sequence, not the AMASS motion — **CLOSED (clarification)**

§6 specifies 140 train / 30 val / 30 test = **200 sequences**, held out by sequence. The
HDF5 `sequence_label` field contains only **17** distinct AMASS motions, which would make
"200 sequences" look wrong.

**Resolution.** The split unit is the composite
`{motion}__{gender}_{shape}` — e.g. `05_01__female_average`. Over the 5,961 retained frames:

| Quantity | Observed |
|---|---|
| Distinct AMASS motions | 17 |
| Distinct `(motion, gender, shape)` composites | **200** ✓ exactly 140 + 30 + 30 |
| Frames per composite | 26–30 (mean 29.8) |
| Body variants | 3 genders × 4 shapes = 12 (17 × 12 = 204 possible; 200 realised) |

`DATASET_CARD.md` must state this explicitly — "held out by sequence" is ambiguous between
the two units, and the unseen-sequence protocol means something materially weaker if a
reader assumes the 17-motion unit (the same motion can appear in train and test under a
different body). **This is a real interpretive risk for a reviewer and should be named
plainly rather than glossed.**

The 17 motions are CMU (`05_01`, `105_17`, `118_19`, `13_41`, `15_01`, `30_03`, `30_15`,
`32_22`, `64_28`, `74_19`, `79_25`, `83_65`, `88_03`, `91_32`, `91_42`) and ACCAD
(`E20_-_dodge_right`, `QkWalk1`). No GRAB motion appears in this superset — see D4.

---

## D4 — AMASS subsets: GRAB declared but absent from the superset — **OPEN**

§6 names the AMASS subsets as **CMU, ACCAD, GRAB**. The 17 motions in the local superset
resolve to CMU (15) and ACCAD (2) only; no GRAB sequence is present.

GRAB is present in the local AMASS tree (20.25 GB) and `05__AMASS_motion loop.py` names GRAB
files (`GRAB\s3\mug_drink_1_stageii.npz`, `GRAB\s3\phone_call_1_stageii.npz`) in its 5-sequence
pilot list — so GRAB was used in the **pilot** (`frames_output\holding_mug`, `phone_call`),
which is a different, earlier output tree than the scaled run.

**Not resolvable locally.** Either (a) the released benchmark is a different chunk set that
does include GRAB, or (b) §6's subset list describes the pipeline's overall provenance
including the pilot, while the 5,961-frame benchmark draws from CMU + ACCAD only. These
differ in what `DATASET_CARD.md` may claim.

Per §1.2 I have not changed §6. **This one needs your call**, and it is the more consequential
of the two open items: an AMASS subset named in the paper but absent from the released HDF5
is the kind of thing a reviewer checks.

---

## D5 — Two different runs share the release checkpoint's filename; one contradicts §6 — **CLOSED, but a live trap**

**§6 is correct and is now verified to the decimal.** No §6 number changes. The hazard is
that the *wrong* results file is easy to reach, is named in §3.7, and disagrees on every
headline number.

Two distinct sweeps produced a checkpoint called
`best_unseen_sequence_v2_t8_s2_quality15__ours_sionnapose3d_allbands__hybrid_no_aux.weights.h5`:

| | **Canonical (no-aux sweep)** | **Not canonical (balance sweep)** |
|---|---|---|
| Summary file | `ranked_summary.csv` (`1XX00mKLqMHUftx88jIu9Fy4V9hDU72KM`) | `ranked_model_benchmark_summary.csv` (`1d2ZCYoWQF9Lqlfc5aqus5qCRBhimVLd1`) |
| Outputs folder | `1ef522MF7Q6lLrht_O6DF50XiPq0jqXMK` | `1Sv5nDnCdkSykbX0f5Dp7lKskTR81sTlQ` |
| Drive output dir | `outputs_rf_pose_v12_20model_benchmark_hybrid_no_aux_6k_auto_doppler_chunks` | `outputs_rf_pose_v12_6k_model_benchmark_balance_6k_auto_doppler_chunks` |
| Best epoch | 270 | 150 |
| Runtime | 177.56 min | 178.4 min |
| **Test MPJPE** | **53.2659558614095** ✓ §6 | 54.2788166046142 ✗ |
| **Val MPJPE** | **57.60010795593261** ✓ §6 | 60.5023099263509 ✗ |
| **PCK@50** | **68.93939412434896** ✓ §6 | 65.2272730509440 ✗ |
| **Per-seq mean ± std** | **53.26121174229517 ± 44.54032991104891** ✓ §6 | 54.2740790075726 ± 43.0022323876552 ✗ |

**The designated release checkpoint `1P5k8-56FGZlQYhqeISXLqF0XiuoUH3Pf` sits in
`1b4twlnSEUlUplvl0JaTrG7FcweSmw94r` ("checkpoints (no-aux)")** — the canonical side. So the
release artifact and §6 are consistent; only the balance-sweep summary is off-lineage.

**Action:** `REPRODUCING_RESULTS.md` must cite `ranked_summary.csv` and the
`…20model_benchmark_hybrid_no_aux…` output directory **by Drive ID**, and must explicitly warn
that `ranked_model_benchmark_summary.csv` is a different run. §3.7 lists only the latter,
which is how this trap would otherwise be walked into.

---

## D6 — Manifest attributes the canonical trainer to v11; the reported numbers come from the 20-model harness — **OPEN**

§3.3 marks `notebook3_train_tf_v11_full_run_with_resume.ipynb`
(`1vb0zAcaKyjxpNe5gPZGUWc15UWGq_V7G`) as "**Likely canonical** trainer".

Every canonical result path in `ranked_summary.csv` instead points at
`outputs_rf_pose_v12_20model_benchmark_hybrid_no_aux_6k_auto_doppler_chunks`, whose naming
matches `rf_pose_v12_20model_benchmark_portable.ipynb` (`15KEf898O9OikF9HrQ3HRUthIbuQls8ZT`),
listed in §3.3 merely as "Portable 20-model benchmark harness".

This matters for **Phase C**: modules must be extracted from the notebook that actually
produced §6's numbers. Extracting from v11 risks shipping an architecture or loss definition
that never generated the reported result.

**Resolved by your direction:** extract from v12 (`rf_pose_v12_20model_benchmark_portable.ipynb`,
`15KEf898O9OikF9HrQ3HRUthIbuQls8ZT`). v11 → `contrib/` or omitted. Sanitization limited to
paths, Drive mounts, credentials, output directories; the original-vs-sanitized diff ships
alongside the notebook as provenance proof.

---

## D7 — The unseen-sequence protocol does not hold out motions — **CONFIRMED DEFECT, blocks publication**

This is the most consequential finding in the audit. It is a claim defect, not a numbers
defect: **§6's metrics are unaffected and remain correct.** What is wrong is what the paper
says those metrics demonstrate.

**Method.** Split labels were read from the canonical per-sequence file
`per_sequence_unseen_sequence_v2_t8_s2_quality15__ours_sionnapose3d_allbands__hybrid_no_aux.csv`
(`1ileCFDL5XdnLty2iciSf-vCe4530gQ0I`, no-aux sweep folder — the run that produced 53.27).
It labels 30 test + 30 val composites. All 60 were cross-checked against the 200 composites
present in the HDF5; **all 60 matched**, and train was taken as the set complement
(200 − 30 − 30 = **140**, matching §6 exactly). Nothing was invented or re-partitioned.

**Result — every single motion appears in more than one split:**

| | |
|---|---|
| Distinct motions | 17 |
| Motions confined to one split | **0** |
| Motions appearing in all three splits | **15** of 17 |
| Motions in exactly two splits | 2 (`13_41`, `QkWalk1` → train+val; `15_01`, `88_03` → train+test) |

Concretely: `05_01__male_tall`, `05_01__female_tall` and `05_01__neutral_thin` are in **test**,
while `05_01__female_heavy` is in **val** and further variants are in **train**. Same motion,
same joint trajectory, different body mesh.

**What this does to the paper's sentences:**

| Claim | Status |
|---|---|
| "no frame from a test sequence appears in training in any form" | **True** — holds at the composite level |
| "held out by sequence (unseen-sequence protocol)" | **True only** under sequence = composite configuration; a reader will assume motion |
| **"generalization to new motions"** | **False.** Every test motion was seen in training under a different body. |

The metric is therefore measuring generalization to **unseen body configurations of known
motions**, not to unseen motions. That is a real and defensible result — it is simply not the
result currently claimed.

**Required wording change**, per your instruction, wherever the claim appears (abstract,
§3.1.4, §4):

> Splits are held out by *sequence configuration* — the composite of (motion, gender, body
> shape). Body-shape and gender variants of a motion may appear across splits, so the protocol
> measures generalization to unseen body configurations rather than to unseen motions.

**Also affects §6's framing.** "Per-sequence dispersion 53.3 ± 44.5 mm over 30 test sequences"
stays numerically correct, but "30 test sequences" means 30 composites drawn from motions also
seen in training. The §6 note that error tracks inter-frame motion magnitude "at the dataset
level, not activity identity" is *consistent* with this — with motions shared across splits,
activity identity would not be expected to separate.

**Optional but strong remedy** (your call; costs a training run I am not authorized to make):
a motion-grouped re-split would let the original claim stand. With only 17 motions, a
140/30/30 composite split cannot be motion-disjoint — 17 motions cannot supply disjoint groups
at that granularity without heavily unbalancing frame counts. So this is a wording fix now, and
at most a future-work note about a motion-disjoint protocol.

**Split index files have been written** to `benchmark/splits/` — `train_sequences.txt` (140),
`val_sequences.txt` (30), `test_sequences.txt` (30), one `gender/shape/motion` key per line.
They are now facts on disk rather than a seeded function call, which is what §3.1.4 promised.
