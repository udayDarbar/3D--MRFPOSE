"""
Filter Good Frames & Build Clean Manifest
===========================================
Takes the 17,916 generated frames, re-runs the same frame-agnostic
validation, and extracts only the passing frames into a clean manifest.

Outputs (written to OUTPUT_DIR):
  - filtered_manifest.json      : per-frame dict with path + ground truth
  - filtered_ground_truth.json  : same format as original GT but only good frames
  - good_obj_paths.txt          : plain list of OBJ paths (one per line) for Sionna
  - split_train.json            : 70% train split
  - split_val.json              : 15% val split
  - split_test.json             : 15% test split

The splits are STRATIFIED by (gender, shape, activity) so each split has
balanced representation. They're shuffled with a fixed seed for reproducibility.

USAGE: python filter_good_frames.py
"""

import os
import json
import random
import numpy as np
from collections import defaultdict

# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  CONFIG                                                                     ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

BASE_DIR = r"C:\Users\udayr\Code\thesis\3D SIM"
CANDIDATE_OUTPUTS = [
    os.path.join(BASE_DIR, "A Room model creation", "frames_output_scaled"),
    os.path.join(BASE_DIR, "frames_output_scaled"),
]
OUTPUT_DIR = None
for candidate in CANDIDATE_OUTPUTS:
    if os.path.isdir(candidate):
        OUTPUT_DIR = candidate
        break

if OUTPUT_DIR is None:
    print("ERROR: Could not find frames_output_scaled folder")
    exit(1)

GT_PATH = os.path.join(OUTPUT_DIR, "ground_truth.json")

# Train/val/test split ratios
SPLIT_TRAIN = 0.70
SPLIT_VAL   = 0.15
SPLIT_TEST  = 0.15
RANDOM_SEED = 42

# Same thresholds as validator v2
BODY_HEIGHT_MIN  = 0.8
BODY_HEIGHT_MAX  = 2.2
LEG_LENGTH_MIN   = 0.5
LEG_LENGTH_MAX   = 1.3
TORSO_LENGTH_MIN = 0.15
TORSO_LENGTH_MAX = 1.5
MIN_OBJ_SIZE_KB  = 10
MIN_VERTICES     = 5000
MAX_VERTICES     = 15000
MIN_JOINT_SPREAD = 0.02


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  VALIDATION (same logic as v2 validator)                                   ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

def is_frame_good(obj_path, entry):
    """Return True if frame passes all checks."""
    # OBJ check
    if not os.path.exists(obj_path):
        return False
    if os.path.getsize(obj_path) / 1024 < MIN_OBJ_SIZE_KB:
        return False

    # Joints check
    joints_key = "joints_3d_approx" if "joints_3d_approx" in entry else "joints_3d"
    joints_list = entry.get(joints_key, [])
    if not joints_list:
        return False

    joints = np.array(joints_list)
    if joints.ndim != 2 or joints.shape[1] != 3:
        return False
    if np.any(np.isnan(joints)) or np.any(np.isinf(joints)):
        return False

    pelvis = joints[0]
    rel_z  = joints[:, 2] - pelvis[2]
    body_height = rel_z.max() - rel_z.min()
    leg_length  = abs(rel_z.min())
    torso_length = abs(rel_z.max())

    if not (BODY_HEIGHT_MIN <= body_height <= BODY_HEIGHT_MAX):
        return False
    if not (LEG_LENGTH_MIN <= leg_length <= LEG_LENGTH_MAX):
        return False
    if not (TORSO_LENGTH_MIN <= torso_length <= TORSO_LENGTH_MAX):
        return False
    if joints.std(axis=0).max() < MIN_JOINT_SPREAD:
        return False

    # Pose params check
    pose = np.array(entry.get("pose_params", []))
    if len(pose) == 0:
        return False
    if np.any(np.isnan(pose)) or np.any(np.isinf(pose)):
        return False
    if np.all(pose == 0):
        return False

    return True


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  STRATIFIED SPLIT                                                           ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

def stratified_split(frames, train_ratio, val_ratio, seed=42):
    """
    Split frames into train/val/test while balancing across
    (gender, shape, activity) combinations.
    """
    random.seed(seed)

    # Group by stratum key
    strata = defaultdict(list)
    for f in frames:
        key = (f["gender"], f["body_shape"], f["activity"])
        strata[key].append(f)

    train, val, test = [], [], []
    for key, group in strata.items():
        random.shuffle(group)
        n = len(group)
        n_train = int(n * train_ratio)
        n_val   = int(n * val_ratio)
        train.extend(group[:n_train])
        val.extend(group[n_train:n_train + n_val])
        test.extend(group[n_train + n_val:])

    random.shuffle(train)
    random.shuffle(val)
    random.shuffle(test)
    return train, val, test


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  MAIN                                                                       ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

def main():
    print("\n" + "=" * 70)
    print("  FILTER GOOD FRAMES & BUILD MANIFEST")
    print("=" * 70)
    print(f"\n  Output dir: {OUTPUT_DIR}")

    if not os.path.exists(GT_PATH):
        print("  FATAL: ground_truth.json missing")
        return

    print(f"  Loading ground truth...")
    with open(GT_PATH, 'r') as f:
        gt = json.load(f)
    print(f"  Total frames: {len(gt)}")

    # ── Filter ──
    print(f"\n  Filtering...")

    good_frames    = []     # list of dicts with path + ground truth
    filtered_gt    = {}     # same format as original GT
    good_paths     = []     # plain OBJ paths

    stats = defaultdict(int)

    for i, (frame_id_str, entry) in enumerate(gt.items()):
        frame_id   = int(frame_id_str)
        gender     = entry.get("gender", "unknown")
        shape      = entry.get("body_shape", "unknown")
        sequence   = entry.get("sequence", "unknown")
        activity   = entry.get("activity", "unknown")
        config_key = f"{gender}_{shape}"

        frame_name = f"frame_{frame_id:05d}.obj"
        obj_path   = os.path.join(OUTPUT_DIR, config_key, sequence, frame_name)

        if not is_frame_good(obj_path, entry):
            stats["rejected"] += 1
            continue

        stats["accepted"] += 1

        # Record with clean structure for the training pipeline
        record = {
            "frame_id":     frame_id,
            "obj_path":     obj_path,
            "obj_rel_path": os.path.relpath(obj_path, OUTPUT_DIR),
            "gender":       gender,
            "body_shape":   shape,
            "sequence":     sequence,
            "activity":     activity,
            "betas":        entry["betas"],
            "pose_params":  entry["pose_params"],
            "joints_3d":    entry.get("joints_3d_approx", entry.get("joints_3d", [])),
            "translation":  entry.get("translation", [0.0, 0.0, 0.0]),
            "fps":          entry.get("fps", 30.0),
            "amass_file":   entry.get("amass_file", ""),
            "amass_frame":  entry.get("amass_frame", 0),
        }
        good_frames.append(record)
        filtered_gt[str(frame_id)] = entry
        good_paths.append(obj_path)

        if (i + 1) % 2000 == 0 or (i + 1) == len(gt):
            print(f"    {i+1}/{len(gt)} — {stats['accepted']} good, {stats['rejected']} bad")

    print(f"\n  Filtering complete:")
    print(f"    Accepted: {stats['accepted']}")
    print(f"    Rejected: {stats['rejected']}")
    print(f"    Pass rate: {stats['accepted']/len(gt)*100:.1f}%")

    if stats["accepted"] == 0:
        print("  FATAL: no good frames, nothing to write")
        return

    # ── Write filtered manifest ──
    manifest_path = os.path.join(OUTPUT_DIR, "filtered_manifest.json")
    print(f"\n  Writing {manifest_path}...")
    with open(manifest_path, 'w') as f:
        json.dump({
            "total_frames":   len(good_frames),
            "source_total":   len(gt),
            "pass_rate_pct":  round(stats["accepted"]/len(gt)*100, 2),
            "coordinate_frame": "armature-local (pelvis at origin)",
            "note": "OBJ files have feet at ~Z=-1m. Shift up by |min(z)| at load time for Sionna.",
            "frames":         good_frames,
        }, f, indent=2)

    # ── Write filtered GT (drop-in replacement for old GT) ──
    fgt_path = os.path.join(OUTPUT_DIR, "filtered_ground_truth.json")
    with open(fgt_path, 'w') as f:
        json.dump(filtered_gt, f)
    print(f"  Writing {fgt_path} ({len(filtered_gt)} frames)")

    # ── Write plain OBJ path list for Sionna iteration ──
    paths_txt = os.path.join(OUTPUT_DIR, "good_obj_paths.txt")
    with open(paths_txt, 'w') as f:
        for p in good_paths:
            f.write(p + "\n")
    print(f"  Writing {paths_txt}")

    # ── Train/val/test split ──
    print(f"\n  Creating stratified train/val/test split "
          f"({int(SPLIT_TRAIN*100)}/{int(SPLIT_VAL*100)}/{int(SPLIT_TEST*100)})...")
    train, val, test = stratified_split(good_frames, SPLIT_TRAIN, SPLIT_VAL,
                                         seed=RANDOM_SEED)

    for name, subset in [("train", train), ("val", val), ("test", test)]:
        out = os.path.join(OUTPUT_DIR, f"split_{name}.json")
        with open(out, 'w') as f:
            json.dump({
                "split":       name,
                "n_frames":    len(subset),
                "seed":        RANDOM_SEED,
                "frames":      subset,
            }, f, indent=2)
        print(f"    {name}: {len(subset)} frames → {out}")

    # ── Summary by stratum ──
    print(f"\n  Distribution by (gender × shape):")
    config_stats = defaultdict(int)
    for f in good_frames:
        config_stats[f"{f['gender']}_{f['body_shape']}"] += 1

    print(f"  {'Config':<25s} {'Frames':>8s}")
    print(f"  {'─'*25} {'─'*8}")
    for k in sorted(config_stats.keys()):
        print(f"  {k:<25s} {config_stats[k]:>8d}")

    # Activity distribution
    print(f"\n  Distribution by activity:")
    act_stats = defaultdict(int)
    for f in good_frames:
        act_stats[f["activity"]] += 1
    for a in sorted(act_stats.keys()):
        print(f"    {a:<15s} {act_stats[a]:>6d}")

    # ── Example record ──
    print(f"\n  Example manifest record (frame {good_frames[0]['frame_id']}):")
    ex = good_frames[0]
    print(f"    frame_id      : {ex['frame_id']}")
    print(f"    obj_rel_path  : {ex['obj_rel_path']}")
    print(f"    gender/shape  : {ex['gender']}/{ex['body_shape']}")
    print(f"    sequence      : {ex['sequence']}")
    print(f"    activity      : {ex['activity']}")
    print(f"    betas         : {ex['betas'][:3]}... ({len(ex['betas'])} values)")
    print(f"    pose_params   : ({len(ex['pose_params'])} values)")
    print(f"    joints_3d     : ({len(ex['joints_3d'])}, 3)")

    print(f"\n{'='*70}")
    print(f"  DONE. Feed filtered_manifest.json or split_*.json to your pipeline.")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    main()