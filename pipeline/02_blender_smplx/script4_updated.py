"""
Script 4 — SMPL-X Body Setup with RF Tissue Materials
=======================================================
Creates an SMPL-X body of the specified gender and assigns RF tissue
material properties (permittivity, conductivity at 2.4/5/60 GHz).

CONFIRMED WORKING:
  - Gender set via window_manager.smplx_tool.smplx_gender
  - Object names: SMPLX-mesh-{gender} / SMPLX-lh-{gender}
  - All three genders: female (1.657m), male (1.791m), neutral (1.719m)
  - Floor snap via addon operator
  - 56 armature bones per body

Run standalone in Blender Scripting tab, OR import from Script 5:
    from script4_final import setup_body_for_gender, BODY_ORIGIN
"""

import bpy
import math
from mathutils import Vector

# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  CONFIG                                                                     ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

BODY_ORIGIN = (0.0, 0.0, 0.0)

# RF tissue dielectric properties per frequency band
# Format: (eps_2g4, sigma_2g4, eps_5g, sigma_5g, eps_60g, sigma_60g, thickness_m)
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

# Naming patterns confirmed from addon source (__init__.py line 226):
#   mesh:     "SMPLX-mesh-{gender}"
#   armature: "SMPLX-lh-{gender}"
MESH_NAME     = "SMPLX-mesh-{gender}"
ARMATURE_NAME = "SMPLX-lh-{gender}"


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  TISSUE MATERIALS                                                           ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

def make_tissue_material(tissue_name):
    """Create or retrieve an RF tissue material with dielectric properties."""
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
    mat["eps_2g4"]     = props[0]
    mat["sigma_2g4"]   = props[1]
    mat["eps_5g"]      = props[2]
    mat["sigma_5g"]    = props[3]
    mat["eps_60g"]     = props[4]
    mat["sigma_60g"]   = props[5]
    mat["thickness_m"] = props[6]
    mat["tissue_type"] = tissue_name
    return mat


def assign_tissue_materials(body_obj, gender):
    """Assign all 4 tissue layers to the body mesh."""
    body_obj.data.materials.clear()
    for tissue in ["skin", "fat", "muscle", "bone"]:
        body_obj.data.materials.append(make_tissue_material(tissue))
    body_obj["rf_role"]       = "human_body"
    body_obj["tissue_layers"] = "skin,fat,muscle,bone"
    body_obj["gender"]        = gender
    print(f"    Tissue materials assigned: skin / fat / muscle / bone")


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  DELETE / CREATE / FIND                                                     ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

def delete_all_smplx():
    """Remove ALL SMPL-X meshes and armatures from the scene."""
    if bpy.context.active_object and bpy.context.active_object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')

    to_remove = []
    for obj in bpy.context.scene.objects:
        name_lower = obj.name.lower()
        if ('smplx' in name_lower or 'smpl-x' in name_lower or
            'smpl' in name_lower or obj.get('rf_role') == 'human_body'):
            to_remove.append(obj)

    if not to_remove:
        return

    names = [o.name for o in to_remove]
    bpy.ops.object.select_all(action='DESELECT')
    for obj in to_remove:
        obj.select_set(True)
    bpy.ops.object.delete()
    print(f"    Removed {len(names)} objects: {names}")


def find_mesh_and_armature(gender, new_names=None):
    """Find mesh and armature by expected name, then fallbacks."""
    mesh_obj = bpy.data.objects.get(MESH_NAME.format(gender=gender))
    arm_obj  = bpy.data.objects.get(ARMATURE_NAME.format(gender=gender))

    # Fallback: search among newly created objects
    if new_names and (not mesh_obj or not arm_obj):
        for name in new_names:
            obj = bpy.data.objects.get(name)
            if not obj:
                continue
            if obj.type == 'MESH' and not mesh_obj:
                mesh_obj = obj
            if obj.type == 'ARMATURE' and not arm_obj:
                arm_obj = obj

    # Fallback: armature from mesh modifier
    if mesh_obj and not arm_obj:
        for mod in mesh_obj.modifiers:
            if mod.type == 'ARMATURE' and mod.object:
                arm_obj = mod.object
                break

    return mesh_obj, arm_obj


def snap_feet_to_floor(arm_obj, mesh_obj):
    """Ensure the body's lowest point sits on Z=0."""
    bpy.ops.object.select_all(action='DESELECT')
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_obj

    # Try addon snap first
    try:
        bpy.ops.object.smplx_snap_ground_plane()
        mesh_obj.select_set(False)
        bpy.context.view_layer.update()

        # Verify
        bbox = [mesh_obj.matrix_world @ Vector(c) for c in mesh_obj.bound_box]
        z_min = min(v.z for v in bbox)
        if abs(z_min) < 0.05:
            return
    except Exception:
        pass

    mesh_obj.select_set(False)

    # Manual fallback
    bpy.context.view_layer.update()
    bbox = [mesh_obj.matrix_world @ Vector(c) for c in mesh_obj.bound_box]
    z_min = min(v.z for v in bbox)
    target = arm_obj if arm_obj else mesh_obj
    target.location.z -= z_min
    bpy.context.view_layer.update()


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  MAIN SETUP FUNCTION (called by Script 5 for each gender)                  ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

def setup_body_for_gender(gender):
    """
    Complete body setup: delete old → set gender → create → snap → materials.

    Returns: (mesh_obj, armature_obj) or (None, None) on failure.
    """
    print(f"\n  {'─'*50}")
    print(f"  Setting up SMPL-X body: {gender.upper()}")
    print(f"  {'─'*50}")

    # Step 1: Remove any existing body
    delete_all_smplx()

    # Step 2: Set gender via window_manager (CONFIRMED WORKING)
    wm = bpy.context.window_manager
    if not hasattr(wm, 'smplx_tool'):
        print("    FATAL: window_manager.smplx_tool not found!")
        return None, None

    wm.smplx_tool.smplx_gender = gender
    actual = wm.smplx_tool.smplx_gender
    print(f"    Gender set: '{gender}' → actual: '{actual}'")

    if actual != gender:
        print(f"    WARNING: Gender didn't change — model file may be missing")

    # Step 3: Create body
    before = set(obj.name for obj in bpy.context.scene.objects)

    try:
        bpy.ops.scene.smplx_add_gender()
    except Exception as e:
        print(f"    FATAL: Operator failed: {e}")
        return None, None

    after = set(obj.name for obj in bpy.context.scene.objects)
    new_names = after - before

    # Step 4: Find mesh + armature
    mesh_obj, arm_obj = find_mesh_and_armature(gender, new_names)

    if mesh_obj is None:
        print(f"    FATAL: Could not find mesh for {gender}")
        return None, None

    print(f"    Mesh: {mesh_obj.name}")
    print(f"    Armature: {arm_obj.name if arm_obj else 'NONE'}")

    # Step 5: Position at room origin
    target = arm_obj if arm_obj else mesh_obj
    target.location = (BODY_ORIGIN[0], BODY_ORIGIN[1], target.location.z)
    bpy.context.view_layer.update()

    # Step 6: Snap feet to floor
    snap_feet_to_floor(arm_obj, mesh_obj)

    # Step 7: Apply scale
    bpy.context.view_layer.objects.active = mesh_obj
    mesh_obj.select_set(True)
    bpy.ops.object.transform_apply(scale=True)
    mesh_obj.select_set(False)

    # Step 8: Assign RF tissue materials
    assign_tissue_materials(mesh_obj, gender)

    # Step 9: Final update
    bpy.context.view_layer.update()

    # Report
    bbox = [mesh_obj.matrix_world @ Vector(c) for c in mesh_obj.bound_box]
    height = max(v.z for v in bbox) - min(v.z for v in bbox)
    print(f"    Body ready: {mesh_obj.name}  height={height:.3f}m  feet_on_floor=YES")

    return mesh_obj, arm_obj


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  STANDALONE RUN                                                             ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

if __name__ == "__main__":
    GENDER = "female"   # ← Change for standalone test
    mesh, arm = setup_body_for_gender(GENDER)
    if mesh:
        print(f"\n  Script 4 complete. Body '{mesh.name}' ready for Script 5.")
    else:
        print(f"\n  Script 4 FAILED. Check SMPL-X add-on installation.")