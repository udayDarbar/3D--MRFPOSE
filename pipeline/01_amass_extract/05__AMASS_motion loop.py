1import bpy, os, json
import numpy as np

# ── CONFIG ────────────────────────────────────────────────────────────────────
BASE_DIR    = r"C:\Users\udayr\Code\thesis\3D SIM"
OUTPUT_DIR  = os.path.join(BASE_DIR, "frames_output")
FRAME_STEP  = 4
MAX_FRAMES  = 60
BODY_ORIGIN = (0.0, 0.0, 0.0)

SEQUENCES = [
    {"label": "standing",    "file": r"ACCAD\Female1General_c3d\A1_-_Stand_stageii.npz"},
    {"label": "walking",     "file": r"ACCAD\Female1Walking_c3d\B3_-_walk1_stageii.npz"},
    {"label": "pickup",      "file": r"ACCAD\Female1General_c3d\A5_-_pick_up_box_stageii.npz"},
    {"label": "holding_mug", "file": r"GRAB\s3\mug_drink_1_stageii.npz"},
    {"label": "phone_call",  "file": r"GRAB\s3\phone_call_1_stageii.npz"},
]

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
# ─────────────────────────────────────────────────────────────────────────────

def find_smplx_objects():
    # FIX 1: correct names confirmed from Blender outliner
    mesh     = bpy.data.objects.get('SMPLX-mesh-female')   # was 'SMPLX-lh-female'
    armature = bpy.data.objects.get('SMPLX-lh-female')     # armature, not mesh
    print(f"Body mesh : {mesh.name if mesh else 'NOT FOUND'}")
    print(f"Armature  : {armature.name if armature else 'NOT FOUND'}")
    return mesh, armature

def apply_pose_zero_translation(armature, pose_vec):
    # FIX 2: do NOT apply AMASS translation — it moves body outside the room
    if armature is None:
        return
    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode='POSE')

    n_joints = min(len(pose_vec) // 3, len(SMPLX_JOINT_NAMES))
    for j in range(n_joints):
        bone = armature.pose.bones.get(SMPLX_JOINT_NAMES[j])
        if bone is None:
            continue
        aa    = pose_vec[j*3 : j*3+3]
        angle = np.linalg.norm(aa)
        bone.rotation_mode = 'AXIS_ANGLE'
        if angle > 1e-6:
            axis = aa / angle
            bone.rotation_axis_angle = (angle, axis[0], axis[1], axis[2])
        else:
            bone.rotation_axis_angle = (0.0, 0.0, 1.0, 0.0)

    bpy.ops.object.mode_set(mode='OBJECT')
    # Keep body fixed at room centre
    armature.location = BODY_ORIGIN

def export_body_only_obj(output_path):
    # FIX 3: export ONLY the body mesh, not the whole scene
    bpy.ops.object.select_all(action='DESELECT')
    mesh = bpy.data.objects.get('SMPLX-mesh-female')
    if mesh is None:
        print("ERROR: SMPLX-mesh-female not found for export")
        return
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.wm.obj_export(
        filepath                = output_path,
        export_selected_objects = True,   # body only
        export_materials        = False,  # no .mtl file
        export_normals          = True,
        forward_axis            = 'Y',
        up_axis                 = 'Z',
    )
    mesh.select_set(False)

def get_joint_world_positions(armature):
    if armature is None:
        return []
    joints = []
    for bone in armature.pose.bones:
        wp = armature.matrix_world @ bone.head
        joints.append([round(wp.x, 5), round(wp.y, 5), round(wp.z, 5)])
    return joints

# ── MAIN ──────────────────────────────────────────────────────────────────────
print("\n Script 5 (fixed) — body-only export, zero translation\n")

mesh_obj, arm_obj = find_smplx_objects()

if mesh_obj is None or arm_obj is None:
    print("ERROR: Could not find SMPL-X objects. Check names above.")
else:
    all_gt       = {}
    global_idx   = 0

    for seq in SEQUENCES:
        npz_path = os.path.join(BASE_DIR, seq["file"])
        if not os.path.exists(npz_path):
            print(f"MISSING: {npz_path}")
            continue

        seq_dir = os.path.join(OUTPUT_DIR, seq["label"])
        os.makedirs(seq_dir, exist_ok=True)

        data  = np.load(npz_path, allow_pickle=True)
        poses = data['poses']
        betas = data['betas'][:10]
        trans = data['trans']
        fps   = float(data.get('mocap_framerate', 30))
        T     = len(poses)

        print(f"\n{seq['label']}  ({T} frames @ {fps} fps)")

        exported = 0
        for t in range(0, min(T, MAX_FRAMES * FRAME_STEP), FRAME_STEP):

            apply_pose_zero_translation(arm_obj, poses[t])

            bpy.context.view_layer.objects.active = mesh_obj
            try:
                bpy.ops.object.smplx_set_poseshapes()
            except Exception:
                pass

            bpy.context.view_layer.update()

            frame_path = os.path.join(seq_dir, f"frame_{global_idx:05d}.obj")
            export_body_only_obj(frame_path)

            joints = get_joint_world_positions(arm_obj)
            all_gt[global_idx] = {
                "sequence"    : seq["label"],
                "amass_frame" : int(t),
                "pose_params" : poses[t].tolist(),
                "betas"       : betas.tolist(),
                "translation" : [0.0, 0.0, 0.0],  # zeroed — body stays in room
                "joints_3d"   : joints,
                "fps"         : fps,
            }

            global_idx += 1
            exported   += 1
            if exported % 10 == 0:
                print(f"  {exported} frames...")

        print(f"  Done — {exported} frames")

    gt_path = os.path.join(OUTPUT_DIR, "ground_truth.json")
    with open(gt_path, 'w') as f:
        json.dump(all_gt, f, indent=2)

    print(f"\nTotal frames : {global_idx}")
    print(f"Ground truth : {gt_path}")

    # Quick sanity check on first frame joints
    sample = all_gt[0]
    jnts   = np.array(sample['joints_3d'])
    print(f"\nFrame 0 joints shape : {jnts.shape}  (should be (55, 3))")
    if jnts.shape == (55, 3):
        print(f"Frame 0 X range      : [{jnts[:,0].min():.3f}, {jnts[:,0].max():.3f}]")
        print(f"Frame 0 Z range      : [{jnts[:,2].min():.3f}, {jnts[:,2].max():.3f}]")
        print("Joints look correct — proceed to room export then Sionna.")
    else:
        print("WARNING: joints shape wrong — armature bones may not have moved")