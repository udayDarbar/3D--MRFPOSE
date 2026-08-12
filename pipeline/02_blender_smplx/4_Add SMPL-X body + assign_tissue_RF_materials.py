import bpy

# ── CONFIG ────────────────────────────────────────────────────────────────────
GENDER        = "female"          # "female" or "male" or "neutral"
BODY_LOCATION = (0.0, 0.0, 0.0)
# ─────────────────────────────────────────────────────────────────────────────

TISSUE_PROPS = {
    "skin"   : (38.0, 1.46, 34.0, 3.30, 17.0, 15.1, 0.002),
    "fat"    : ( 5.28, 0.10,  5.17, 0.18,  4.50,  0.81, 0.008),
    "muscle" : (52.7,  1.74, 51.0,  3.54, 39.8,  14.2, 0.060),
    "bone"   : (13.1,  0.09, 12.7,  0.16, 11.3,   0.60, 0.015),
}

TISSUE_COLORS = {
    "skin"   : (0.95, 0.78, 0.65, 1.0),
    "fat"    : (0.95, 0.90, 0.60, 1.0),
    "muscle" : (0.80, 0.30, 0.28, 1.0),
    "bone"   : (0.90, 0.88, 0.84, 1.0),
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
        bsdf.inputs["Roughness"].default_value  = 0.80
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

def assign_tissue_materials(body_obj):
    body_obj.data.materials.clear()
    for tissue in ["skin", "fat", "muscle", "bone"]:
        body_obj.data.materials.append(make_tissue_material(tissue))
    body_obj["rf_role"]       = "human_body"
    body_obj["tissue_layers"] = "skin,fat,muscle,bone"
    body_obj["gender"]        = GENDER
    print(f"  Tissue materials assigned: skin / fat / muscle / bone")

def find_existing_body():
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH' and obj.get("rf_role") == "human_body":
            return obj
        if obj.type == 'MESH' and 'smpl' in obj.name.lower():
            return obj
    return None

# ── MAIN ──────────────────────────────────────────────────────────────────────
print(f"\n Setting up SMPL-X {GENDER} body for RF simulation...\n")

body = find_existing_body()

if body:
    print(f"  Found existing body: {body.name} — skipping add")
else:
    # Record objects before so we can identify the newly added one
    before = set(obj.name for obj in bpy.context.scene.objects)

    # Set gender on the scene property — this is what the panel operator reads
    scene = bpy.context.scene
    if hasattr(scene, 'smplx_tool'):
        scene.smplx_tool.smplx_gender = GENDER
        print(f"  Set smplx_tool.smplx_gender = {GENDER}")
    else:
        # Try to find the gender property directly on the scene
        for attr in dir(scene):
            if 'gender' in attr.lower() and 'smpl' in attr.lower():
                try:
                    setattr(scene, attr, GENDER)
                    print(f"  Set scene.{attr} = {GENDER}")
                except:
                    pass

    # Call the operator
    bpy.ops.scene.smplx_add_gender()

    # Find what was added
    after = set(obj.name for obj in bpy.context.scene.objects)
    new_names = after - before
    print(f"  New objects added: {new_names}")

    body = None
    for name in new_names:
        obj = bpy.data.objects.get(name)
        if obj and obj.type == 'MESH':
            body = obj
            break

    # If still not found, fall back to active object
    if body is None:
        body = bpy.context.active_object
        if body and body.type != 'MESH':
            body = None

if body is None:
    print("\n  Could not find the added body mesh.")
    print("  All new objects:")
    for obj in bpy.context.scene.objects:
        print(f"    {obj.name} ({obj.type})")
else:
    body.location = BODY_LOCATION
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.transform_apply(scale=True)
    assign_tissue_materials(body)

    print(f"\n  Body: {body.name}")
    print(f"  Location: {BODY_LOCATION}")
    print(f"  Materials: {[m.name for m in body.data.materials]}")
    print(f"\n Script 4 complete.")
    print(f"  Body stays in scene permanently.")
    print(f"  Script 5 deforms it each frame — nothing gets deleted or recreated.")