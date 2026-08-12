# Reproducing the reported results

Every number in the paper comes from a single canonical benchmark run. This document names
the exact artifact behind each one, by Drive ID, so any claim is traceable.

---

## 0. Which results file is canonical

**Canonical:** `ranked_summary.csv` — Drive ID **`1XX00mKLqMHUftx88jIu9Fy4V9hDU72KM`**,
in the no-aux sweep output folder `1ef522MF7Q6lLrht_O6DF50XiPq0jqXMK`
(Drive path `outputs_rf_pose_v12_20model_benchmark_hybrid_no_aux_6k_auto_doppler_chunks`).
This is the run that produced the released checkpoint.

> **Do not quote `ranked_model_benchmark_summary.csv`** (`1d2ZCYoWQF9Lqlfc5aqus5qCRBhimVLd1`).
> It is a **different run** — the balance sweep, best epoch 150 — whose all-bands
> `hybrid_no_aux` row reports 54.28 mm test MPJPE, 60.50 mm val, 65.23 % PCK@50. Its checkpoint
> carries the *same filename* as the release checkpoint, which makes the two easy to confuse.
> The release checkpoint belongs to the no-aux sweep, not the balance sweep.

---

## 1. Headline results

Model: `ours_sionnapose3d_allbands`, architecture `proposed_v4`, loss `hybrid_no_aux`,
run id `unseen_sequence_v2_t8_s2_quality15__ours_sionnapose3d_allbands__hybrid_no_aux`,
best epoch **270**, runtime **177.56 min**.

| Reported | Value | Source column in `ranked_summary.csv` |
|---|---|---|
| Test MPJPE | **53.3 mm** | `test_mpjpe` = 53.2659558614095 |
| Validation MPJPE | **57.6 mm** | `best_val_mpjpe` = 57.60010795593261 |
| PCK@50 | **68.9 %** | `test_pck50` = 68.93939412434896 |
| Per-sequence dispersion | **53.3 ± 44.5 mm** | `test_sequence_mpjpe_mean` = 53.26121174229517, `test_sequence_mpjpe_std` = 44.54032991104891 |

Additional columns from the same row: `test_pck100` = 89.949495188395 18,
`test_pck150` = 94.8358596801758, worst test configuration
`female/tall/E20_-_dodge_right` at 206.0356000264485 mm.

> The **±5 mm** figure quoted elsewhere is a conservative bound across independently
> configured benchmark executions. It is **not** a multi-seed standard deviation and must not
> be described as one.

### Per-configuration breakdown
`per_sequence_unseen_sequence_v2_t8_s2_quality15__ours_sionnapose3d_allbands__hybrid_no_aux.csv`
— Drive ID **`1ileCFDL5XdnLty2iciSf-vCe4530gQ0I`**.

**This file has 60 data rows: 30 `test` + 30 `val`. It contains no `train` rows.** The
reported dispersion is over the 30 `test` rows.

---

## 2. Ablations

| Claim | Value |
|---|---|
| Auxiliary head, like-for-like | 53.20 vs 53.27 mm → negligible |
| `mpjpe_only` baseline | collapses to ~130 mm → physics/structure loss terms are load-bearing |
| `hybrid_no_aux` vs `hybrid_fixed_original` | near-identical test MPJPE, roughly half the training time |

## 3. Error scaling

Per-configuration error tracks inter-frame motion magnitude at the dataset level —
Pearson **0.484**, Kendall τ-b **0.357**, both p ≈ 10⁻⁴ — rather than activity identity.

**Sample size: n = 60**, not 200. The canonical per-configuration file carries 30 `test` +
30 `val` rows and no `train` rows, so the correlation is computed over 60 configurations
(30 where restricted to test). Any statement implying this analysis spans all 200
configurations is incorrect.

This is consistent with the split protocol: because motions are shared across splits
(see `DATASET_CARD.md` §5), activity identity would not be expected to separate.

## 4. Validation above test is expected

Val MPJPE (57.6) exceeds test MPJPE (53.3). This is a single seeded draw with per-sequence
dispersion of ±44.5 mm, so a gap of this size is unremarkable. Documented precedent:
Moon et al., *InterHand2.6M*, ECCV 2020.

Do **not** cite the ~57 mm SMPLify-X image-fitting residual anywhere — it is irrelevant to
this pipeline, whose ground truth is exact by construction.

---

## 5. Reproducing

Neither the dataset nor the trained checkpoint is distributed — both are derived works of
AMASS and SMPL-X (see `DATA_LICENSE.md`). Reproduction is: regenerate, verify, retrain.

```bash
# 1. Obtain AMASS (CMU + ACCAD) and SMPL-X under their own licences.

# 2. Regenerate, using the pinned configuration
#    configs/motions.txt  configs/body_variants.json  configs/generation_params.json
#    -> pipeline/01_amass_extract .. 04_chunk_augment  -> ./data/

# 3. Verify the regeneration matches the reported benchmark
python verify_dataset.py ./data --splits ./splits
#    expect: 5961 frames, 200 configurations matching splits/, no cross-split overlap

# 4. Retrain
python train.py --data ./data --splits ./splits \
                --bands allbands --loss hybrid_no_aux

# 5. Evaluate
python eval.py --data ./data --splits ./splits \
               --bands allbands --loss hybrid_no_aux
```

Training config: `T=8`, `stride=2`, `quality15`, 140/30/30 configuration split, best epoch 270,
runtime ≈ 178 min on the original hardware.

### What to expect

Retraining reproduces the **protocol**, not the exact weights. No seed was pinned across the
sweep, and GPU ray tracing is not guaranteed bit-identical across hardware, so two sources of
variation compound.

**Read your result against the ±5 mm band around 53.3 mm.** A test MPJPE in roughly
48–58 mm is consistent with the reported result. An outcome far outside that band points at a
configuration divergence — check `verify_dataset.py` output first, and confirm your motion
list matches `configs/motions.txt` exactly.

Because `configs/` pins the motion selection, regeneration reproduces *this* benchmark rather
than a fresh random draw — which was not true of the original pipeline, whose motion choice
depended on filesystem enumeration order. See `DATASET_CARD.md` §7.

---

## 6. What each number is *not*

| Number | Not |
|---|---|
| 53.3 ± 44.5 mm | not seed variance — per-configuration spread over 30 test configurations |
| ±5 mm | not a standard deviation — a bound across benchmark executions |
| "unseen-sequence" | not unseen-motion — see `DATASET_CARD.md` §5 |
| 5,961 frames | not the simulation output — 6,084 candidates before the validity filter |
