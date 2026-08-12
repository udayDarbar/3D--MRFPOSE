#!/usr/bin/env python3
"""
verify_dataset.py — check a REGENERATED 3D-MRFPose benchmark.

No dataset is distributed with this repository (see DATA_LICENSE.md). You generate the
benchmark yourself from AMASS + SMPL-X using pipeline/ and configs/. This script tells you
whether what you produced matches the benchmark the paper reports on.

Checks performed:
  1. Chunk files present and readable
  2. Total frame count == 5961
  3. Every expected dataset present, with the expected shape suffix and dtype
  4. No NaN / Inf in any float array
  5. Every frame carries a non-empty gender / body_shape / sequence_label
  6. cir_valid >= MIN_VALID_PATHS on every retained frame
  7. Sequence configurations == the 200 keys in splits/, partitioned 140/30/30
  8. No configuration appears in more than one split

What a PASS means: your regeneration has the right frames, schema and configurations.
What it does NOT mean: bit-identical CIR values. GPU ray tracing is not guaranteed
bit-reproducible across hardware or driver versions, so downstream metrics should be read
against the +/-5 mm run-to-run band rather than expected to match exactly.

If frame count or configuration coverage differs, the usual cause is a motion list that
does not match configs/motions.txt — regeneration must use exactly those 17 motions.

Usage:
    python verify_dataset.py /path/to/regenerated_dir
    python verify_dataset.py /path/to/regenerated_dir --splits ./splits
"""

import argparse
import glob
import os
import sys

import numpy as np

try:
    import h5py
except ImportError:
    sys.exit("h5py is required:  pip install h5py")

# ── canonical facts (see docs/DATASET_CARD.md) ───────────────────────────────
EXPECTED_FRAMES = 5961
MIN_VALID_PATHS = 15          # 'quality15'; result invariant across [1, 300]
N_BANDS, N_RX, N_PATHS, N_TIME = 3, 4, 25, 8
N_SMPLX_JOINTS = 56
SPLIT_SIZES = {"train": 140, "val": 30, "test": 30}

# name -> (per-frame shape suffix, kind)   kind: 'f' float, 'o' object/string
SCHEMA = {
    "body_shape":      ((),                                  "o"),
    "gender":          ((),                                  "o"),
    "sequence_label":  ((),                                  "o"),
    "body_velocity":   ((3,),                                "f"),
    "cir_amplitude":   ((N_BANDS, N_RX, N_PATHS),            "f"),
    "cir_delay":       ((N_BANDS, N_RX, N_PATHS),            "f"),
    "cir_imag":        ((N_BANDS, N_RX, N_PATHS),            "f"),
    "cir_phase":       ((N_BANDS, N_RX, N_PATHS),            "f"),
    "cir_real":        ((N_BANDS, N_RX, N_PATHS),            "f"),
    "cir_valid":       ((N_BANDS, N_RX, N_PATHS),            "f"),
    "cir_time_imag":   ((N_BANDS, N_RX, N_PATHS, N_TIME),    "f"),
    "cir_time_real":   ((N_BANDS, N_RX, N_PATHS, N_TIME),    "f"),
    "path_doppler_hz": ((N_BANDS, N_RX, N_PATHS),            "f"),
    "rssi_dbm":        ((N_BANDS, N_RX),                     "f"),
    "joints_3d":       ((N_SMPLX_JOINTS, 3),                 "f"),
    "smpl_betas":      ((10,),                               "f"),
    "smpl_pose":       ((165,),                              "f"),
    "smpl_trans":      ((3,),                                "f"),
}


class Report:
    def __init__(self):
        self.fail, self.warn, self.ok = [], [], []

    def check(self, cond, msg, warn_only=False):
        if cond:
            self.ok.append(msg)
        elif warn_only:
            self.warn.append(msg)
        else:
            self.fail.append(msg)
        return cond

    def emit(self):
        for m in self.ok:
            print(f"  PASS  {m}")
        for m in self.warn:
            print(f"  WARN  {m}")
        for m in self.fail:
            print(f"  FAIL  {m}")
        print(f"\n{len(self.ok)} passed, {len(self.warn)} warnings, {len(self.fail)} failures")
        if self.fail:
            print("\nRegeneration does not match the reported benchmark. Most common cause:")
            print("the motion list differs from configs/motions.txt — it must be exactly those 17.")
        else:
            print("\nRegeneration matches the reported benchmark structurally. Note that CIR values")
            print("need not be bit-identical across GPUs; read metrics against the +/-5 mm band.")
        return 1 if self.fail else 0


def decode(arr):
    return [x.decode() if isinstance(x, (bytes, np.bytes_)) else str(x) for x in arr]


def load_splits(splits_dir):
    splits = {}
    for name in SPLIT_SIZES:
        path = os.path.join(splits_dir, f"{name}_sequences.txt")
        if not os.path.isfile(path):
            sys.exit(f"missing split file: {path}")
        with open(path, encoding="utf-8") as fh:
            splits[name] = {ln.strip() for ln in fh if ln.strip()}
    return splits


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dataset_dir", help="directory containing your regenerated .h5 chunk files")
    ap.add_argument("--splits", default=os.path.join(os.path.dirname(__file__), "splits"),
                    help="directory holding {train,val,test}_sequences.txt")
    args = ap.parse_args()

    rep = Report()
    files = sorted(glob.glob(os.path.join(args.dataset_dir, "*.h5")))
    if not rep.check(bool(files), f"found {len(files)} HDF5 chunk file(s) in {args.dataset_dir}"):
        return rep.emit()

    splits = load_splits(args.splits)
    for name, expected in SPLIT_SIZES.items():
        rep.check(len(splits[name]) == expected,
                  f"splits/{name}_sequences.txt has {len(splits[name])} keys (expected {expected})")

    overlap = (splits["train"] & splits["val"]) | (splits["train"] & splits["test"]) \
              | (splits["val"] & splits["test"])
    rep.check(not overlap, f"splits are disjoint (overlap: {sorted(overlap)[:5] or 'none'})")

    total = 0
    configs = set()
    nan_hits, low_valid, blank_meta = [], 0, 0

    for fp in files:
        base = os.path.basename(fp)
        with h5py.File(fp, "r") as f:
            missing = [k for k in SCHEMA if k not in f]
            if not rep.check(not missing, f"{base}: all {len(SCHEMA)} datasets present"
                                          + (f" (missing {missing})" if missing else "")):
                continue

            n = f["joints_3d"].shape[0]
            total += n

            for key, (suffix, kind) in SCHEMA.items():
                d = f[key]
                rep.check(d.shape == (n,) + suffix,
                          f"{base}:{key} shape {d.shape} == {(n,) + suffix}")
                if kind == "f":
                    rep.check(np.issubdtype(d.dtype, np.floating),
                              f"{base}:{key} dtype {d.dtype} is floating")
                    arr = d[:]
                    if not np.isfinite(arr).all():
                        nan_hits.append(f"{base}:{key}")

            g, s, l = decode(f["gender"][:]), decode(f["body_shape"][:]), decode(f["sequence_label"][:])
            blank_meta += sum(1 for a, b, c in zip(g, s, l) if not (a and b and c))
            configs.update(f"{a}/{b}/{c}" for a, b, c in zip(g, s, l) if a and b and c)

            cv = f["cir_valid"][:].reshape(n, -1).sum(axis=1)
            low_valid += int((cv < MIN_VALID_PATHS).sum())

    rep.check(total == EXPECTED_FRAMES, f"total frames {total} == {EXPECTED_FRAMES}")
    rep.check(not nan_hits, f"no NaN/Inf in float arrays" + (f" (found in {nan_hits[:3]})" if nan_hits else ""))
    rep.check(blank_meta == 0, f"{blank_meta} frames with blank gender/shape/label (expected 0)")
    rep.check(low_valid == 0,
              f"{low_valid} frames below MIN_VALID_PATHS={MIN_VALID_PATHS} (expected 0 post-filter)")

    expected_configs = splits["train"] | splits["val"] | splits["test"]
    rep.check(len(configs) == 200, f"{len(configs)} distinct sequence configurations (expected 200)")
    rep.check(configs == expected_configs,
              "dataset configurations match splits/ exactly"
              + ("" if configs == expected_configs else
                 f" (only-in-data: {sorted(configs - expected_configs)[:3]}, "
                 f"only-in-splits: {sorted(expected_configs - configs)[:3]})"))

    return rep.emit()


if __name__ == "__main__":
    sys.exit(main())
