# RELEASE_CHECKLIST

Status 2026-08-07. Deadline 2026-08-15.
Release model: **no data redistribution.** Users regenerate from AMASS + SMPL-X under those
projects' licences. See `DATA_LICENSE.md`.

---

## BLOCKING

### B1. Model code does not exist
`model/` is empty; `train.py` and `eval.py` are absent. Both are referenced by `README.md`
and `docs/REPRODUCING_RESULTS.md`. The abstract promises model code.

**This is a tooling limit, not a decision.** Two independent failures:

1. **Whole-file fetch is infeasible.** The canonical notebook
   `rf_pose_v12_20model_benchmark_portable.ipynb` (`15KEf898O9OikF9HrQ3HRUthIbuQls8ZT`) is
   **2,639,110 bytes** → ~3.5 MB base64 in a single connector response.
2. **Ranged read is impossible.** The connector's download call exposes only
   `{fileId, exportMimeType}` — there is **no range, offset or chunk parameter**. Partial
   retrieval cannot be requested.

Compounding both: **`md5Checksum` is not exposed** by this connector (see
`docs/PROVENANCE.md` §0), so a reassembled file could not be integrity-checked even if
ranged reads existed. Per the standing rule, extraction from an unverifiable or partial file
was not attempted.

**Fix — 60 seconds, zero risk:** download the notebook from Drive into the repository root.
Extraction then runs locally at full fidelity: SHA-256, cell→file mapping, complete
edited-line list, and the sanitization diff, per `docs/PROVENANCE.md` §4.

> An `exportMimeType: text/x-python` export might drop outputs and shrink the file
> substantially. It was not attempted because a connector that ignores the parameter returns
> the full 3.5 MB instead, and there is no way to bound the response. If you would rather I
> try it than download manually, say so.

### B2. Citation not available
`{{CITATION_BIBTEX}}` in `README.md`. Needs the paper's final BibTeX. `CITATION.cff` not
written.

### B3. Copyright line unconfirmed
`LICENSE` reads `Copyright (c) 2026 Uday Rathod`, inferred from the account. Confirm the
legal name and whether LSU Shreveport should be named as a rights holder.

### B4. GRAB misdescribed as a benchmark source — **outside this repo**
The benchmark is **CMU + ACCAD only**; GRAB was pilot-only. Every enumeration naming GRAB as
an AMASS subset of the benchmark is factually wrong. Thesis §4.A.3's "drawn primarily from CMU
motion-capture recordings" survives; a subset list naming GRAB does not.

### B5. Motion-generalization claim is false — **outside this repo**
The protocol holds out **configurations, not motions**; 15 of 17 motions appear in all three
splits. Any "generalization to new motions" claim in the abstract, §3.1.4 or §4 is wrong.
Corrected framing (used throughout repo docs): *generalization across body morphology under
known motions*. Analysis and suggested wording: `docs/DISCREPANCIES.md` D7.

### B6. Per-configuration sample size — **outside this repo**
The error/motion correlation is **n = 60** (30 test + 30 val), not 200. Repo docs corrected;
check the paper and thesis for the same overstatement. `docs/DISCREPANCIES.md` D8.

---

## NON-BLOCKING

### N1. Pipeline scripts carry hardcoded absolute paths
Four shipping files hardcode `C:\Users\udayr\Code\thesis\...` as `BASE_DIR`:

| File | Line |
|---|---|
| `pipeline/01_amass_extract/05__AMASS_motion loop.py` | 5 |
| `pipeline/02_blender_smplx/script5_scaled_v2.py` | 12 (docstring), 36 |
| `pipeline/04_chunk_augment/filter good.py` | 31 |
| `pipeline/04_chunk_augment/validate.py` | 32 |

Should read `AMASS_ROOT` / `SMPLX_ROOT` / `OUTPUT_ROOT` from env or CLI, matching the README's
regeneration instructions. These are the only absolute paths in the shipping tree.

### N2. `environment/` not written
`requirements-sim.txt`, `requirements-train.txt`, `VERSIONS.md` absent. Sionna 2.0.1 and
Blender-side deps are known; the TF/Keras pins must be read off the canonical notebook
(blocked with B1).

### N3. Filenames with spaces
`pipeline/04_chunk_augment/filter good.py` and several `02_blender_smplx` files contain spaces
and inconsistent case. Cosmetic, but awkward to reference in shell commands.

### N4. Clean-clone verification not run
Deferred until B1 lands, since the tree is incomplete. Must confirm: no absolute paths, no
secrets, no Drive URLs containing `ouid=`, no files > 50 MB, `.gitignore` covers `_excluded/`
and `*.h5`, every README command references a file that exists, every number matches.

---

## CLEARED

| | |
|---|---|
| Phase A quarantine | 87 operations logged in `_excluded/MOVE_LOG.txt`; nothing deleted |
| Credentials | Pi password quarantined; **no git repo exists in the tree**, so no history to purge. The password value was also found leaking into `docs/INVENTORY.md` and has been redacted. Rotation actioned separately. |
| Personal document | `Edit_Spend_Authorization.pdf` moved out of the tree |
| §6 numbers | All four verified to full precision against `ranked_summary.csv`, then independently re-confirmed from a second API response (`docs/PROVENANCE.md` §0) |
| Two-sweep hazard | Documented in `docs/PROVENANCE.md` §2 and `docs/REPRODUCING_RESULTS.md` §0 |
| Split index files | `splits/` written, 140/30/30, cross-validated against the HDF5 — all 200 configurations match |
| `configs/` | Motion list (17, with subset + path), body variants (12 + RF tissue props), full generation parameters. **Regeneration is now deterministic** — see below. |
| `verify_dataset.py` | Repointed as a post-regeneration check; functionally tested (450 passes, failing only where expected) |
| Filter predicate | `≥ 15` valid paths, invariant across [1, 300]; documented |
| Licences | MIT (code) + CC BY-NC 4.0 (docs/configs/splits), with upstream AMASS/SMPL-X terms stated |
| Release framing | Zenodo removed everywhere; every path is now regeneration; GPU non-determinism caveat added |
| `.gitignore` | Covers `_excluded/`, `*.h5`, `*.pkl`, AMASS/SMPL-X extensions, the 86.9 GB zip |

### On determinism — the C4 question

**Recoverable, and recovered.** Both halves came back cleanly:

- **17 motion IDs** — from `splits/*.txt`, then resolved to exact AMASS relative paths against
  the local tree (15 CMU as `CMU/<subj>/<id>_stageii.npz`; ACCAD as
  `MartialArtsWalksTurns_c3d/E20_-_dodge_right_stageii.npz` and `s007/QkWalk1_stageii.npz`).
- **Beta templates** — verbatim from `script5_scaled_v2.py` lines 169–174.

This matters more than it looks. The original selection was
`random.shuffle(seed=42)` over a **directory scan**, so the seed alone never guaranteed
reproducibility — the outcome depended on filesystem enumeration order and would differ on
another machine. Pinning the 17 identifiers in `configs/motions.txt` is what actually makes
regeneration deterministic.

So the abstract can claim deterministic regeneration, with one honest caveat now stated in
`README.md`, `DATASET_CARD.md` §7 and `verify_dataset.py`: **GPU ray tracing is not
guaranteed bit-identical across hardware**, so regenerated metrics should be read against the
±5 mm run-to-run band rather than expected to match exactly.

---

## Order of operations

1. Download v12 notebook locally → unblocks **B1**, **N2**
2. Confirm copyright line → **B3**; supply BibTeX → **B2**
3. Correct GRAB, motion-generalization, and n=60 claims in paper/thesis → **B4**, **B5**, **B6**
4. Parameterise `BASE_DIR` → **N1**
5. Run clean-clone verification → **N4**
