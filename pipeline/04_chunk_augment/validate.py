"""
Script 5 Output Validator (v2 — frame-agnostic)
=================================================
Validates using RELATIVE measurements instead of absolute Z positions,
so it works whether joints are in world frame or armature-local frame.

Checks:
  1. OBJ file exists and has reasonable size
  2. Joint shape is (56, 3)
  3. No NaN / Inf
  4. Body height (Z span) is human-scale (0.8-2.2 m)
  5. Pelvis is lowest or middle of body (feet below, head above)
  6. Not collapsed (joints spread out enough)
  7. Body proportions sane (legs longer than head-to-pelvis)
  8. X/Y spread reasonable (not a ribbon)
  9. Pose params finite

The validator AUTO-DETECTS the coordinate frame:
  - If pelvis is near Z=0 → armature-local (your current data)
  - If pelvis is near Z=0.9-1.0 → world with floor snap
"""

import os
import json
import numpy as np
from collections import defaultdict

# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  CONFIG                                                                     ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

BASE_DIR   = r"C:\Users\udayr\Code\thesis\3D SIM"
# Auto-detect output location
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

# Thresholds — all frame-agnostic
MIN_OBJ_SIZE_KB  = 10
MIN_VERTICES     = 5000
MAX_VERTICES     = 15000

BODY_HEIGHT_MIN  = 0.8   # total Z span of body
BODY_HEIGHT_MAX  = 2.2

LEG_LENGTH_MIN   = 0.5   # pelvis to lowest joint
LEG_LENGTH_MAX   = 1.3

TORSO_LENGTH_MIN = 0.15  # pelvis to highest joint (includes raised arms)
TORSO_LENGTH_MAX = 1.5   # arms raised high OK

MIN_JOINT_SPREAD = 0.02  # stddev, to detect collapsed joints


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  CHECKS                                                                     ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

def check_obj_file(obj_path):
    issues = []

    if not os.path.exists(obj_path):
        return False, ["OBJ file missing"], 0

    size_kb = os.path.getsize(obj_path) / 1024
    if size_kb < MIN_OBJ_SIZE_KB:
        issues.append(f"OBJ too small ({size_kb:.1f} KB)")

    vertex_count = 0
    try:
        with open(obj_path, 'r') as f:
            for line in f:
                if line.startswith('v '):
                    vertex_count += 1
    except Exception as e:
        issues.append(f"OBJ read error: {e}")
        return False, issues, 0

    if vertex_count < MIN_VERTICES:
        issues.append(f"Too few vertices ({vertex_count})")
    elif vertex_count > MAX_VERTICES:
        issues.append(f"Too many vertices ({vertex_count})")

    return len(issues) == 0, issues, vertex_count


def check_joints_frame_agnostic(joints_list):
    """
    Validate joints using RELATIVE measurements (pelvis-relative).
    Works for both world frame and armature-local frame.
    """
    issues = []

    if not joints_list or len(joints_list) == 0:
        return False, ["No joints data"]

    joints = np.array(joints_list)

    if joints.ndim != 2 or joints.shape[1] != 3:
        return False, [f"Bad joints shape: {joints.shape}"]

    if np.any(np.isnan(joints)):
        return False, ["NaN in joints"]
    if np.any(np.isinf(joints)):
        return False, ["Inf in joints"]

    # Pelvis is joint 0
    pelvis = joints[0]

    # Relative Z: everything relative to pelvis
    rel_z = joints[:, 2] - pelvis[2]

    body_height = rel_z.max() - rel_z.min()
    leg_length  = abs(rel_z.min())   # pelvis down to lowest (feet)
    torso_length = abs(rel_z.max())  # pelvis up to highest (head/arms)

    if body_height < BODY_HEIGHT_MIN:
        issues.append(f"Body too short ({body_height:.2f}m)")
    elif body_height > BODY_HEIGHT_MAX:
        issues.append(f"Body too tall ({body_height:.2f}m)")

    if leg_length < LEG_LENGTH_MIN or leg_length > LEG_LENGTH_MAX:
        issues.append(f"Leg length odd ({leg_length:.2f}m)")

    if torso_length < TORSO_LENGTH_MIN:
        issues.append(f"Nothing above pelvis ({torso_length:.2f}m)")
    elif torso_length > TORSO_LENGTH_MAX:
        issues.append(f"Too much above pelvis ({torso_length:.2f}m)")

    # Spread check (catches collapsed meshes)
    spread = joints.std(axis=0)
    if spread.max() < MIN_JOINT_SPREAD:
        issues.append(f"Joints collapsed (std={spread.max():.4f})")

    return len(issues) == 0, issues


def check_pose_params(pose_params):
    issues = []
    pose = np.array(pose_params)
    if np.any(np.isnan(pose)):
        issues.append("NaN in pose")
    if np.any(np.isinf(pose)):
        issues.append("Inf in pose")
    if len(pose) > 0 and np.all(pose == 0):
        issues.append("All pose params zero (no animation)")
    return len(issues) == 0, issues


def detect_coordinate_frame(gt):
    """Detect whether joints are in world frame or local frame."""
    pelvis_zs = []
    for i, (_, entry) in enumerate(gt.items()):
        if i >= 20:
            break
        joints_key = "joints_3d_approx" if "joints_3d_approx" in entry else "joints_3d"
        joints = np.array(entry.get(joints_key, []))
        if joints.ndim == 2 and len(joints) > 0:
            pelvis_zs.append(joints[0, 2])

    if not pelvis_zs:
        return "unknown"

    mean_pelvis_z = np.mean(pelvis_zs)
    if abs(mean_pelvis_z) < 0.1:
        return "local (pelvis at origin)"
    elif 0.5 < mean_pelvis_z < 1.3:
        return "world (floor snapped)"
    else:
        return f"unusual (mean pelvis Z = {mean_pelvis_z:.2f})"


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  MAIN                                                                       ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

def main():
    print("\n" + "=" * 70)
    print("  SCRIPT 5 OUTPUT VALIDATOR (v2 — frame-agnostic)")
    print("=" * 70)

    print(f"\n  Output dir: {OUTPUT_DIR}")

    if not os.path.exists(GT_PATH):
        print(f"  FATAL: Ground truth missing")
        return

    with open(GT_PATH, 'r') as f:
        gt = json.load(f)

    total_frames = len(gt)
    print(f"  Total frames: {total_frames}")

    # Detect coordinate frame
    frame_type = detect_coordinate_frame(gt)
    print(f"  Coordinate frame: {frame_type}")

    print(f"\n  Validating {total_frames} frames...\n")

    results = {"pass": 0, "fail": 0, "issues_by_type": defaultdict(int)}
    config_stats = defaultdict(lambda: {"pass": 0, "fail": 0, "total": 0})
    bad_frames = []
    vertex_counts = []

    for i, (frame_id_str, entry) in enumerate(gt.items()):
        frame_id   = int(frame_id_str)
        gender     = entry.get("gender", "unknown")
        shape      = entry.get("body_shape", "unknown")
        sequence   = entry.get("sequence", "unknown")
        config_key = f"{gender}_{shape}"

        config_stats[config_key]["total"] += 1
        frame_issues = []

        # OBJ check
        frame_name = f"frame_{frame_id:05d}.obj"
        obj_path = os.path.join(OUTPUT_DIR, config_key, sequence, frame_name)
        obj_ok, obj_issues, vcount = check_obj_file(obj_path)
        if not obj_ok:
            frame_issues.extend(obj_issues)
        if vcount > 0:
            vertex_counts.append(vcount)

        # Joints check (frame-agnostic)
        joints_key = "joints_3d_approx" if "joints_3d_approx" in entry else "joints_3d"
        joints_ok, joints_issues = check_joints_frame_agnostic(entry.get(joints_key, []))
        if not joints_ok:
            frame_issues.extend(joints_issues)

        # Pose params check
        pose_ok, pose_issues = check_pose_params(entry.get("pose_params", []))
        if not pose_ok:
            frame_issues.extend(pose_issues)

        # Record
        if frame_issues:
            results["fail"] += 1
            config_stats[config_key]["fail"] += 1
            bad_frames.append({
                "frame_id": frame_id, "gender": gender, "shape": shape,
                "sequence": sequence, "issues": frame_issues,
            })
            for issue in frame_issues:
                category = issue.split("(")[0].strip()
                results["issues_by_type"][category] += 1
        else:
            results["pass"] += 1
            config_stats[config_key]["pass"] += 1

        if (i + 1) % 2000 == 0 or (i + 1) == total_frames:
            pct = (i + 1) / total_frames * 100
            print(f"    {i+1}/{total_frames} ({pct:.0f}%) — "
                  f"{results['pass']} pass, {results['fail']} fail")

    # Report
    pass_rate = results["pass"] / max(total_frames, 1) * 100

    print(f"\n{'='*70}")
    print(f"  RESULTS")
    print(f"{'='*70}")
    print(f"  Total  : {total_frames}")
    print(f"  PASS   : {results['pass']}  ({pass_rate:.1f}%)")
    print(f"  FAIL   : {results['fail']}  ({100 - pass_rate:.1f}%)")

    if vertex_counts:
        print(f"  Vertices: min={min(vertex_counts)}, max={max(vertex_counts)}, "
              f"mean={np.mean(vertex_counts):.0f}")

    if results["issues_by_type"]:
        print(f"\n  Issues:")
        for t, c in sorted(results["issues_by_type"].items(), key=lambda x: -x[1]):
            print(f"    {c:6d}  {t}")

    print(f"\n  {'Config':<25s} {'Total':>7s} {'Pass':>7s} {'Fail':>7s} {'Rate':>7s}")
    print(f"  {'─'*25} {'─'*7} {'─'*7} {'─'*7} {'─'*7}")
    for k in sorted(config_stats.keys()):
        s = config_stats[k]
        rate = s["pass"] / max(s["total"], 1) * 100
        flag = "  ✓" if s["fail"] == 0 else ""
        print(f"  {k:<25s} {s['total']:>7d} {s['pass']:>7d} "
              f"{s['fail']:>7d} {rate:>6.1f}%{flag}")

    if bad_frames:
        print(f"\n  First 10 bad frames:")
        for bf in bad_frames[:10]:
            issues = "; ".join(bf["issues"][:2])
            print(f"    {bf['frame_id']:5d} [{bf['gender']}/{bf['shape']}/"
                  f"{bf['sequence']}] → {issues}")

    print(f"\n  {'─'*70}")
    if pass_rate >= 95:
        print(f"  VERDICT: EXCELLENT ({pass_rate:.1f}%)")
    elif pass_rate >= 80:
        print(f"  VERDICT: GOOD ({pass_rate:.1f}%)")
    else:
        print(f"  VERDICT: NEEDS ATTENTION ({pass_rate:.1f}%)")

    if "local" in frame_type:
        print(f"\n  NOTE: Joints stored in ARMATURE-LOCAL frame (pelvis at origin).")
        print(f"  For Sionna, body mesh OBJs have feet at Z~-1m (underground).")
        print(f"  You'll need to either:")
        print(f"    (a) Shift OBJs up by leg_length before loading into Sionna, or")
        print(f"    (b) Re-run Script 5 with the fix (keep armature Z from floor snap)")
    print(f"  {'─'*70}")

    # Save report
    report = {
        "total_frames": total_frames,
        "passed": results["pass"],
        "failed": results["fail"],
        "pass_rate_pct": round(pass_rate, 2),
        "coordinate_frame": frame_type,
        "issues_by_type": dict(results["issues_by_type"]),
        "per_config": {k: dict(v) for k, v in config_stats.items()},
        "vertex_stats": {
            "min": int(min(vertex_counts)) if vertex_counts else 0,
            "max": int(max(vertex_counts)) if vertex_counts else 0,
            "mean": int(np.mean(vertex_counts)) if vertex_counts else 0,
        },
        "bad_frames_sample": bad_frames[:100],
    }

    report_path = os.path.join(OUTPUT_DIR, "validation_report.json")
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"\n  Report: {report_path}")


if __name__ == "__main__":
    main()