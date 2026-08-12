# PROVENANCE

Every artifact in this repository traced to the specific Drive file it came from. Where a
family of near-identical notebooks existed, the rejection reasoning is recorded so a reader
can check the choice rather than trust it.

Source Colab folder: `1_q596z4letDIIopDhsAmHtMLvvvmrHiJ`.

## 0. Drive metadata of record

Captured 2026-08-07 via the Drive connector, metadata only — no file contents downloaded.

| Field | `rf_pose_v12_20model_benchmark_portable.ipynb` | `ranked_summary.csv` |
|---|---|---|
| Drive ID | `15KEf898O9OikF9HrQ3HRUthIbuQls8ZT` | `1XX00mKLqMHUftx88jIu9Fy4V9hDU72KM` |
| size (bytes) | 2,639,110 | 14,931 |
| modifiedTime | 2026-05-22T14:11:10.770Z | 2026-05-22T14:10:10.801Z |
| createdTime | 2026-05-21T22:24:43.531Z | 2026-05-22T14:10:10.801Z |
| parent | `1_q596z4letDIIopDhsAmHtMLvvvmrHiJ` | `1ef522MF7Q6lLrht_O6DF50XiPq0jqXMK` |
| mimeType | `application/vnd.google.colaboratory` | `text/csv` |
| **md5Checksum** | **not exposed by this connector** | **not exposed by this connector** |

> **`md5Checksum` is unavailable.** The connector returns only
> `{canAddChildren, createdTime, fileExtension, fileSize, id, mimeType, modifiedTime, owner,
> parentId, title, viewUrl, viewedByMeTime}`. It exposes `parentId` (single) rather than
> `parents`, and no checksum field. The intended integrity check for a reassembled v12
> therefore **cannot be performed through this path** — see §4.

The `ranked_summary.csv` metadata response included a content snippet that independently
re-confirms the canonical row: `best_epoch 270`, `best_val_mpjpe 57.60010795593261`,
`test_mpjpe 53.2659558614095`, `test_pck50 68.93939412434896`,
`test_sequence_mpjpe_mean 53.26121174229517`, `test_sequence_mpjpe_std 44.54032991104891`.
This is a second, independent confirmation of §6 from a different API response than the one
used originally.

---

## 1. Canonical selections

| Role | Chosen | Drive ID | Basis |
|---|---|---|---|
| Results of record | `ranked_summary.csv` | `1XX00mKLqMHUftx88jIu9Fy4V9hDU72KM` | Its all-bands `hybrid_no_aux` row matches all four reported numbers to full precision; pairs with the release checkpoint's folder |
| Per-configuration metrics | `per_sequence_..._ours_sionnapose3d_allbands__hybrid_no_aux.csv` | `1ileCFDL5XdnLty2iciSf-vCe4530gQ0I` | Same run; 60 rows (30 test + 30 val), source of the split labels |
| Release checkpoint | `best_unseen_sequence_v2_t8_s2_quality15__ours_sionnapose3d_allbands__hybrid_no_aux.weights.h5` | `1P5k8-56FGZlQYhqeISXLqF0XiuoUH3Pf` | 6,505,752 bytes; parent folder `1b4twlnSEUlUplvl0JaTrG7FcweSmw94r` ("checkpoints, no-aux") — the canonical lineage |
| Model / loss / training code | `rf_pose_v12_20model_benchmark_portable.ipynb` | `15KEf898O9OikF9HrQ3HRUthIbuQls8ZT` | Its output directory name is what every canonical result path points at (§2) |

### Why v12, not v11

`notebook3_train_tf_v11_full_run_with_resume.ipynb` (`1vb0zAcaKyjxpNe5gPZGUWc15UWGq_V7G`) was
initially assumed canonical. It is not, and the assumption was never evidence-backed.

Every result path inside `ranked_summary.csv` resolves to
`outputs_rf_pose_v12_20model_benchmark_hybrid_no_aux_6k_auto_doppler_chunks`, whose naming
corresponds to the **v12 portable 20-model harness**. v11 produced no path cited by any
reported number.

That v12 is a comparison harness is appropriate rather than incidental: the paper claims an
architecture comparison against four re-implemented baselines, and v12 is the notebook that
trained all five under one protocol.

v11 is **excluded** from this release.

---

## 2. The two-sweep hazard

Two distinct sweeps produced checkpoints with **byte-identical filenames**. Only one is
canonical.

| | Canonical — no-aux sweep | Rejected — balance sweep |
|---|---|---|
| Summary | `ranked_summary.csv` (`1XX00mKLqMHUftx88jIu9Fy4V9hDU72KM`) | `ranked_model_benchmark_summary.csv` (`1d2ZCYoWQF9Lqlfc5aqus5qCRBhimVLd1`) |
| Output folder | `1ef522MF7Q6lLrht_O6DF50XiPq0jqXMK` | `1Sv5nDnCdkSykbX0f5Dp7lKskTR81sTlQ` |
| Best epoch | 270 | 150 |
| Test MPJPE | **53.2659558614095** | 54.2788166046142 |
| Val MPJPE | **57.60010795593261** | 60.5023099263509 |
| PCK@50 | **68.93939412434896** | 65.2272730509440 |
| Per-seq mean ± std | **53.26121174229517 ± 44.54032991104891** | 54.2740790075726 ± 43.0022323876552 |

The release checkpoint sits in the no-aux folder, so the shipped artifact and the reported
numbers agree. Recording this because two files with the same checkpoint name and different
numbers, found unlabelled, would reasonably read as fabrication.

---

## 3. Rejected duplicate families

| Family | Members | Disposition |
|---|---:|---|
| `notebook4_eval_best_model_gender_sequence*` | 8 | All rejected — evaluation notebooks are not shipping. Three share the filename `notebook4_eval_best_model_gender_sequence_with_animations.ipynb` under distinct IDs (`1_vIwelHy6wyJfVMH8Gmkpwe2xQNOb7Jv`, `1lvZXiQn9mmHus0DznmDbi6jXC6b7p4ud`, `1eHyYrHAeUL-6zcD-lz-CRLUcSrL4Iymb`), resolved by modified time, not name. Newest of the family is `…VAL_NONROOM_PATCHED` (`1ibwDsqLCgIE6ut0t-tzxQp1lBl-PFT_X`, 2026-04-28 17:39). |
| `sionna_raytrace_v6/v7*`, `script6_sionna_*` | 8 | Not shipping; the local port `gen_cir_doppler_local.py` is the released RT code |
| `script6_chunked_aug_v1/v2/v4` | 3 | v4 (`1TaGvCVLjXmPjf3t9kKaILKRrVCyuen2U`) is the chunking reference; not shipped as a notebook |
| `notebook3_train_tf_v7…v11` | 5 | Superseded by v12 |
| `rf_pose_v13*` | — | Out of scope (exploratory) |

No notebooks ship in this repository. The code that ships is extracted to `.py` (§4).

---

## 4. Notebook → module extraction

> **STATUS: NOT YET PERFORMED.** `model/`, `train.py` and `eval.py` do not exist in this
> repository yet. See `RELEASE_CHECKLIST.md`.

The v12 notebook is **2,639,110 bytes**, which exceeds what the Drive connector can return
into an agent context in one piece (~3.5 MB base64). A partial fetch would silently break the
provenance chain, so extraction was deferred rather than attempted. The notebook must be
downloaded locally first.

When performed, this section must record:

- Source notebook Drive ID `15KEf898O9OikF9HrQ3HRUthIbuQls8ZT` and its **SHA-256**
- Cell → file mapping (which notebook cell became which `.py`)
- The **complete list of edited lines**

### Sanitization rule

Edits are confined to: filesystem paths, Drive mount calls, credentials, output directories.

**Nothing else.** If a diff shows any change to a layer definition, loss weight,
hyperparameter, or split call, the extraction is invalid — the notebook no longer produced
53.27 mm and the provenance claim breaks. Stop and report rather than reconcile.

---

## 5. Local pipeline code

Sourced from the working tree, not Drive. Full pre-move inventory in `docs/INVENTORY.md`;
move log in `_excluded/MOVE_LOG.txt`.

| Repo path | Origin |
|---|---|
| `pipeline/01_amass_extract/` | `3D SIM\A Room model creation\05__AMASS_motion loop.py` |
| `pipeline/02_blender_smplx/` | 12 files from `3D SIM\A Room model creation\` |
| `pipeline/03_sionna_raytrace/` | `3D SIM\gen_cir_doppler_local.py` |
| `pipeline/04_chunk_augment/` | `filter good.py`, `validate.py`, `verify_test_frames.py` |
| `splits/` | Derived — see §6 |

Four shipping pipeline scripts carry hardcoded `C:\Users\udayr\Code\thesis\...` `BASE_DIR`
constants and still require parameterisation — see `RELEASE_CHECKLIST.md` N1. (Two further
scripts with the same defect were quarantined as dead ends and do not ship.)

---

## 6. How `splits/` was derived

Not re-partitioned, and no reported number recomputed.

1. `test` (30) and `val` (30) were read directly from the canonical per-configuration CSV
   `1ileCFDL5XdnLty2iciSf-vCe4530gQ0I`, which labels each row with its split.
2. All 60 keys were cross-checked against the 200 configurations present in the HDF5.
   **All 60 matched.**
3. `train` was taken as the set complement: 200 − 30 − 30 = **140**, matching §6 exactly.

The 200-configuration universe came from the pre-filter superset
(`_excluded/prefilter_superset/`) restricted to frames passing the validity filter.

---

## 7. Quarantine

Nothing was deleted. 87 move operations are logged in `_excluded/MOVE_LOG.txt`.

| Quarantine area | Contents |
|---|---|
| `_excluded/licensed_data/` | AMASS CMU/GRAB/ACCAD, SMPL-X-derived OBJ frame trees |
| `_excluded/prefilter_superset/` | 6,084-frame doppler chunks, redundant zip, pickle chunk |
| `_excluded/pytorch_ports/` | Two unvalidated PyTorch ports (produced no reported number) |
| `_excluded/wifi_rssi_project/` | An unrelated Raspberry Pi WiFi project |
| `_excluded/third_party/` | Third-party papers, templates, personal presentation |
| `_excluded/thesis_source/` | Thesis LaTeX |
| `_excluded/dead_ends/` | Exact duplicates, superseded scripts, editor scratch |

`3D SIM/full_motion_frames.zip` (86.9 GB, SMPL-X-derived) was deliberately **left in place**
rather than moved, and is covered by `.gitignore`.

One file was moved **out of the tree entirely**: `Edit_Spend_Authorization.pdf`, a personal
financial document, to `C:\Users\udayr\Documents\`.
