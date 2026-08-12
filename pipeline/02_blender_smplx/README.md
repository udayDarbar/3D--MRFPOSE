# Blender Room Modeling for Wi-Fi RF Simulation
## Complete Tutorial Package

This tutorial package provides everything you need to create physically accurate 3D room models for Wi-Fi RF propagation simulation and deep learning training data generation.

---

## 📦 Package Contents

```
blender_rf_tutorial/
├── README.md                      ← You are here
├── TUTORIAL.md                    ← Main step-by-step tutorial
├── MEASUREMENT_TEMPLATE.md        ← Room measurement guide
├── create_room.py                 ← Blender automation script
├── add_furniture.py               ← Furniture placement script
├── rf_materials.json              ← RF material properties database
└── RFMaterialProperties.cs        ← Unity C# integration script
```

---

## 🎯 What This Tutorial Achieves

You will create:
1. ✅ **Physically accurate 3D room model** with real-world dimensions
2. ✅ **RF material properties** embedded in the model (permittivity, conductivity)
3. ✅ **Simplified collision geometry** optimized for ray-tracing simulation
4. ✅ **Unity-ready FBX export** with custom properties intact
5. ✅ **Foundation for synthetic training data generation**

Perfect for: Wi-Fi-based 3D reconstruction, indoor positioning, RF propagation research, deep learning for wireless sensing.

---

## 🚀 Quick Start (30 Minutes to First Model)

### Step 1: Measure Your Room (10 minutes)
Use `MEASUREMENT_TEMPLATE.md` to record:
- Room dimensions (L × W × H)
- Wall materials and thickness
- Window/door locations and sizes
- Major furniture positions

**Pro tip:** Take photos from all 4 corners for reference.

### Step 2: Create Base Model in Blender (10 minutes)
1. Open Blender (4.0+)
2. Open `create_room.py` in Blender's Scripting tab
3. Edit the `ROOM_CONFIG` section with your measurements:
   ```python
   ROOM_CONFIG = {
       "length": 4.2,        # YOUR room length in meters
       "width": 3.6,         # YOUR room width
       "height": 2.8,        # YOUR ceiling height
       "wall_thickness": 0.1
   }
   ```
4. Run script (Alt+P)
5. Verify dimensions in viewport

### Step 3: Add Furniture (5 minutes)
1. Open `add_furniture.py`
2. Edit `FURNITURE` list with your objects:
   ```python
   {
       "type": "desk",
       "position": (1.5, 0.8, 0.375),  # x, y, z
       "dimensions": (1.2, 0.8, 0.75),  # L, W, H
       "material": "wood",
       # ... RF properties auto-assigned
   }
   ```
3. Run script

### Step 4: Export to Unity (5 minutes)
1. File → Export → FBX
2. ✅ **Critical:** Enable "Custom Properties"
3. Apply Unit, Apply Transform
4. Save as `room_model.fbx`

### Step 5: Import to Unity
1. Drag FBX into Assets
2. Attach `RFMaterialProperties.cs` to each object
3. Properties are automatically read!

---

## 📖 Detailed Documentation

### For Beginners
Start with `TUTORIAL.md` - comprehensive step-by-step guide with:
- Blender setup and interface basics
- Precise measurement techniques
- Material property explanations
- Export settings walkthrough
- Unity integration guide

### For Advanced Users
- **RF Materials Database:** `rf_materials.json` contains frequency-dependent properties for 2.4, 5, 28, and 60 GHz
- **Automation:** Python scripts for batch processing multiple rooms
- **Custom Materials:** Extend the database with your own measurements

---

## 🔬 RF Material Properties Explained

The model includes electromagnetic properties required for accurate RF simulation:

### Key Properties
- **Relative Permittivity (εr):** How much material slows EM waves
  - Air = 1.0, Water ≈ 80, Concrete ≈ 6.0
- **Conductivity (σ):** Energy absorption in Siemens/meter
  - Insulator = 0, Metal ≈ 10^6-10^7
- **Thickness:** Physical depth for path loss calculation

### Common Materials @ 2.4 GHz
```
Drywall:    εr = 3.5,  σ = 0.005  S/m  → ~3 dB loss
Concrete:   εr = 6.0,  σ = 0.05   S/m  → ~12 dB loss
Glass:      εr = 6.5,  σ = 0.00001 S/m → ~2 dB loss
Metal:      εr = 1.0,  σ = 10^6   S/m  → ~100 dB (opaque)
Human body: εr = 50.0, σ = 1.5    S/m  → ~15 dB loss
```

Full database with frequency-dependent values in `rf_materials.json`.

---

## 🎓 Tutorial Workflow

```
1. MEASURE              2. MODEL           3. MATERIALS       4. EXPORT
   │                       │                  │                  │
   ├─ Room dimensions      ├─ Create floor    ├─ Assign εr, σ    ├─ FBX with
   ├─ Wall materials       ├─ Add walls       ├─ Add thickness   │  properties
   ├─ Furniture positions  ├─ Windows/doors   └─ Verify values   └─ Unity import
   └─ Take photos          └─ Add furniture
                            
5. SIMULATE            6. TRAIN           7. VALIDATE
   │                      │                  │
   ├─ Unity RF sim        ├─ Generate data   ├─ Compare with
   ├─ Ray-tracing         ├─ Train DL model  │  real hardware
   └─ Export datasets     └─ Evaluate        └─ Fine-tune
```

---

## 💡 Tips for Success

### Measurement Phase
- ✅ Use metric units (easier for RF calculations)
- ✅ Measure wall thickness (critical for attenuation)
- ✅ Note ALL metal objects (cause strong reflections)
- ✅ Place a known-size reference object for scale validation

### Modeling Phase
- ✅ Start simple - basic box room first
- ✅ Verify dimensions before adding details
- ✅ Use simplified geometry for furniture (box ≈ desk)
- ✅ Apply all transforms before export (Ctrl+A)

### Material Assignment
- ✅ Prioritize walls (biggest RF impact)
- ✅ Use database values for consistency
- ✅ Metals: Very high conductivity (σ > 10^6)
- ✅ Air gaps matter! (drywall-air-drywall ≠ solid wall)

### Export / Unity
- ✅ **CRITICAL:** Enable "Custom Properties" in FBX export
- ✅ Verify scale in Unity (1 Blender unit = 1 meter)
- ✅ Add mesh colliders to all objects
- ✅ Tag objects for easy identification in RF scripts

---

## 🛠️ System Requirements

### Software
- **Blender:** 4.0+ (free)
- **Unity:** 2022.3 LTS or newer (free Personal license)
- **Python:** 3.10+ (for automation scripts)
- **Text Editor:** Any (VS Code recommended)

### Hardware
- **Minimum:** 8GB RAM, any GPU
- **Recommended:** 16GB+ RAM, dedicated GPU
- **Your Setup:** RTX 3060 mobile + 48GB RAM = Excellent! ✅

---

## 📚 Related Resources

### RF Propagation Theory
- ITU-R P.2040: Indoor propagation prediction
- IEEE 802.11: Wi-Fi standards and measurements
- Wireless InSite: Commercial RF simulator (reference)

### Blender
- Official Blender Manual: blender.org/manual
- Blender Python API: docs.blender.org/api

### Unity
- Unity Manual: docs.unity3d.com
- ML-Agents: github.com/Unity-Technologies/ml-agents

---

## 🤝 Your Project Context

This tutorial is designed for your **Wi-Fi 3D Reconstruction** project:

### Current Setup
- ✅ 2× Raspberry Pi Wi-Fi capture (you have this)
- ✅ RTX 3060 + 48GB RAM (perfect for this workflow)
- ✅ Google Pixel 9A (for photogrammetry backup option)

### Next Steps After This Tutorial
1. Create digital twin of your test room
2. Add virtual Wi-Fi transmitters in Unity
3. Implement RF ray-tracing (see Unity docs)
4. Generate synthetic training data
5. Train physics-informed neural network
6. Validate against Raspberry Pi real measurements

### Why This Approach?
- ✅ **Fast iteration:** Change room layout, re-run sim instantly
- ✅ **Safe data collection:** No RF exposure concerns
- ✅ **Controlled experiments:** Perfect ground truth
- ✅ **Scalable:** Generate 1000s of training samples
- ⚠️ **Trade-off:** Model accuracy depends on material properties

---

## 🐛 Troubleshooting

### "Custom properties not appearing in Unity"
→ Check FBX export settings, "Custom Properties" must be enabled
→ Try COLLADA (.dae) export as alternative

### "Room dimensions wrong in Unity"
→ Blender units set to Metric?
→ Transforms applied before export? (Ctrl+A)
→ Unity import scale = 1?

### "Walls have gaps/holes"
→ Apply all modifiers before export
→ Check normals facing outward (Edit Mode → Mesh → Normals → Recalculate)

### "Don't know material properties for my walls"
→ Use `rf_materials.json` database defaults
→ For validation: Test with known material (e.g., metal plate)
→ Fine-tune from real measurements later

---

## 📝 License

This tutorial and scripts are provided as educational material for research purposes.

RF material property values sourced from:
- IEEE standards
- ITU-R recommendations  
- Published academic literature
- Wireless InSite material library

---

## ✅ Quick Validation Checklist

Before using your model for RF simulation:

**Geometry:**
- [ ] Room dimensions match measurements (±2cm)
- [ ] All transforms applied
- [ ] Normals facing outward
- [ ] No overlapping geometry
- [ ] Clean mesh topology

**Materials:**
- [ ] All surfaces have RF properties assigned
- [ ] Permittivity values reasonable (1-100 range)
- [ ] Conductivity values appropriate for material type
- [ ] Thickness values match real measurements
- [ ] Metal objects flagged (σ > 1000)

**Export:**
- [ ] FBX with custom properties enabled
- [ ] Unit scale correct (1 unit = 1 meter)
- [ ] All objects exported
- [ ] Materials preserved
- [ ] Object names descriptive

**Unity:**
- [ ] Model imports at correct scale
- [ ] RFMaterialProperties script attached
- [ ] Properties read correctly
- [ ] Colliders assigned
- [ ] Scene hierarchy organized

---

## 🎯 Success Criteria

You've successfully completed this tutorial when you can:

1. ✅ Create a room model in < 30 minutes
2. ✅ Export with all RF properties intact
3. ✅ Import to Unity without issues
4. ✅ Verify dimensions match real room
5. ✅ Run basic RF ray-trace test

---

## 🚀 What's Next?

After mastering this tutorial:

1. **Multiple Rooms:** Create dataset of different room types
2. **Human Models:** Add SMPL-based human figures
3. **RF Simulation:** Implement wave propagation in Unity
4. **Data Pipeline:** Automate training data generation
5. **Deep Learning:** Train 3D reconstruction network
6. **Validation:** Compare with real Raspberry Pi captures

---

## 📧 Questions?

This tutorial was created specifically for your Wi-Fi 3D reconstruction project. If you hit any issues or need clarification on RF concepts, just ask!

**Good luck with your research! 🎓**

---

**Tutorial Version:** 1.0  
**Last Updated:** March 2026  
**Created for:** Uday's Wi-Fi RF Simulation Project
