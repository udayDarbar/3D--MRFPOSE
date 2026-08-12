"""
Script 5 — SCALED Dataset Generation (Blender Scripting Tab)
=============================================================
Generates 10,000+ frames by combining:
  - 3 genders  (female, male, neutral)
  - 4 body shapes per gender  (thin, average, heavy, tall)
  - ~40+ AMASS motion sequences  (auto-scanned from CMU, ACCAD, GRAB)

PREREQUISITES:
  - Scripts 1-3 already run (room mesh with RF materials in scene)
  - SMPL-X Blender add-on installed with model files for all 3 genders
  - script4_final.py in the same folder (C:\\Users\\udayr\\Code\\thesis\\3D SIM)
    OR paste Script 4 code into a Blender text block

CONFIRMED:
  - Gender via window_manager.smplx_tool.smplx_gender
  - Object names: SMPLX-mesh-{gender} / SMPLX-lh-{gender}
  - All 3 genders work: female 1.657m, male 1.791m, neutral 1.719m
  - Floor snap via addon operator
  - 56 armature bones per body

Output:
  frames_output_scaled/<gender>_<shape>/<sequence>/frame_XXXXX.obj
  frames_output_scaled/ground_truth.json
  frames_output_scaled/manifest.json
"""

import bpy, os, json, math, random, time, sys
import numpy as np
from mathutils import Vector

# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  IMPORT SCRIPT 4                                                            ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

BASE_DIR = r"C:\Users\udayr\Code\thesis\3D SIM\A Room model creation"
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from script4_final import setup_body_for_gender, BODY_ORIGIN
    print("  Imported script4_final module")
except ImportError:
    print("  Could not import script4_final.py — using inline fallback")

    # ── Inline fallback (identical logic to Script 4) ──────────────────────
    BODY_ORIGIN = (0.0, 0.0, 0.0)

    TISSUE_PROPS = {
        "skin":   (38.0,  1.46, 34.0,  3.30, 17.0,  15.1,  0.002),
        "fat":    ( 5.28, 0.10,  5.17, 0.18,  4.50,  0.81,  0.008),
        "muscle": (52.7,  1.74, 51.0,  3.54, 39.8,  14.2,  0.060),
        "bone":   (13.1,  0.09, 12.7,  0.16, 11.3,   0.60, 0.015),
    }
    TISSUE_COLORS = {
        "skin":   (0.95, 0.78, 0.65, 1.0),
        "fat":    (0.95, 0.90, 0.60, 1.0),
        "muscle": (0.80, 0.30, 0.28, 1.0),
        "bone":   (0.90, 0.88, 0.84, 1.0),
    }

    def make_tissue_material(tissue_name):
        mat_name = f"rf_tissue_{tissue_name}"
        if mat_name in bpy.data.materials:
            return bpy.data.materials[mat_name]
        mat = bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = TISSUE_COLORS[tissue_name]
            bsdf.inputs["Roughness"].default_value = 0.80
        props = TISSUE_PROPS[tissue_name]
        mat["eps_2g4"]     = props[0]; mat["sigma_2g4"]   = props[1]
        mat["eps_5g"]      = props[2]; mat["sigma_5g"]    = props[3]
        mat["eps_60g"]     = props[4]; mat["sigma_60g"]   = props[5]
        mat["thickness_m"] = props[6]; mat["tissue_type"] = tissue_name
        return mat

    def assign_tissue_materials(body_obj, gender):
        body_obj.data.materials.clear()
        for tissue in ["skin", "fat", "muscle", "bone"]:
            body_obj.data.materials.append(make_tissue_material(tissue))
        body_obj["rf_role"]       = "human_body"
        body_obj["tissue_layers"] = "skin,fat,muscle,bone"
        body_obj["gender"]        = gender

    def delete_all_smplx():
        if bpy.context.active_object and bpy.context.active_object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        to_remove = [o for o in bpy.context.scene.objects
                     if 'smpl' in o.name.lower() or o.get('rf_role') == 'human_body']
        if not to_remove:
            return
        bpy.ops.object.select_all(action='DESELECT')
        for o in to_remove:
            o.select_set(True)
        bpy.ops.object.delete()

    def setup_body_for_gender(gender):
        print(f"\n  Setting up SMPL-X body: {gender.upper()}")
        delete_all_smplx()

        # Set gender via window_manager (CONFIRMED FIX)
        wm = bpy.context.window_manager
        if not hasattr(wm, 'smplx_tool'):
            print("    FATAL: window_manager.smplx_tool not found!")
            return None, None
        wm.smplx_tool.smplx_gender = gender

        before = set(obj.name for obj in bpy.context.scene.objects)
        try:
            bpy.ops.scene.smplx_add_gender()
        except Exception as e:
            print(f"    Body creation failed: {e}")
            return None, None
        after = set(obj.name for obj in bpy.context.scene.objects)
        new_names = after - before

        mesh_obj = bpy.data.objects.get(f"SMPLX-mesh-{gender}")
        arm_obj  = bpy.data.objects.get(f"SMPLX-lh-{gender}")

        if mesh_obj is None:
            for name in new_names:
                obj = bpy.data.objects.get(name)
                if obj and obj.type == 'MESH':
                    mesh_obj = obj; break
        if arm_obj is None:
            for name in new_names:
                obj = bpy.data.objects.get(name)
                if obj and obj.type == 'ARMATURE':
                    arm_obj = obj; break
        if mesh_obj is None:
            return None, None

        target = arm_obj if arm_obj else mesh_obj
        target.location = (BODY_ORIGIN[0], BODY_ORIGIN[1], target.location.z)
        bpy.context.view_layer.update()

        # Snap feet to floor
        bpy.ops.object.select_all(action='DESELECT')
        mesh_obj.select_set(True)
        bpy.context.view_layer.objects.active = mesh_obj
        try:
            bpy.ops.object.smplx_snap_ground_plane()
        except:
            bbox = [mesh_obj.matrix_world @ Vector(c) for c in mesh_obj.bound_box]
            z_min = min(v.z for v in bbox)
            target.location.z -= z_min
        mesh_obj.select_set(False)
        bpy.ops.object.transform_apply(scale=True)
        assign_tissue_materials(mesh_obj, gender)
        bpy.context.view_layer.update()
        print(f"    Body ready: {mesh_obj.name}")
        return mesh_obj, arm_obj


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  CONFIG                                                                     ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

OUTPUT_DIR  = os.path.join(BASE_DIR, "frames_output_scaled")
FRAME_STEP  = 4          # export every Nth mocap frame (~7-8 fps from 30fps)
MAX_FRAMES_PER_SEQ = 30  # cap per sequence per body config

GENDERS = ["female", "male", "neutral"]

# Body shape variations (SMPL-X beta parameters)
# Betas[0] ~ overall size/weight, Betas[1] ~ height
BODY_SHAPES = {
    "thin":    np.array([-1.5, -0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
    "average": np.array([ 0.0,  0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
    "heavy":   np.array([ 2.0,  0.5, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
    "tall":    np.array([ 0.3,  1.8, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
}

# AMASS source directories to scan
AMASS_SCAN_DIRS = ["CMU", "ACCAD", "GRAB"]
MAX_SEQUENCES = 50

# Activity classification keywords
ACTIVITY_KEYWORDS = {
    "stand":    ["stand", "idle", "neutral", "t_pose", "a_pose"],
    "walk":     ["walk", "stride", "locomotion", "pace"],
    "sit":      ["sit", "chair", "seated", "bench"],
    "reach":    ["reach", "grab", "pick", "grasp", "lift", "mug", "cup"],
    "phone":    ["phone", "call", "talk"],
    "gesture":  ["wave", "point", "gesture", "nod", "shake"],
    "exercise": ["jump", "run", "squat", "stretch", "yoga", "dance"],
    "general":  [],
}

# SMPL-X 55 body joint names (matches armature bone order)
SMPLX_JOINT_NAMES = [
    "pelvis","L_Hip","R_Hip","Spine1","L_Knee","R_Knee","Spine2",
    "L_Ankle","R_Ankle","Spine3","L_Foot","R_Foot","Neck",
    "L_Collar","R_Collar","Head","L_Shoulder","R_Shoulder",
    "L_Elbow","R_Elbow","L_Wrist","R_Wrist",
    "L_Index1","L_Index2","L_Index3","L_Middle1","L_Middle2","L_Middle3",
    "L_Pinky1","L_Pinky2","L_Pinky3","L_Ring1","L_Ring2","L_Ring3",
    "L_Thumb1","L_Thumb2","L_Thumb3","R_Index1","R_Index2","R_Index3",
    "R_Middle1","R_Middle2","R_Middle3","R_Pinky1","R_Pinky2","R_Pinky3",
    "R_Ring1","R_Ring2","R_Ring3","R_Thumb1","R_Thumb2","R_Thumb3",
    "Jaw","L_Eye_Smplx","R_Eye_Smplx",
]


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  AMASS SEQUENCE SCANNER                                                     ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

def scan_amass_sequences():
    """Recursively find *_stageii.npz files in AMASS folders."""
    found = []
    for subdir in AMASS_SCAN_DIRS:
        root = os.path.join(BASE_DIR, subdir)
        if not os.path.isdir(root):
            print(f"    AMASS dir not found: {root}")
            continue
        for dirpath, _, filenames in os.walk(root):
            for fname in filenames:
                if fname.endswith("_stageii.npz"):
                    rel = os.path.relpath(os.path.join(dirpath, fname), BASE_DIR)
                    found.append(rel)

    print(f"    Found {len(found)} AMASS sequences total")
    random.seed(42)
    random.shuffle(found)
    selected = found[:MAX_SEQUENCES]
    print(f"    Selected {len(selected)} for generation")
    return selected


def validate_sequence(npz_path):
    """Check AMASS file has required fields and minimum length."""
    try:
        data = np.load(npz_path, allow_pickle=True)
        if 'poses' not in data or 'trans' not in data:
            return False, "Missing poses or trans"
        if data['poses'].shape[1] < 156:
            return False, f"Pose dim {data['poses'].shape[1]} < 156"
        if data['poses'].shape[0] < FRAME_STEP * 5:
            return False, f"Too short: {data['poses'].shape[0]} frames"
        return True, "OK"
    except Exception as e:
        return False, str(e)


def classify_activity(filename):
    """Guess activity label from filename."""
    fname_lower = filename.lower()
    for activity, keywords in ACTIVITY_KEYWORDS.items():
        if any(kw in fname_lower for kw in keywords):
            return activity
    return "general"


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  POSE & EXPORT FUNCTIONS                                                    ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

def apply_body_shape(mesh_obj, betas):
    """Apply shape betas via SMPL-X shape keys."""
    if mesh_obj.data.shape_keys is None:
        return

    key_blocks = mesh_obj.data.shape_keys.key_blocks
    for i, beta_val in enumerate(betas[:10]):
        for key_name in [f"Shape{i:03d}", f"shape{i:03d}", f"Shape{i}", f"Beta{i}"]:
            if key_name in key_blocks:
                key_blocks[key_name].value = float(beta_val)
                break


def apply_pose_zero_translation(armature_obj, pose_vec):
    """
    Apply AMASS pose to armature WITHOUT translation.
    Body stays fixed at BODY_ORIGIN so Sionna ray-tracing works correctly.
    """
    if armature_obj is None:
        return

    bpy.context.view_layer.objects.active = armature_obj
    bpy.ops.object.mode_set(mode='POSE')

    n_joints = min(len(pose_vec) // 3, len(SMPLX_JOINT_NAMES))
    for j in range(n_joints):
        bone = armature_obj.pose.bones.get(SMPLX_JOINT_NAMES[j])
        if bone is None:
            continue

        aa    = pose_vec[j * 3 : j * 3 + 3]
        angle = float(np.linalg.norm(aa))

        bone.rotation_mode = 'AXIS_ANGLE'
        if angle > 1e-6:
            axis = aa / angle
            bone.rotation_axis_angle = (angle,
                                         float(axis[0]),
                                         float(axis[1]),
                                         float(axis[2]))
        else:
            bone.rotation_axis_angle = (0.0, 0.0, 1.0, 0.0)

    bpy.ops.object.mode_set(mode='OBJECT')
    armature_obj.location = BODY_ORIGIN


def export_body_only_obj(mesh_obj, output_path):
    """Export ONLY the body mesh as OBJ (not the whole room)."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    bpy.ops.object.select_all(action='DESELECT')
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_obj

    bpy.ops.wm.obj_export(
        filepath                = output_path,
        export_selected_objects = True,
        export_materials        = False,
        export_normals          = True,
        forward_axis            = 'Y',
        up_axis                 = 'Z',
    )

    mesh_obj.select_set(False)


def get_joint_world_positions(armature_obj):
    """Read approximate joint positions from armature bones."""
    if armature_obj is None:
        return []

    joints = []
    for bone in armature_obj.pose.bones:
        wp = armature_obj.matrix_world @ bone.head
        joints.append([round(wp.x, 5), round(wp.y, 5), round(wp.z, 5)])
    return joints


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  MAIN GENERATION LOOP                                                      ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

def main():
    start_time = time.time()
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("\n" + "=" * 70)
    print("  SCRIPT 5 — SCALED DATASET GENERATION")
    print("=" * 70)

    # ── Step 1: Scan and validate AMASS sequences ──
    print("\n  Scanning AMASS sequences...")
    all_seqs = scan_amass_sequences()

    valid_sequences = []
    for seq_rel in all_seqs:
        seq_path = os.path.join(BASE_DIR, seq_rel)
        ok, msg = validate_sequence(seq_path)
        if ok:
            valid_sequences.append(seq_rel)
        else:
            print(f"    Skip {seq_rel}: {msg}")

    n_genders = len(GENDERS)
    n_shapes  = len(BODY_SHAPES)
    n_seqs    = len(valid_sequences)
    est_total = n_genders * n_shapes * n_seqs * MAX_FRAMES_PER_SEQ

    print(f"\n  {n_seqs} valid sequences")
    print(f"  Estimated: {n_genders} genders x {n_shapes} shapes x "
          f"{n_seqs} seqs x {MAX_FRAMES_PER_SEQ} frames = ~{est_total} frames\n")

    # ── Step 2: Main loop ──
    all_ground_truth = {}
    global_frame_idx = 0

    for gender in GENDERS:
        print(f"\n{'='*70}")
        print(f"  GENDER: {gender.upper()}")
        print(f"{'='*70}")

        # Create body for this gender (Script 4 handles everything)
        mesh_obj, arm_obj = setup_body_for_gender(gender)

        if mesh_obj is None:
            print(f"  Skipping {gender} — body creation failed")
            continue

        for shape_name, shape_betas in BODY_SHAPES.items():
            print(f"\n  Shape: {shape_name} "
                  f"(betas[0:2] = [{shape_betas[0]:.1f}, {shape_betas[1]:.1f}])")

            # Apply body shape betas via shape keys
            apply_body_shape(mesh_obj, shape_betas)
            bpy.context.view_layer.update()

            body_config = f"{gender}_{shape_name}"
            shape_frame_count = 0

            for seq_idx, seq_rel in enumerate(valid_sequences):
                seq_path = os.path.join(BASE_DIR, seq_rel)

                # Clean sequence label
                seq_label = os.path.splitext(os.path.basename(seq_rel))[0]
                seq_label = seq_label.replace("_stageii", "")
                activity = classify_activity(seq_rel)

                # Output directory
                seq_out_dir = os.path.join(OUTPUT_DIR, body_config, seq_label)
                os.makedirs(seq_out_dir, exist_ok=True)

                # Load AMASS data
                try:
                    data  = np.load(seq_path, allow_pickle=True)
                    poses = data['poses']
                    trans = data['trans']
                    fps   = float(data.get('mocap_framerate', 30))
                except Exception as e:
                    print(f"      Error loading {seq_rel}: {e}")
                    continue

                T = len(poses)
                exported = 0

                for t in range(0, min(T, MAX_FRAMES_PER_SEQ * FRAME_STEP), FRAME_STEP):
                    if exported >= MAX_FRAMES_PER_SEQ:
                        break

                    # First 165 pose params (body only, no face expression)
                    pose_165 = poses[t][:165]

                    # Apply pose WITHOUT translation (body stays in room)
                    apply_pose_zero_translation(arm_obj, pose_165)

                    # Update corrective blend shapes
                    bpy.context.view_layer.objects.active = mesh_obj
                    try:
                        bpy.ops.object.smplx_set_poseshapes()
                    except Exception:
                        pass

                    bpy.context.view_layer.update()

                    # Export body-only OBJ
                    frame_name = f"frame_{global_frame_idx:05d}.obj"
                    frame_path = os.path.join(seq_out_dir, frame_name)
                    export_body_only_obj(mesh_obj, frame_path)

                    # Record ground truth
                    joints_approx = get_joint_world_positions(arm_obj)

                    all_ground_truth[global_frame_idx] = {
                        "sequence":         seq_label,
                        "amass_file":       seq_rel,
                        "amass_frame":      int(t),
                        "activity":         activity,
                        "gender":           gender,
                        "body_shape":       shape_name,
                        "betas":            shape_betas.tolist(),
                        "pose_params":      pose_165.tolist(),
                        "translation":      [0.0, 0.0, 0.0],
                        "translation_orig": trans[t].tolist(),
                        "joints_3d_approx": joints_approx,
                        "fps":              fps,
                    }

                    global_frame_idx += 1
                    exported += 1

                shape_frame_count += exported

                # Progress report every 5 sequences
                if exported > 0 and (seq_idx + 1) % 5 == 0:
                    elapsed = time.time() - start_time
                    rate = global_frame_idx / max(elapsed, 1) * 60
                    print(f"      [{body_config}] {seq_idx+1}/{n_seqs} seqs | "
                          f"{global_frame_idx} total | "
                          f"{elapsed/60:.1f} min | "
                          f"~{rate:.0f} frames/min")

            print(f"    {body_config}: {shape_frame_count} frames | "
                  f"{global_frame_idx} total so far")

    # ── Step 3: Save ground truth ──
    gt_path = os.path.join(OUTPUT_DIR, "ground_truth.json")
    with open(gt_path, 'w') as f:
        json.dump(all_ground_truth, f)
    print(f"\n  Ground truth: {gt_path}")

    # ── Step 4: Save manifest ──
    manifest = {
        "total_frames":       global_frame_idx,
        "genders":            GENDERS,
        "body_shapes":        {k: v.tolist() for k, v in BODY_SHAPES.items()},
        "num_sequences":      n_seqs,
        "frame_step":         FRAME_STEP,
        "max_frames_per_seq": MAX_FRAMES_PER_SEQ,
        "sequences_used":     valid_sequences,
        "generation_time_min": round((time.time() - start_time) / 60, 1),
        "translation_mode":   "zeroed (body stays at room origin)",
        "export_mode":        "body_only_obj (room geometry separate)",
        "gender_property":    "window_manager.smplx_tool.smplx_gender",
    }
    manifest_path = os.path.join(OUTPUT_DIR, "manifest.json")
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)

    elapsed = (time.time() - start_time) / 60
    print(f"\n{'='*70}")
    print(f"  GENERATION COMPLETE")
    print(f"  Total frames : {global_frame_idx}")
    print(f"  Time         : {elapsed:.1f} minutes")
    print(f"  Output       : {OUTPUT_DIR}")
    print(f"{'='*70}")

    # Sanity check
    if global_frame_idx > 0:
        sample = all_ground_truth[0]
        jnts = np.array(sample['joints_3d_approx'])
        print(f"\n  Sanity check (frame 0):")
        print(f"    Gender: {sample['gender']}, Shape: {sample['body_shape']}")
        print(f"    Activity: {sample['activity']}")
        print(f"    Joints count: {len(jnts)}")
        if len(jnts) > 0:
            print(f"    Z range: [{jnts[:,2].min():.3f}, {jnts[:,2].max():.3f}]")


# ── RUN ──
main()