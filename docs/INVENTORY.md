# INVENTORY.md — Phase A local triage

Scope: `C:\Users\udayr\Code\thesis`
Generated: 2026-08-07
Totals: **22,452 files / 146.95 GB**, not a git repository, no `drive_exports/` present.

Nothing has been moved, renamed, or deleted. This is a report only.

Large homogeneous trees (AMASS `.npz`, exported `.obj` frames) are rolled up by
directory rather than listed file-by-file; per-file listing of 17,916 OBJs carries
no triage information. Every rollup states its file count and total size.

---

## 1. Disposition summary

| Disposition | Files | Size | Notes |
|---|---:|---:|---|
| `pipeline/` | 24 | ~0.2 MB | Blender/AMASS/Sionna scripts + their docs |
| `notebooks/` | 1 | 64 KB | local Sionna RT notebook (outputs to be stripped) |
| `_excluded/` | 22,420 | ~146.9 GB | licensed data, unrelated project, third-party PDFs, build artifacts |
| `undecided` | 7 | ~24.6 GB | listed in §5 — **these need your call** |

---

## 2. → `pipeline/`

### 2.1 `pipeline/02_blender_smplx/` — room + body scene construction
Source: `3D SIM\A Room model creation\`

| File | Size | mtime | Purpose |
|---|---:|---|---|
| `create_room.py` | 9,165 | 2026-03-23 | Room geometry from measured lab dimensions (4.97 × 3.657 m) |
| `add_furniture.py` | 13,294 | 2026-03-23 | Furniture/equipment placement from lab photos |
| `01_Room_geometry_cleanup.py` | 1,208 | 2026-04-09 | bmesh cleanup: merge doubles, drop loose verts/zero-area faces |
| `2_Detect_geometry_problems.py` | 1,198 | 2026-04-09 | Non-manifold / zero-area / inward-normal scan |
| `03_Assign_ITU_RF_materials_to_room_surfaces.py` | 1,888 | 2026-04-09 | ITU material tags (glass/metal/plasterboard) per object |
| `4_Add SMPL-X body + assign_tissue_RF_materials.py` | 4,973 | 2026-04-09 | SMPL-X body + skin/fat/muscle/bone RF tissue properties |
| `script4_updated.py` | 11,042 | 2026-04-15 | Working Script 4: gender setup, floor snap, 56-bone armature |
| `script5_scaled_v2.py` | 22,372 | 2026-04-15 | **Scaled generation**: 3 genders × 4 shapes × N AMASS seqs |
| `rf_materials.json` | 10,432 | 2026-03-19 | RF material property table |
| `README.md` | 10,570 | 2026-03-19 | Scene-construction docs |
| `TUTORIAL.md` | 13,748 | 2026-04-09 | Step-by-step walkthrough |
| `MEASUREMENT_TEMPLATE.md` | 8,417 | 2026-03-19 | Room-measurement capture template |

### 2.2 `pipeline/01_amass_extract/`

| File | Size | mtime | Purpose |
|---|---:|---|---|
| `05__AMASS_motion loop.py` | 7,231 | 2026-04-12 | AMASS `.npz` → posed frames; 5-sequence pilot list |

### 2.3 `pipeline/04_chunk_augment/` (validation/filtering stage)

| File | Size | mtime | Purpose |
|---|---:|---|---|
| `filter good.py` | 12,643 | 2026-04-16 | 17,916 frames → filtered manifest + stratified 70/15/15 splits |
| `validate.py` | 13,242 | 2026-04-16 | Frame-agnostic validator (9 numeric checks, relative measurements) |
| `verify_test_frames.py` (root) | 11,959 | 2026-05-12 | Standalone frame verifier, CLI-parameterised |

### 2.4 `pipeline/03_sionna_raytrace/`

| File | Size | mtime | Purpose |
|---|---:|---|---|
| `3D SIM\gen_cir_doppler_local.py` | 36,802 | 2026-05-18 | Local multiprocess tri-band Sionna RT + Doppler; documents the CIR npz schema |

> The **canonical** ray-tracing code is on Drive (`script6_sionna_filtered_6k.ipynb`).
> This local file is a same-lineage port for RTX-3060-class GPUs, and is the only
> RT code present locally. Its docstring is the best local record of the per-frame
> CIR array layout — useful for `DATASET_CARD.md` in Phase D.

---

## 3. → `notebooks/`

| File | Size | mtime | Outputs present |
|---|---:|---|---|
| `3D SIM\sionna_raytrace_v7_local_doppler.ipynb` | 64,450 | 2026-05-18 | 7 of 10 code cells — **strip before commit** |

---

## 4. → `_excluded/`

### 4.1 Licence-restricted data — must never be committed (§1.4)

| Path | Files | Size | Reason |
|---|---:|---:|---|
| `3D SIM\A Room model creation\CMU\` | 2,080 | 8.78 GB | AMASS CMU subset (`.npz`) |
| `3D SIM\A Room model creation\GRAB\` | 1,351 | 20.25 GB | AMASS GRAB subset (`.npz`) + `LICENSE.txt` |
| `3D SIM\A Room model creation\ACCAD\` | 273 | 0.49 GB | AMASS ACCAD subset (`.npz`) |
| `3D SIM\A Room model creation\frames_output_scaled\` | 17,925 | 31.08 GB | 17,916 SMPL-X-derived `.obj` meshes + manifests |
| `3D SIM\frames_output\` | 602 | 0.51 GB | 5 × 120 pilot frames (SMPL-X-derived) + `ground_truth.json`, `room.obj` |
| `3D SIM\test_frames\` | 13 | 5.2 MB | 4 SMPL-X-derived verification frames |

`frames_output_scaled` also holds `ground_truth.json` (92.6 MB), `filtered_manifest.json`
(59.1 MB), `split_train.json` (41.3 MB) — **these are the source of the frozen split
index files for Phase D**, but the JSONs themselves are far too large to commit and
embed OBJ paths. Phase D will derive compact sequence-ID lists from them.

### 4.2 Unrelated project — WiFi/RSSI Raspberry Pi presence detection

Entire lineage is a different piece of work that happens to share the folder.
**Contains plaintext credentials** (§4.4).

| Path | Files | Size |
|---|---:|---:|
| `collected_data\`, `laptopdata\`, `pi data\`, `pi_code\` | 56 | 0.5 MB |
| `01_data_collection.ipynb` … `05_lstm_deep_learning.ipynb` | 5 | 0.83 MB |
| `data_preproesing.ipynb`, `real_time_wifi_classifier.ipynb` | 2 | 1.48 MB |
| `instant_predictor.py`, `real_time_wifi_monitor.py`, `wifi_data_collector.py`, `logerr.py`, `better.py`, `collect_rssi_pi.py` | 6 | 46 KB |
| `raspberry_data_collector.py` | 1 | 0 B (empty) |
| `*.pkl` (rssi_classifier, scalers, all_trained_models, model_comparison) | 6 | 1.48 MB |
| `processed_data.csv`, `processed_wifi_features.csv`, `feature_columns.json`, monitoring/realtime session CSVs | 8 | 0.4 MB |
| `output.png`, `outputbarchart.png`, `outputmatrix.png`, `outputConfusionMatrix.png` | 4 | 0.5 MB |
| `PROJECT_CONTEXT.md` | 1 | 16 KB |

### 4.3 Third-party / personal / build artifacts

| File | Size | Reason |
|---|---:|---|
| `acmart-primary.zip` | 12.9 MB | ACM LaTeX template — fetch from ACM, don't vendor |
| `sprr416.zip` | 10.8 MB | Third-party package |
| `bioengineering-12-00891.pdf` | 6.1 MB | Third-party paper, copyrighted |
| `paper_16.pdf` | 0.84 MB | Third-party paper, copyrighted |
| `Edit_Spend_Authorization.pdf` | 0.16 MB | **Personal/financial admin document** |
| `Thesis presentation 2025.potx` + `~$…potx` | 7.1 MB | Personal presentation |
| `(A) System Diagram (Textual).docx` | 27 KB | Draft doc |
| `RaspberryPi_RF_Presence_Proposal.docx` | 35 KB | Proposal for the unrelated project |
| `rf_testbed_bom.md` | 26 KB | Hardware BOM (unrelated testbed) |
| `Thesis writing\` | 21 | 1.1 MB | Thesis LaTeX source + PDF — not part of a public benchmark repo |
| `3D SIM\A Room model creation\__pycache__\` | 1 | 13 KB | Build artifact |

### 4.4 Exact-duplicate files (keep one, quarantine the copy)

| Kept | Quarantined duplicate | Verified |
|---|---|---|
| `01_Room_geometry_cleanup.py` | `01_Room_geometry_cleanup - Copy.py` | SHA-256 identical |
| `03_Assign_ITU_RF_materials_to_room_surfaces.py` | `… - Copy.py` | SHA-256 identical |
| `2_Detect_geometry_problems.py` | `2_Detect_geometry_problems - Copy.py` | SHA-256 identical |
| `verify_test_frames.py` (root) | root `tempCodeRunnerFile.py`, `tempCodeRunnerFile.python` | the two temp files are SHA-256 identical to each other; both are an older draft of `verify_test_frames.py` |

Also editor scratch, superseded by `validate.py`:
`3D SIM\A Room model creation\tempCodeRunnerFile.py` (16,708 B, "Script 5 Output Validator").

Superseded by `script4_updated.py`: `Script4_test.py` (20,399 B, single-body test harness).
Superseded by the local doppler pipeline: `TEst unified pipelne v1 .py` (22,754 B).
All three → `_excluded/`, since they are dead ends rather than duplicates.

---

## 5. `undecided` — need your decision

| # | Item | Size | Why I can't call it |
|---|---|---:|---|
| U1 | `rf_pose_v12_SINGLE_NOTEBOOK_local_pytorch_cuda.ipynb` | 140 KB | A **PyTorch** single-file port of the model. §3's canonical trainer is TF/Keras v11 and §6's numbers are from the TF lineage. Is this in scope as a portable reference, or a dead end? |
| U2 | `rf_pose_v12_SINGLE_NOTEBOOK_local_pytorch_cuda_keras_init.ipynb` | 154 KB | Newer sibling of U1 (2026-05-19 11:01, "keras_init" = Keras-matched initialisation). Contains **18** `/content/` or `C:\Users\` references. Same question as U1. |
| U3 | `drive-download-20260519T000851Z-3-001\` | 24.9 MB | 13 HDF5 chunks `dataset_6k_doppler_chunk_0000_to_0499 … 6000_to_6083` — **6,084 frames**, not §6's 5,961. Doppler variant. Is this the released benchmark HDF5, a superset it's filtered from, or a side experiment? See §7. |
| U4 | `drive-download-20260519T000851Z-3-001.zip` | 24.5 MB | Presumed zip of U3. Redundant if U3 is kept. |
| U5 | `3D SIM\cir_chunks\chunk_00000.pkl.gz` | 16.9 MB | A single CIR chunk in `.pkl.gz`, not the `.h5` chunk format of the release. Sample artifact for a demo, or a dead format? |
| U6 | `3D SIM\full_motion_frames.zip` | **86.9 GB** | Almost certainly SMPL-X-derived frames → `_excluded`. Flagging because a 86.9 GB move is worth confirming, and I want to be sure it isn't the only copy of something. |
| U7 | `3D SIM\A Room model creation\RFMaterialProperties.cs` | 10.6 KB | Unity C#. RF material properties are relevant, but a C# file implies a toolchain nothing else here uses. Vestigial, or part of the documented pipeline? |

---

## 6. Flags required by Phase A

### Hardcoded absolute paths (all `C:\Users\udayr\Code\thesis\...`)
| File | Line |
|---|---|
| `3D SIM\A Room model creation\05__AMASS_motion loop.py` | 5 — `BASE_DIR` |
| `3D SIM\A Room model creation\validate.py` | 32 — `BASE_DIR` |
| `3D SIM\A Room model creation\script5_scaled_v2.py` | 12 (docstring), 36 — `BASE_DIR` |
| `3D SIM\A Room model creation\filter good.py` | 31 — `BASE_DIR` |
| `3D SIM\A Room model creation\TEst unified pipelne v1 .py` | 38 — `OUTPUT_DIR` |
| `3D SIM\A Room model creation\tempCodeRunnerFile.py` | 40 — `BASE_DIR` |

Notebooks: `rf_pose_v12_SINGLE_NOTEBOOK_local_pytorch_cuda_keras_init.ipynb` (18),
`3D SIM\sionna_raytrace_v7_local_doppler.ipynb` (6), `data_preproesing.ipynb` (6),
`rf_pose_v12_SINGLE_NOTEBOOK_local_pytorch_cuda.ipynb` (1).

These must be parameterised (env var / CLI arg) before anything reaches `pipeline/`.

### Hardcoded credentials — **all in the excluded WiFi project, none in pipeline code**
A plaintext SSH password and two private LAN IPs (values redacted — this file is published)
appear in: `PROJECT_CONTEXT.md` (lines 12, 13, 462), `instant_predictor.py:28`,
`real_time_wifi_monitor.py:33`, `wifi_data_collector.py:25`,
`01_data_collection.ipynb`, `04_realtime_classification.ipynb`,
`real_time_wifi_classifier.ipynb`, `03_ml_training.ipynb`.

Quarantining §4.2 removes all of them. Since `_excluded/` is git-ignored rather than
deleted, the credentials stay on disk — **worth rotating that Pi password regardless**,
as it has been sitting in plaintext.

### `/content/drive/` references
Only 2 files, both in U1/U2: `rf_pose_v12_SINGLE_NOTEBOOK_local_pytorch_cuda.ipynb`,
`rf_pose_v12_SINGLE_NOTEBOOK_local_pytorch_cuda_keras_init.ipynb`. No local pipeline
script mounts Drive.

### Files > 10 MB
**1,285 files.** All but three fall inside the §4.1 licence-restricted trees.
The exceptions are U3/U4 (HDF5 chunks + zip) and U5 (`chunk_00000.pkl.gz`).
Largest single file: `full_motion_frames.zip` at 86.9 GB (U6).

### AMASS / SMPL-X-derived
Everything in §4.1, plus U6. Also note `05__AMASS_motion loop.py` **names specific
AMASS files** (`ACCAD\Female1General_c3d\A1_-_Stand_stageii.npz`,
`GRAB\s3\mug_drink_1_stageii.npz`, …). Filenames are fine to publish — they are
required to describe the pipeline — but confirm you're comfortable with that.

### Privacy — real-world identification in scene scripts
`create_room.py` and `add_furniture.py` are headed *"Machine Learning Lab — LSUS /
Dr. Subhajit Chakrabarty's Lab"*, describe geometry measured from that real room, and
reference lab photos. The room dimensions are legitimate methodology and belong in
`DATASET_CARD.md`. Naming the institution and a specific person in a public repo is a
separate choice — see Q3 in the gate report.

---

## 7. Potential discrepancy (not yet written to `DISCREPANCIES.md`)

The local HDF5 chunks (U3) index frames **0000–6083 = 6,084 frames**. §6 fixes the
dataset at **5,961 frames**. 6,084 − 5,961 = 123.

This is not necessarily a conflict — 5,961 is plausibly the post-filter count over a
6,084-frame raw chunk range, and these files are additionally the *doppler* variant.
I have **not** recomputed anything and **not** modified `DISCREPANCIES.md`. Per §1.2 I
am flagging rather than reconciling. Resolving it needs the canonical chunking notebook
from Drive (`script6_chunked_aug_v4.ipynb`), which is a Phase B input.

---

## 8. Phase B readiness

`drive_exports/` does **not** exist. However, the Google Drive connector is live in this
session — see the gate report. I verified read access against the manifest and
`script6_sionna_filtered_6k.ipynb` (`1IF5MIgw8hV70hfV3iVV2GzD2b2hGwBPJ`) resolves
correctly, parented to folder `1_q596z4letDIIopDhsAmHtMLvvvmrHiJ` as documented.
