import bpy

CORRECTIONS = {
    "Monitor_Main_Left"   : "itu_glass",
    "Monitor_Main_Center" : "itu_glass",
    "Monitor_Main_Right"  : "itu_glass",
    "Dell_Monitor_Left"   : "itu_glass",
    "Dell_Monitor_Center" : "itu_glass",
    "Dell_Monitor_Right"  : "itu_glass",
    "Wall_TV_Toshiba"     : "itu_glass",
    "File_Cabinet_4Drawer": "itu_metal",
    "Equipment_Rack"      : "itu_metal",
    "Printer_Scanner"     : "itu_metal",
    "Research_Poster_01"  : "itu_plasterboard",
    "Research_Poster_02"  : "itu_plasterboard",
}

MATERIAL_COLORS = {
    "itu_glass"        : (0.65, 0.85, 0.95, 0.3),
    "itu_metal"        : (0.75, 0.75, 0.80, 1.0),
    "itu_plasterboard" : (0.92, 0.90, 0.85, 1.0),
}

for obj_name, mat_name in CORRECTIONS.items():
    obj = bpy.data.objects.get(obj_name)
    if obj is None:
        print(f"  Not found: {obj_name}")
        continue

    # Get or create the material
    if mat_name in bpy.data.materials:
        mat = bpy.data.materials[mat_name]
    else:
        mat = bpy.data.materials.new(name=mat_name)
        nodes = mat.node_tree.nodes if mat.node_tree else None
        if nodes:
            bsdf = nodes.get("Principled BSDF")
            if bsdf:
                col = MATERIAL_COLORS.get(mat_name, (0.5,0.5,0.5,1.0))
                bsdf.inputs["Base Color"].default_value = col
                if mat_name == "itu_glass":
                    bsdf.inputs["Transmission"].default_value = 0.9
                    bsdf.inputs["Roughness"].default_value    = 0.0

    obj.data.materials.clear()
    obj.data.materials.append(mat)
    print(f"  {obj_name:30s} -> {mat_name}")



print("\n Script 3 complete.")
print("  Open the Outliner, check any objects assigned 'itu_concrete' by default")
print("  and add their name keywords to MATERIAL_MAP if they need a different material.")