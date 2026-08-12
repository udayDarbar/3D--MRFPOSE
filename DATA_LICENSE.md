# Data, documentation and configuration licence

## Summary

| Component | Licence |
|---|---|
| Code — `pipeline/`, `model/`, `train.py`, `eval.py`, `verify_dataset.py` | **MIT** — see [LICENSE](LICENSE) |
| Docs, configs, splits — `docs/`, `configs/`, `splits/`, `README.md` | **CC BY-NC 4.0** |
| AMASS motion data | **Not distributed.** AMASS licence applies. |
| SMPL-X body models | **Not distributed.** SMPL-X licence applies. |
| Data you generate with this pipeline | Governed by AMASS + SMPL-X terms — **non-commercial** |

---

## Why no dataset is distributed

**The benchmark HDF5 is not redistributed.** The channel-impulse-response arrays and joint
arrays are derived works of AMASS motion capture and SMPL-X body models, whose licences are
non-commercial and do not permit redistribution of derived data.

Rather than distribute a restricted subset or nothing at all, this repository releases
**everything not so restricted** — the full generation pipeline, the exact motion identifier
list, the body-variant parameters, the complete simulation configuration, the frozen splits,
the model code, and an integrity checker. With those, you regenerate the benchmark yourself
from source data you obtain under your own licence agreement.

See `configs/` — that directory exists precisely so that regeneration reproduces *this*
benchmark rather than a fresh random draw.

---

## Documentation and configuration — CC BY-NC 4.0

`docs/`, `configs/`, `splits/` and `README.md` are licensed under
[Creative Commons Attribution-NonCommercial 4.0 International](https://creativecommons.org/licenses/by-nc/4.0/).

You may share and adapt this material for non-commercial purposes with appropriate credit.

The non-commercial term is deliberate and is **not** a claim of unusual restriction on our
part: it aligns the metadata with the AMASS and SMPL-X terms that already govern any data you
produce from it. A permissive licence here would imply a freedom the underlying data does not
grant.

---

## Upstream terms you must satisfy

### AMASS
<https://amass.is.tue.mpg.de>

Register and accept the AMASS licence before downloading. Subsets required for this
benchmark: **CMU** and **ACCAD**. Exact sequence identifiers are in `configs/motions.txt`.

AMASS is for **non-commercial research and educational purposes only**. Cite:

> Mahmood, N., Ghorbani, N., Troje, N. F., Pons-Moll, G., & Black, M. J. (2019).
> *AMASS: Archive of Motion Capture as Surface Shapes.* ICCV 2019.

The CMU subset additionally originates from the CMU Graphics Lab Motion Capture Database
(<http://mocap.cs.cmu.edu>); the ACCAD subset from the Advanced Computing Center for the Arts
and Design, Ohio State University.

### SMPL-X
<https://smpl-x.is.tue.mpg.de>

Register and accept the SMPL-X licence before downloading the body models. **Non-commercial
research use only.** Cite:

> Pavlakos, G., Choutas, V., Ghorbani, N., Bolkart, T., Osman, A. A. A., Tzionas, D., &
> Black, M. J. (2019). *Expressive Body Capture: 3D Hands, Face, and Body from a Single
> Image.* CVPR 2019.

### Sionna
<https://nvlabs.github.io/sionna/> — Apache 2.0. Version 2.0.1 was used.

---

## Attribution

Room geometry derives from measurements of the Machine Learning Lab at LSU Shreveport and is
described in `configs/generation_params.json` and `pipeline/02_blender_smplx/`. The published
room dimensions are released under the CC BY-NC 4.0 terms above.

---

## What this repository does not claim

Nothing here grants you rights to AMASS or SMPL-X. Obtaining those is your responsibility and
is governed solely by agreements between you and their respective providers. If your intended
use is commercial, this pipeline is not a route around those restrictions — the generated data
inherits them.
