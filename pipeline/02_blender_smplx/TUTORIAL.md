# Blender Room Modeling for Wi-Fi RF Simulation
## Complete Tutorial for Physics-Based 3D Reconstruction

### Table of Contents
1. [Prerequisites & Setup](#prerequisites--setup)
2. [Part 1: Manual Room Measurement](#part-1-manual-room-measurement)
3. [Part 2: Blender Room Modeling](#part-2-blender-room-modeling)
4. [Part 3: Material Properties for RF](#part-3-material-properties-for-rf)
5. [Part 4: Furniture & Objects](#part-4-furniture--objects)
6. [Part 5: Export to Unity](#part-5-export-to-unity)
7. [Part 6: Unity Setup & RF Properties](#part-6-unity-setup--rf-properties)
8. [Appendix: RF Material Database](#appendix-rf-material-database)

---

## Prerequisites & Setup

### Required Software
- **Blender 4.0+** (free, open-source)
- **Unity 2022.3 LTS** (free Personal license)
- **Python 3.10+** (for automation scripts)

### Recommended Tools
- Tape measure (at least 5m/16ft)
- Notebook for measurements
- Camera/phone for reference photos
- Laser distance meter (optional, but helpful)

### What You'll Create
A physically accurate 3D room model with:
- ✅ Real-world dimensions (metric precision)
- ✅ RF material properties (dielectric constants, conductivity)
- ✅ Properly tagged surfaces for Unity physics
- ✅ Optimized mesh for ray-tracing
- ✅ Furniture with simplified collision geometry

---


## Part 1: Manual Room Measurement

### Step 1.1: Measure Room Dimensions

**Critical measurements to record:**

```
BASE DIMENSIONS:
├─ Length (wall-to-wall): _____ m
├─ Width (wall-to-wall): _____ m
├─ Height (floor-to-ceiling): _____ m
└─ Wall thickness: _____ cm (typically 10-20cm)

WALLS (for each wall):
├─ Exact length: _____ m
├─ Material: □ Drywall □ Concrete □ Brick □ Wood
├─ Thickness: _____ cm
└─ Any openings (doors/windows)

WINDOWS (for each):
├─ Width: _____ cm
├─ Height: _____ cm
├─ Distance from left corner: _____ cm
├─ Distance from floor: _____ cm (sill height)
└─ Glass thickness: _____ cm

DOORS (for each):
├─ Width: _____ cm
├─ Height: _____ cm
├─ Distance from left corner: _____ cm
└─ Material: □ Wood □ Metal □ Composite

CEILING:
├─ Material: □ Drywall □ Concrete □ Tile
└─ Height uniformity: □ Flat □ Sloped

FLOOR:
├─ Material: □ Wood □ Tile □ Carpet □ Concrete
└─ Thickness (if raised floor): _____ cm
```

### Step 1.2: Create a Sketch

Draw a simple top-down view:
```
Example:

     3.6m
  ┌─────────┐
  │    W1   │
  │ □       │  4.2m
  │         │
  │    D    │
  └─────────┘

W1 = Window 1
D  = Door
```

**Pro tip:** Take photos from all 4 corners for reference while modeling.

---

## Part 2: Blender Room Modeling

### Step 2.1: Blender Setup for Precise Modeling

1. **Open Blender** → New General project
2. **Delete default cube** (X → Delete)
3. **Set units to metric:**
   - Go to Scene Properties (right panel)
   - Unit System: **Metric**
   - Length: **Meters**
   - Unit Scale: **1.000**

4. **Enable precise input:**
   - Edit → Preferences → Interface
   - Check "Developer Extras"
   - Check "Python Tooltips"

5. **Set up viewport:**
   - Numpad 7: Top view
   - Numpad 5: Toggle orthographic
   - N: Toggle properties panel

### Step 2.2: Model the Floor

**Using exact dimensions (example: 4.2m × 3.6m room)**

1. **Add a plane** (Shift+A → Mesh → Plane)
2. **Scale to exact size:**
   - Press `S` (scale)
   - Press `X` (constrain to X-axis)
   - Type: `2.1` (half of 4.2m)
   - Enter
   - Press `S`, then `Y`
   - Type: `1.8` (half of 3.6m)
   - Enter

3. **Alternative: Direct dimension input:**
   - Select plane
   - Press `N` → Item tab
   - Under Dimensions:
     - X: `4.200` m
     - Y: `3.600` m
     - Z: `0.000` m

4. **Name the object:**
   - In Outliner (top-right): Rename "Plane" → "Floor"

### Step 2.3: Model the Walls

**Method 1: Array Modifier (Recommended)**

1. **Create first wall:**
   - Add Cube (Shift+A → Mesh → Cube)
   - Press `S` → `0.1` (scale down)
   - Press `S`, `X`, `21` (length: 4.2m)
   - Press `S`, `Z`, `14` (height: 2.8m)
   - Press `S`, `Y`, `0.5` (thickness: 0.1m)

2. **Position wall:**
   - Press `G` (grab/move)
   - Press `Y` (constrain to Y-axis)
   - Type: `1.75` (half of 3.5m - 0.05m for wall thickness)
   - Enter

3. **Duplicate for opposite wall:**
   - Select wall
   - Shift+D (duplicate)
   - Press `Y` (constrain)
   - Type: `-3.5` (move to opposite side)
   - Enter

4. **Create side walls:**
   - Select first wall
   - Shift+D, R, Z, 90 (duplicate and rotate 90°)
   - Position using G, X

**Method 2: Python Script (Faster for complex rooms)**

See `create_room.py` in this tutorial package.

### Step 2.4: Add Wall Thickness (Solidify)

1. **Select all walls** (hold Shift, click each in Outliner)
2. **Add Solidify Modifier:**
   - Right panel → Modifiers → Add Modifier → Solidify
   - Thickness: `0.10` m (10cm typical drywall)
   - Offset: `0` (centered)
   - Check "Even Thickness"

3. **Apply modifier:**
   - Click dropdown on modifier → Apply

### Step 2.5: Add Ceiling

1. **Duplicate floor:**
   - Select Floor
   - Shift+D, Z (constrain to Z-axis)
   - Type: `2.8` (room height)
   - Enter

2. **Rename:** "Ceiling" in Outliner

### Step 2.6: Add Windows

**For a window (example: 1.2m wide × 1.5m tall, 1m from floor, 0.5m from left wall)**

1. **Select wall** where window goes
2. **Enter Edit Mode** (Tab)
3. **Face Select mode** (3)
4. **Select inner face** of wall
5. **Inset:**
   - Press `I` (inset)
   - Move mouse to create frame
   - Click when satisfied
   
6. **Precise window cut:**
   - Enable "Edge → Loop Cut" (Ctrl+R)
   - Position cuts for window boundaries
   - Use dimensions from measurements

**Alternative: Boolean modifier (cleaner for complex windows)**

See `add_openings.py` script.

### Step 2.7: Add Door

Same process as window, but:
- Typically 0.9m wide × 2.0m tall
- Bottom edge at floor level

---

## Part 3: Material Properties for RF

This is **CRITICAL** for accurate Wi-Fi simulation.

### Step 3.1: Understanding RF Material Properties

For electromagnetic wave propagation, materials need:

1. **Relative Permittivity (εr)** - "Dielectric constant"
   - How much material slows down EM waves
   - Air = 1.0, Water ≈ 80

2. **Conductivity (σ)** - Measured in Siemens/meter (S/m)
   - How much material absorbs/conducts EM waves
   - Perfect insulator = 0, Copper ≈ 5.96×10^7

3. **Loss Tangent (tan δ)**
   - Energy dissipation in material
   - Derived from εr and σ

### Step 3.2: Create Material Slots in Blender

**For Unity export, we use Custom Properties**

1. **Select wall object**
2. **Add Custom Property:**
   - Right panel → Object Properties
   - Scroll to Custom Properties
   - Click "+" (New)

3. **Add these properties:**
   ```
   Property Name:     Value:          (for drywall)
   ──────────────────────────────────────────────
   rf_permittivity    4.0             (εr at 2.4 GHz)
   rf_conductivity    0.001           (σ in S/m)
   rf_thickness       0.10            (meters)
   material_type      "drywall"
   ```

4. **Repeat for all objects** with their specific values

### Step 3.3: Material Database (Common Building Materials)

**At 2.4 GHz (Wi-Fi):**

```
WALLS:
Drywall:          εr = 2.5-4.0,   σ = 0.001-0.01  S/m
Concrete:         εr = 4.5-7.0,   σ = 0.01-0.1    S/m
Brick:            εr = 3.5-5.0,   σ = 0.01-0.05   S/m
Wood (dry):       εr = 1.5-3.0,   σ = 0.0001-0.01 S/m

GLASS:
Window glass:     εr = 6.0-7.0,   σ = 0.00001     S/m
Tinted glass:     εr = 6.5-8.0,   σ = 0.001-0.01  S/m

FLOORS:
Concrete slab:    εr = 5.0-7.0,   σ = 0.01-0.1    S/m
Tile:             εr = 5.5-7.5,   σ = 0.001-0.01  S/m
Wood flooring:    εr = 2.0-3.5,   σ = 0.001-0.01  S/m
Carpet:           εr = 1.1-1.4,   σ = 0.0001      S/m

METALS:
Steel:            εr = 1.0,       σ = 1.0×10^6    S/m
Aluminum:         εr = 1.0,       σ = 3.5×10^7    S/m
Copper:           εr = 1.0,       σ = 5.96×10^7   S/m

FURNITURE:
Plastic:          εr = 2.0-3.5,   σ = 0.0001-0.01 S/m
Paper/cardboard:  εr = 1.5-3.0,   σ = 0.001       S/m
Fabric:           εr = 1.2-2.0,   σ = 0.0001      S/m
```

**Important:** Values vary with:
- Frequency (2.4 GHz vs 5 GHz vs 60 GHz)
- Moisture content
- Temperature
- Material density

See full database in `rf_materials.json`

---

## Part 4: Furniture & Objects

### Step 4.1: Simplified Collision Geometry

For RF simulation, you don't need visual detail - you need accurate **volume and material**.

**Example: Office Desk**

```
Real desk = Complex mesh with drawers, legs, etc.
RF model  = Simple box with correct:
            - Overall dimensions
            - Material (wood/metal/plastic)
            - Surface area
```

### Step 4.2: Create Basic Furniture

**Table (example: 1.2m × 0.8m × 0.75m tall):**

1. Add Cube
2. Scale: S, X, 0.6; S, Y, 0.4; S, Z, 0.375
3. Move to position: G, Z, 0.375 (half height from floor)
4. Add custom properties:
   ```
   rf_permittivity: 2.5  (wood)
   rf_conductivity: 0.005
   material_type: "wood_desk"
   ```

**Chair (simplified cylinder or box):**

1. Add cube or cylinder
2. Scale to approximate chair volume
3. Position correctly
4. Add RF properties

**Computer/Monitor (metal + plastic):**

1. Thin box for monitor
2. Add RF properties:
   ```
   rf_permittivity: 3.0   (plastic housing)
   rf_conductivity: 0.01
   has_metal_components: true
   ```

### Step 4.3: Python Script for Batch Furniture

See `add_furniture.py` for automated furniture placement from a CSV file:

```csv
object_type,x,y,z,width,length,height,material
desk,2.0,1.5,0.375,1.2,0.8,0.75,wood
chair,1.5,1.0,0.45,0.5,0.5,0.9,plastic
monitor,2.0,1.5,1.2,0.05,0.6,0.4,plastic_metal
```

---

## Part 5: Export to Unity

### Step 5.1: Pre-Export Checklist

```
☑ All objects have correct scale (check dimensions)
☑ Custom properties added (RF materials)
☑ Objects named logically (Floor, Wall_North, Desk_01)
☑ Transforms applied (Ctrl+A → All Transforms)
☑ No overlapping geometry
☑ Normals facing outward (in Edit Mode: Mesh → Normals → Recalculate Outside)
```

### Step 5.2: Export Settings

**File → Export → FBX (.fbx)**

```
Include:
☑ Selected Objects (or Scene)
☑ Apply Scalings: FBX All
☑ Forward: -Z Forward
☑ Up: Y Up
☑ Apply Unit: checked
☑ Apply Transform: checked

Geometries:
☑ Smoothing: Face
☑ Export Subdivision Surface: checked
☑ Apply Modifiers: checked

☑ Custom Properties: CHECKED (CRITICAL!)
```

Save as: `room_model.fbx`

### Step 5.3: Alternative: Export as COLLADA (.dae)

Better for preserving custom properties in some Unity versions:

**File → Export → Collada (.dae)**

Similar settings, enable custom properties.

---

## Part 6: Unity Setup & RF Properties

### Step 6.1: Import to Unity

1. **Create new Unity project** (3D Core template)
2. **Import FBX:**
   - Drag `room_model.fbx` into Assets folder
   - In Inspector:
     - Scale Factor: 1
     - Convert Units: checked
     - Import BlendShapes: unchecked
     - Import Materials: checked

3. **Drag model into scene**

### Step 6.2: Access Custom Properties in Unity

Create a C# script to read Blender custom properties:

See `RFMaterialProperties.cs` in this tutorial.

### Step 6.3: Set Up Colliders

1. **Select room model in Hierarchy**
2. **For each child object:**
   - Add Component → Mesh Collider
   - Check "Convex" if needed for furniture
   - Uncheck "Is Trigger"

### Step 6.4: Tag Objects for RF Simulation

Create custom tags:
- Wall_Material
- Floor_Material
- Ceiling_Material
- Furniture
- Metal_Object
- Glass_Surface

Apply to corresponding objects.

---

## Appendix: RF Material Database

### Full Material Properties Reference

See `rf_materials.json` for complete database including:
- Frequency-dependent values (2.4, 5, 28, 60 GHz)
- Temperature compensation factors
- Moisture content adjustments
- Composite material approximations

### Common Material Combinations

**Drywall-covered wall:**
```
Layer 1: Drywall (εr=3.5, σ=0.005, 1cm)
Layer 2: Air gap (εr=1.0, σ=0, 5cm)
Layer 3: Drywall (εr=3.5, σ=0.005, 1cm)

Effective: εr ≈ 2.8, σ ≈ 0.003
```

**Concrete wall with rebar:**
```
Concrete (εr=6.0, σ=0.05)
+ Steel mesh (effective σ increase)
→ Model as higher conductivity concrete
  εr ≈ 6.0, σ ≈ 0.5-2.0 (depending on rebar density)
```

---

## Next Steps

1. **Model your actual room** following this tutorial
2. **Validate dimensions** (compare model to measurements)
3. **Export to Unity** with all RF properties
4. **Set up basic RF ray-tracing** (see Unity_RF_Simulation.md)
5. **Generate synthetic data** for training

---

## Troubleshooting

**Q: Custom properties not exporting to Unity?**
A: Make sure "Custom Properties" is checked in FBX export, and you're using Unity 2020.3+

**Q: Walls have gaps/holes after export?**
A: Apply all modifiers before export, check normals are facing outward

**Q: Scale wrong in Unity?**
A: Verify Blender units are Metric, Unity import scale is 1, and you applied transforms

**Q: Which materials should I prioritize for accuracy?**
A: Walls first (biggest impact), then floor/ceiling, then large furniture, then small objects

---

## Additional Resources

- IEEE Standard 145-2013 (Antenna measurements)
- ITU-R P.2040 (Indoor propagation models)
- Wireless InSite documentation (RF tracing theory)
- Unity ML-Agents documentation

---

**Tutorial created for:** Wi-Fi 3D reconstruction project
**Last updated:** March 2026
**Author:** Tutorial for Uday's RF simulation setup
