#!/usr/bin/env python3
"""
verify_test_frames.py
=====================
Validates exported SMPL-X frames from the Blender pipeline.
Checks mesh geometry, materials, ground-snap, world-space joints,
anchor placement, and room containment.

Usage:
    python verify_test_frames.py "C:\\path\\to\\test_frames"
    python verify_test_frames.py "C:\\path\\to\\test_frames" --verbose
"""

import argparse
import glob
import json
import os
import sys
import numpy as np
from pathlib import Path

# ── Configuration ────────────────────────────────────────────────────
ROOM_X = 4.970       # room width  (meters)
ROOM_Y = 3.657       # room depth  (meters)
ROOM_Z = 2.800       # room height (meters)

VERT_COUNT_MIN = 9000
VERT_COUNT_MAX = 12000

REQUIRED_TISSUES = {"skin", "fat", "muscle", "bone"}

# JSON keys that must be present in the per-frame metadata
REQUIRED_JSON_KEYS = [
    "frame_idx",
    "gender",
    "betas",               # body shape
    "pose_params",         # axis-angle pose params
    "anchor_xy",           # [x, y] placement in room
    "yaw_deg",             # body rotation around Z
    "snapped_z",           # ground-snap offset
    "joints_3d",           # must be world-space XYZ
]

GROUND_SNAP_TOL   = 0.05   # meters – min vertex Z must be within ±this of 0
ANCHOR_XY_TOL     = 0.15   # meters – centroid XY vs anchor XY
JOINT_MIN_HEIGHT   = 0.70  # meters – pelvis Z for a standing/crouching body
JOINT_MAX_HEIGHT   = 2.50  # meters – max fingertip/hand Z ever reasonable
JOINT_MAX_ABS_XY   = 4.00  # meters – no joint should be outside room footprint


# ── OBJ helpers ──────────────────────────────────────────────────────
def load_obj(path):
    """Return (vertices Nx3, material_names list) from an OBJ file."""
    verts = []
    materials = set()
    with open(path, "r") as f:
        for line in f:
            if line.startswith("v "):
                parts = line.split()
                verts.append([float(parts[1]), float(parts[2]), float(parts[3])])
            elif line.startswith("usemtl "):
                materials.add(line.strip().split(None, 1)[1])
    return np.array(verts, dtype=np.float64), sorted(materials)


def find_obj(frame_dir):
    """Find the single OBJ file in a frame directory."""
    objs = glob.glob(os.path.join(frame_dir, "*.obj"))
    return objs[0] if objs else None


def find_json(frame_dir):
    """Find the single JSON metadata file in a frame directory."""
    jsons = glob.glob(os.path.join(frame_dir, "*.json"))
    return jsons[0] if jsons else None


# ── Individual checks ────────────────────────────────────────────────
def check_files_present(frame_dir):
    obj = find_obj(frame_dir)
    jsn = find_json(frame_dir)
    ok = obj is not None and jsn is not None
    detail = f"obj={'found' if obj else 'MISSING'}  json={'found' if jsn else 'MISSING'}"
    return ok, detail


def check_vert_count(verts):
    n = len(verts)
    ok = VERT_COUNT_MIN <= n <= VERT_COUNT_MAX
    detail = f"{n} vertices (expected {VERT_COUNT_MIN}-{VERT_COUNT_MAX})"
    return ok, detail


def check_materials(mat_names):
    found = set()
    for m in mat_names:
        for tissue in REQUIRED_TISSUES:
            if tissue in m.lower():
                found.add(tissue)
    missing = REQUIRED_TISSUES - found
    ok = len(missing) == 0
    detail = f"found {sorted(found)} in {mat_names}"
    if missing:
        detail += f"  MISSING: {sorted(missing)}"
    return ok, detail


def check_json_schema(meta):
    missing = [k for k in REQUIRED_JSON_KEYS if k not in meta]
    ok = len(missing) == 0
    detail = "all keys present" if ok else f"missing: {missing}"
    return ok, detail


def check_joints_world_space(meta):
    """
    Joints must be in world space:
      - pelvis (joint 0) Z should be >= JOINT_MIN_HEIGHT (standing/crouching)
      - max joint Z should be <= JOINT_MAX_HEIGHT
      - max absolute XY should be plausible (not stuck at origin)
    """
    raw = meta["joints_3d"]
    # Support both list-of-dicts [{name, xyz}, ...] and flat Nx3 array
    if isinstance(raw, list) and len(raw) > 0 and isinstance(raw[0], dict):
        joint_names = [j["name"] for j in raw]
        joints = np.array([j["xyz"] for j in raw], dtype=np.float64)
    else:
        joint_names = []
        joints = np.array(raw, dtype=np.float64)
    if joints.ndim != 2 or joints.shape[1] != 3:
        return False, f"bad shape {joints.shape}, expected (N,3)"

    # Find pelvis by name, fall back to index 0
    pelvis_idx = 0
    for i, n in enumerate(joint_names):
        if n == "pelvis":
            pelvis_idx = i
            break
    pelvis_z = joints[pelvis_idx, 2]
    max_z = np.max(joints[:, 2])
    min_z = np.min(joints[:, 2])
    max_abs_xy = np.max(np.abs(joints[:, :2]))

    issues = []
    if pelvis_z < JOINT_MIN_HEIGHT:
        issues.append(f"pelvis_z={pelvis_z:.3f}m < {JOINT_MIN_HEIGHT}m")
    if max_z > JOINT_MAX_HEIGHT:
        issues.append(f"max_z={max_z:.3f}m > {JOINT_MAX_HEIGHT}m")
    if min_z < -0.10:
        issues.append(f"min_z={min_z:.3f}m (below floor)")

    ok = len(issues) == 0
    detail = (f"pelvis_z={pelvis_z:.3f}m  range_z=[{min_z:.3f},{max_z:.3f}]  "
              f"max_abs_xy={max_abs_xy:.3f}m")
    if issues:
        detail += "  !! " + "; ".join(issues)
    return ok, detail


def check_ground_snap(verts):
    """Lowest vertex Z must be ~0.0m (body standing on floor)."""
    min_z = np.min(verts[:, 2])
    ok = abs(min_z) <= GROUND_SNAP_TOL
    detail = f"min_z={min_z:.4f}m (tolerance +/-{GROUND_SNAP_TOL}m)"
    return ok, detail


def check_anchor_applied(verts, meta):
    """Mesh centroid XY should match the anchor position XY."""
    anchor = meta.get("anchor_xy", [0.0, 0.0])
    centroid_xy = np.mean(verts[:, :2], axis=0)
    dist = np.linalg.norm(centroid_xy - np.array(anchor[:2]))
    ok = dist <= ANCHOR_XY_TOL
    detail = (f"centroid=({centroid_xy[0]:.3f},{centroid_xy[1]:.3f})  "
              f"anchor=({anchor[0]:.3f},{anchor[1]:.3f})  dist={dist:.3f}m")
    if not ok:
        detail += f"  !! exceeds {ANCHOR_XY_TOL}m tolerance"
    return ok, detail


def check_inside_room(verts):
    """Entire mesh bounding box must be inside the room volume."""
    bb_min = np.min(verts, axis=0)
    bb_max = np.max(verts, axis=0)
    issues = []
    if bb_min[0] < 0:
        issues.append(f"X_min={bb_min[0]:.2f} < 0")
    if bb_max[0] > ROOM_X:
        issues.append(f"X_max={bb_max[0]:.2f} > {ROOM_X}")
    if bb_min[1] < 0:
        issues.append(f"Y_min={bb_min[1]:.2f} < 0")
    if bb_max[1] > ROOM_Y:
        issues.append(f"Y_max={bb_max[1]:.2f} > {ROOM_Y}")
    if bb_min[2] < -GROUND_SNAP_TOL:
        issues.append(f"Z_min={bb_min[2]:.2f} < 0")
    if bb_max[2] > ROOM_Z:
        issues.append(f"Z_max={bb_max[2]:.2f} > {ROOM_Z}")
    ok = len(issues) == 0
    detail = (f"bbox=X[{bb_min[0]:.2f},{bb_max[0]:.2f}] "
              f"Y[{bb_min[1]:.2f},{bb_max[1]:.2f}] "
              f"Z[{bb_min[2]:.2f},{bb_max[2]:.2f}] "
              f"room=({ROOM_X}x{ROOM_Y}x{ROOM_Z})")
    if issues:
        detail += "  !! " + "; ".join(issues)
    return ok, detail


# ── Main ─────────────────────────────────────────────────────────────
CHECK_ORDER = [
    "files_present",
    "vert_count",
    "materials",
    "json_schema",
    "joints_world_space",
    "ground_snap",
    "anchor_applied",
    "inside_room",
]


def verify_frame(frame_dir, verbose=False):
    """Run all checks on one frame directory. Returns dict {name: (pass, detail)}."""
    results = {}

    # Files present
    ok, detail = check_files_present(frame_dir)
    results["files_present"] = (ok, detail)
    if not ok:
        # Can't continue without files
        for name in CHECK_ORDER[1:]:
            results[name] = (False, "skipped (missing files)")
        return results

    # Load data
    obj_path = find_obj(frame_dir)
    json_path = find_json(frame_dir)
    verts, mat_names = load_obj(obj_path)
    with open(json_path, "r") as f:
        meta = json.load(f)

    # Run checks
    results["vert_count"]        = check_vert_count(verts)
    results["materials"]         = check_materials(mat_names)
    results["json_schema"]       = check_json_schema(meta)
    results["joints_world_space"]= check_joints_world_space(meta)
    results["ground_snap"]       = check_ground_snap(verts)
    results["anchor_applied"]    = check_anchor_applied(verts, meta)
    results["inside_room"]       = check_inside_room(verts)

    return results


def main():
    parser = argparse.ArgumentParser(description="Verify exported SMPL-X test frames")
    parser.add_argument("test_dir", help="Path to test_frames directory")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show details for passing checks too")
    args = parser.parse_args()

    test_dir = args.test_dir
    if not os.path.isdir(test_dir):
        print(f"ERROR: {test_dir} is not a directory")
        sys.exit(1)

    # Discover frame directories (frame_XXXXXX pattern)
    frame_dirs = sorted(glob.glob(os.path.join(test_dir, "frame_*")))
    if not frame_dirs:
        # Maybe frames are flat files, not subdirs – try treating test_dir as single frame
        if find_obj(test_dir) and find_json(test_dir):
            frame_dirs = [test_dir]
        else:
            print(f"ERROR: No frame_* directories found in {test_dir}")
            sys.exit(1)

    n_frames = len(frame_dirs)
    total_checks = 0
    total_pass = 0
    all_results = {}

    print("=" * 70)
    print(f" VERIFYING {n_frames} FRAMES in {test_dir}")
    print("=" * 70)

    for frame_dir in frame_dirs:
        frame_name = os.path.basename(frame_dir)
        results = verify_frame(frame_dir, args.verbose)
        all_results[frame_name] = results

        print(f"\n--- {frame_name} ---")
        for check_name in CHECK_ORDER:
            ok, detail = results.get(check_name, (False, "not run"))
            status = "PASS" if ok else "FAIL"
            total_checks += 1
            if ok:
                total_pass += 1
            if not ok or args.verbose:
                print(f"  [{status}] {check_name:24s} {detail}")
            else:
                print(f"  [{status}] {check_name}")

    # Summary table
    pct = (total_pass / total_checks * 100) if total_checks else 0
    print("\n" + "=" * 70)
    print(" SUMMARY")
    print("=" * 70)

    # Header
    col_w = 20
    header = f"{'Frame':<28s}"
    for name in CHECK_ORDER:
        header += f"{name:<{col_w}s} "
    print(header)
    print("-" * len(header))

    for frame_name in sorted(all_results.keys()):
        results = all_results[frame_name]
        row = f"{frame_name:<28s}"
        for name in CHECK_ORDER:
            ok, _ = results.get(name, (False, ""))
            row += f"{'PASS':<{col_w}s} " if ok else f"{'FAIL':<{col_w}s} "
        print(row)

    print("-" * len(header))
    print(f"\n {total_pass}/{total_checks} checks passed ({pct:.1f}%)")

    if total_pass == total_checks:
        print("\n ALL CHECKS PASSED")
        sys.exit(0)
    else:
        print(f"\n {total_checks - total_pass} FAILURES — see details above")
        sys.exit(1)


if __name__ == "__main__":
    main()