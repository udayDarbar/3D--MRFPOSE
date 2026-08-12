# 3D-MRFPose

**A paired CIR–skeleton benchmark for RF-based 3D human pose estimation, and the digital-twin
simulation pipeline that generates it.**

The primary contribution is the **benchmark and its generation pipeline**. The model is
released so the reported numbers can be checked, not as the headline result.

---

## What this is

5,961 frames pairing tri-band channel impulse responses with exact 3D skeletons. SMPL-X
bodies driven by AMASS motion capture are placed in a room model built from measurements of a
real university teaching lab, then ray-traced with Sionna 2.0.1 at 2.4 GHz, 5.0 GHz and
60 GHz across 3 TX and 4 RX.

Because the world is synthetic, **ground truth is exact** — joint positions are read from the
posed body, not fitted to observations. There is no annotation noise.

| | |
|---|---|
| Frames | 5,961 (from 6,084 candidates) |
| Sequence configurations | 200 (140 train / 30 val / 30 test) |
| AMASS motions | 17 — CMU (15) + ACCAD (2) |
| Bands | 2.4 / 5.0 / 60 GHz · 3 TX · 4 RX · 25 paths · 8 Doppler steps |
| Format | HDF5, 500-frame chunks |

Full schema, provenance and limitations: **[docs/DATASET_CARD.md](docs/DATASET_CARD.md)**.

---

## The dataset is not distributed — you regenerate it

**There is no download.** The CIR and joint arrays are derived works of AMASS motion capture
and SMPL-X body models, whose licences are non-commercial and do not permit redistributing
derived data. Distributing them would breach terms this project agreed to.

So everything **not** so restricted is fully released, and that is enough to rebuild the
benchmark exactly:

```
configs/motions.txt            the exact 17 AMASS sequence identifiers
configs/body_variants.json     SMPL-X beta templates, 3 genders x 4 shapes
configs/generation_params.json bands, TX/RX geometry, solver, Doppler, filter, chunking
splits/                        the frozen 140/30/30 configuration split
pipeline/                      the full four-stage generation pipeline
model/  train.py  eval.py      architecture, losses, training and evaluation
verify_dataset.py              checks your regeneration against the above
```

`configs/` is what makes this reproducible rather than merely repeatable: the original run
selected motions by a seeded shuffle over a directory scan, which is **not** portable across
machines. Pinning the resulting 17 identifiers is what lets you rebuild *this* benchmark
instead of a fresh random draw.

### Regenerate

**1. Obtain the source data** under your own licence agreement:

- AMASS — [amass.is.tue.mpg.de](https://amass.is.tue.mpg.de), subsets **CMU** and **ACCAD**
- SMPL-X — [smpl-x.is.tue.mpg.de](https://smpl-x.is.tue.mpg.de)

**2. Run the pipeline** (`AMASS_ROOT` and `SMPLX_ROOT` point at your copies):

```
pipeline/01_amass_extract/    AMASS .npz -> posed frames  (motions from configs/motions.txt)
pipeline/02_blender_smplx/    room geometry, ITU materials, SMPL-X bodies, RF tissue props
pipeline/03_sionna_raytrace/  tri-band CIR + Doppler generation
pipeline/04_chunk_augment/    frame validation, filtering, chunked HDF5 assembly
```

Blender scripts run inside Blender's scripting tab; the ray tracer runs standalone on CUDA.
A frame is kept iff its trace yields ≥ 15 valid paths — 6,084 candidates → 5,961 retained.

**3. Verify** before trusting any number you compute:

```bash
python verify_dataset.py ./data --splits ./splits
```

This checks frame count, the full schema with shapes and dtypes, NaN/Inf, the validity floor,
and that your 200 configurations match `splits/` with no cross-split overlap.

> **Regenerated results will not be bit-identical.** GPU ray tracing is not guaranteed
> reproducible across hardware or driver versions. Read your metrics against the **±5 mm
> run-to-run band**, not as an exact match. That band is a conservative bound across
> independently configured executions — it is *not* a multi-seed standard deviation.

---

## Two things to know before using it

**The split holds out body configurations, not motions.** The unit is the composite
`{motion} × {gender} × {body shape}`. 15 of the 17 motions appear in all three splits. The
benchmark measures generalization across body morphology under known motions — **not**
generalization to unseen motions. See [DATASET_CARD §5](docs/DATASET_CARD.md).

**Training here is synthetic-only.** No sim-to-real characterization has been performed.
Nothing in this repository establishes transfer to physical hardware.

---

## Reported results

| | |
|---|---|
| Test MPJPE | **53.3 mm** |
| Validation MPJPE | **57.6 mm** |
| PCK@50 | **68.9 %** |
| Per-sequence dispersion | **53.3 ± 44.5 mm** over 30 test configurations |

All-bands model, `hybrid_no_aux` loss, best epoch 270.

```bash
python train.py --data ./data --splits ./splits --bands allbands --loss hybrid_no_aux
python eval.py  --data ./data --splits ./splits --bands allbands --loss hybrid_no_aux
```

No trained checkpoint is distributed — it would carry the same derived-data restriction — so
reproduction means retraining on your regenerated benchmark.

Exact provenance for every number, including which results file is canonical and which
same-named file is a *different run*, is in
**[docs/REPRODUCING_RESULTS.md](docs/REPRODUCING_RESULTS.md)**.

Validation MPJPE exceeding test MPJPE is expected here, not a defect: a single seeded draw
with ±44.5 mm per-configuration dispersion. Precedent: Moon et al., *InterHand2.6M*, ECCV 2020.

---

## Layout

```
pipeline/            digital-twin generation, in four stages
configs/            motion list, body variants, simulation parameters
model/               architecture and losses
train.py  eval.py    entry points
splits/              frozen split indices — 140 / 30 / 30
verify_dataset.py    integrity check for your regeneration
docs/                dataset card, reproduction guide, provenance, inventory
```

---

## Licence

Code (`pipeline/`, `model/`, `train.py`, `eval.py`, `verify_dataset.py`) — **MIT**, see
[LICENSE](LICENSE).
Docs, configs and splits (`docs/`, `configs/`, `splits/`, this file) — **CC BY-NC 4.0**.

AMASS and SMPL-X are **not** redistributed here. Any data you generate with this pipeline is
a derived work of both and is governed by their non-commercial terms. See
[DATA_LICENSE.md](DATA_LICENSE.md).

## Citation

```bibtex
{{CITATION_BIBTEX}}
```

Room geometry derives from measurements of the Machine Learning Lab at LSU Shreveport.
