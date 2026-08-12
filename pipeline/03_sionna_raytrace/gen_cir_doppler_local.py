#!/usr/bin/env python3
"""
gen_cir_doppler_local.py
========================
Local, multiprocessed tri-band Sionna RT generator with Doppler support.

Drop-in replacement for the Colab v6 notebook for RTX-3060-class GPUs.

Pipeline:
    [prep workers]  -->  [GPU worker (main)]  -->  [writer workers]
       cpu                 cuda (serial)             cpu  (savez)

Per-frame output (cir.npz) contains BOTH:
  - cir_{band}         : (n_tx, n_rx, n_taps_static)        complex64  -- backward-compat with v6
  - delays_{band}      : (n_taps_static,)                   float32
  - cir_time_{band}    : (n_tx, n_rx, n_taps_time, T)       complex64  -- NEW, Doppler-evolved
  - delays_time_{band} : (n_taps_time,)                     float32
  - path_amp_{band}    : (n_tx, n_rx, K, T)                 complex64  -- NEW, top-K paths over time
  - path_delay_{band}  : (n_tx, n_rx, K)                    float32
  - path_doppler_{band}: (n_tx, n_rx, K)                    float32    -- NEW, per-path Doppler (Hz)
  - path_valid_{band}  : (n_tx, n_rx, K)                    bool
  - body_velocity      : (3,) float32 (m/s assigned to body shape)
  - metadata: n_tx, n_rx, n_taps_static, n_taps_time, K, T, doppler_fs_hz, freqs

Usage:
    python gen_cir_doppler_local.py --frames-root /path/to/full_motion_frames \\
                                    --room-obj    /path/to/room.obj \\
                                    --workers     3 \\
                                    --samples-per-src 500000
    python gen_cir_doppler_local.py --smoke ...   # single-frame end-to-end test
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import multiprocessing as mp
import os
import re
import shutil
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, Future
from pathlib import Path

import numpy as np

# ════════════════════════════════════════════════════════════════════════════
# Static config -- matches the ML Lab digital twin
# ════════════════════════════════════════════════════════════════════════════
BANDS = {
    "24ghz": 2.4e9,
    "5ghz":  5.0e9,
    "60ghz": 60.0e9,
}

# Bulk-body 'skin' Gabriel / IT'IS averaged dielectrics per band.
BODY_DIELECTRIC = {
    "24ghz": dict(eps=38.0, sigma=1.46),
    "5ghz":  dict(eps=35.8, sigma=3.06),
    "60ghz": dict(eps=7.98, sigma=36.4),
}

TX_POSITIONS = [
    [-0.10, 1.828, 2.20],
    [ 0.00, 1.828, 2.20],
    [ 0.10, 1.828, 2.20],
]
RX_POSITIONS = [
    [-2.30, -1.68, 1.80],
    [ 2.30, -1.68, 1.80],
    [ 2.30,  1.68, 1.80],
    [-2.30,  1.68, 1.80],
]

# Solver / CIR shape
MAX_DEPTH       = 5
N_TAPS_STATIC   = 256       # for cir_{band}        (v6 compatible)
N_TAPS_TIME     = 64        # for cir_time_{band}   (Doppler-evolved, disk-friendly)
N_PATHS_MAX     = 25        # per (tx, rx) top-K paths kept

# Doppler -- replicates the previous best-results setup
DOPPLER_FS_HZ      = 200.0
DOPPLER_TIME_STEPS = 8
AMASS_FPS          = 60.0   # finite-diff body centroid velocity uses this

# XML template -- shapes have IDs so we can set velocity via scene.get(id)
XML_TEMPLATE = """<?xml version="1.0" encoding="utf-8"?>
<scene version="3.0.0">
    <bsdf type="itu-radio-material" id="mat_room">
        <string name="type" value="concrete"/>
    </bsdf>
    <bsdf type="itu-radio-material" id="body_skin">
        <string name="type" value="concrete"/>
    </bsdf>
    <shape type="obj" id="room_mesh">
        <string name="filename" value="{room_obj}"/>
        <ref id="mat_room"/>
    </shape>
    <shape type="obj" id="body_mesh">
        <string name="filename" value="{body_obj}"/>
        <ref id="body_skin"/>
    </shape>
</scene>
"""

SEQ_DONE_MARKER = "_sequence_cir_done.json"

# ════════════════════════════════════════════════════════════════════════════
# Module-level helpers used by both main + prep workers
# ════════════════════════════════════════════════════════════════════════════
_OBJ_BAD_PREFIXES = ("mtllib", "usemtl", "g ")

def strip_obj(src: str, dst: str) -> None:
    """Strip mtllib/usemtl/g lines so Mitsuba binds BSDF by <ref id=>."""
    with open(src) as f:
        content = f.read()
    out_lines = []
    for ln in content.split("\n"):
        if any(ln.startswith(b) for b in _OBJ_BAD_PREFIXES):
            continue
        if ln.strip() == "g":
            continue
        out_lines.append(ln)
    with open(dst, "w") as f:
        f.write("\n".join(out_lines))


def read_obj_centroid(obj_path: str) -> np.ndarray:
    """Mean of vertex coordinates -- cheap proxy for bulk body position."""
    xs, ys, zs = [], [], []
    with open(obj_path) as f:
        for ln in f:
            if ln.startswith("v "):
                p = ln.split()
                xs.append(float(p[1])); ys.append(float(p[2])); zs.append(float(p[3]))
    if not xs:
        return np.zeros(3, dtype=np.float32)
    return np.array([np.mean(xs), np.mean(ys), np.mean(zs)], dtype=np.float32)


def body_velocity_from_objs(curr_obj: str, next_obj: str, dt_s: float) -> np.ndarray:
    """Bulk body velocity via centroid finite-difference. Returns m/s in world frame.

    NOTE: With the body pinned at origin (as in the current dataset), centroid
    motion is small -- the bulk-body Doppler this produces will be weak.
    The intra-body micro-Doppler from limbs is NOT captured unless the body
    is split into multiple shapes per frame (future work). Set non-zero values
    here so Sionna has *something* to Doppler-shift the paths with.
    """
    c0 = read_obj_centroid(curr_obj)
    c1 = read_obj_centroid(next_obj)
    return ((c1 - c0) / dt_s).astype(np.float32)


# ════════════════════════════════════════════════════════════════════════════
# CPU prep worker  (module-level so it pickles cleanly on Windows-spawn)
# ════════════════════════════════════════════════════════════════════════════
def prep_frame(args):
    """args = (fid, frame_dir, next_frame_dir, room_obj_src, scratch_root)

    Returns ('ok', fid, xml_path, velocity_list, scratch_dir)
        or  ('err', fid, error_msg, None, None)
    """
    fid, frame_dir, next_frame_dir, room_obj_src, scratch_root = args
    try:
        scratch = os.path.join(scratch_root, f"frame_{fid}")
        os.makedirs(scratch, exist_ok=True)

        body_src   = os.path.join(frame_dir, "body.obj")
        if not (os.path.exists(body_src) and os.path.getsize(body_src) > 0):
            return ("err", fid, "body.obj missing or 0-byte", None, None)

        body_clean = os.path.join(scratch, "body_clean.obj")
        room_clean = os.path.join(scratch, "room_clean.obj")
        strip_obj(body_src,      body_clean)
        strip_obj(room_obj_src,  room_clean)

        # Velocity from centroid finite-diff
        if next_frame_dir is not None:
            next_body = os.path.join(next_frame_dir, "body.obj")
            if os.path.exists(next_body) and os.path.getsize(next_body) > 0:
                vel = body_velocity_from_objs(body_src, next_body, 1.0 / AMASS_FPS)
            else:
                vel = np.zeros(3, dtype=np.float32)
        else:
            vel = np.zeros(3, dtype=np.float32)

        xml_path = os.path.join(scratch, "scene.xml")
        with open(xml_path, "w") as f:
            f.write(XML_TEMPLATE.format(
                room_obj=os.path.abspath(room_clean),
                body_obj=os.path.abspath(body_clean),
            ))
        return ("ok", fid, xml_path, vel.tolist(), scratch)
    except Exception as e:
        return ("err", fid, f"{type(e).__name__}: {e}", None, None)


# ════════════════════════════════════════════════════════════════════════════
# Writer worker  (also module-level for spawn compat)
# ════════════════════════════════════════════════════════════════════════════
def save_result(args):
    """args = (out_path, tmp_path, payload_dict, scratch_to_cleanup)"""
    out_path, tmp_path, payload, scratch_to_cleanup = args
    try:
        with open(tmp_path, "wb") as fh:
            np.savez_compressed(fh, **payload)
        os.replace(tmp_path, out_path)
        if scratch_to_cleanup and os.path.isdir(scratch_to_cleanup):
            shutil.rmtree(scratch_to_cleanup, ignore_errors=True)
        return ("ok", out_path)
    except Exception as e:
        if os.path.exists(tmp_path):
            try: os.remove(tmp_path)
            except OSError: pass
        return ("err", out_path, f"{type(e).__name__}: {e}")


# ════════════════════════════════════════════════════════════════════════════
# GPU-side feature extraction  (numpy-only, called from main process after
# the Sionna call returns numpy arrays via out_type='numpy')
# ════════════════════════════════════════════════════════════════════════════
def _to_complex(a):
    if isinstance(a, (list, tuple)):
        re_ = np.asarray(a[0], dtype=np.float32)
        im_ = np.asarray(a[1], dtype=np.float32)
        return (re_ + 1j * im_).astype(np.complex64)
    arr = np.asarray(a)
    return (arr.real + 1j * arr.imag).astype(np.complex64)


def _squeeze_to_4d(a_c, n_rx, n_tx, T):
    """Squeeze antenna/batch singletons; expect (n_rx, n_tx, n_paths, T)."""
    a_sq = np.squeeze(a_c)
    if a_sq.ndim == 4 and a_sq.shape[0] == n_rx and a_sq.shape[1] == n_tx and a_sq.shape[-1] == T:
        return a_sq
    while a_sq.ndim > 4:
        shrunk = False
        for ax, sz in enumerate(a_sq.shape):
            if sz == 1:
                a_sq = np.squeeze(a_sq, axis=ax); shrunk = True; break
        if not shrunk:
            break
    if a_sq.ndim != 4 or a_sq.shape[0] != n_rx or a_sq.shape[1] != n_tx or a_sq.shape[-1] != T:
        raise ValueError(
            f"cannot align a-tensor: shape={a_sq.shape}, expected "
            f"(n_rx={n_rx}, n_tx={n_tx}, n_paths, T={T})"
        )
    return a_sq


def extract_features(a_t, tau, doppler, n_tx, n_rx,
                     n_taps_static, n_taps_time, n_paths_max, n_time_steps):
    a_c  = _to_complex(a_t)
    a_sq = _squeeze_to_4d(a_c, n_rx, n_tx, n_time_steps)
    n_paths = a_sq.shape[2]

    tau_sq = np.squeeze(np.asarray(tau, dtype=np.float32))
    if tau_sq.ndim != 3 or tau_sq.shape != (n_rx, n_tx, n_paths):
        raise ValueError(
            f"tau shape {tau_sq.shape} != (n_rx={n_rx}, n_tx={n_tx}, n_paths={n_paths})"
        )

    if doppler is not None:
        dop_sq = np.squeeze(np.asarray(doppler, dtype=np.float32))
        if dop_sq.shape != tau_sq.shape:
            dop_sq = np.zeros_like(tau_sq)
    else:
        dop_sq = np.zeros_like(tau_sq)

    valid = tau_sq > 0
    if not np.any(valid):
        return {
            "cir":          np.zeros((n_tx, n_rx, n_taps_static), dtype=np.complex64),
            "delays":       np.linspace(0, 1e-7, n_taps_static, dtype=np.float32),
            "cir_time":     np.zeros((n_tx, n_rx, n_taps_time, n_time_steps), dtype=np.complex64),
            "delays_time":  np.linspace(0, 1e-7, n_taps_time, dtype=np.float32),
            "path_amp":     np.zeros((n_tx, n_rx, n_paths_max, n_time_steps), dtype=np.complex64),
            "path_delay":   np.zeros((n_tx, n_rx, n_paths_max), dtype=np.float32),
            "path_doppler": np.zeros((n_tx, n_rx, n_paths_max), dtype=np.float32),
            "path_valid":   np.zeros((n_tx, n_rx, n_paths_max), dtype=bool),
        }

    tau_max = float(tau_sq[valid].max())

    # --- Static CIR (compat layout, taken at t=0) ---
    dt_s = tau_max / max(n_taps_static - 1, 1)
    delays_static = np.arange(n_taps_static, dtype=np.float32) * dt_s
    cir_static = np.zeros((n_tx, n_rx, n_taps_static), dtype=np.complex64)
    idx_static = np.clip(np.round(tau_sq / dt_s).astype(np.int64), 0, n_taps_static - 1)

    rxg, txg, _pg = np.meshgrid(
        np.arange(n_rx), np.arange(n_tx), np.arange(n_paths), indexing="ij"
    )
    a_t0 = a_sq[..., 0]
    np.add.at(cir_static, (txg[valid], rxg[valid], idx_static[valid]), a_t0[valid])

    # --- Time-evolved CIR (Doppler) on smaller tap grid ---
    dt_t = tau_max / max(n_taps_time - 1, 1)
    delays_time = np.arange(n_taps_time, dtype=np.float32) * dt_t
    cir_time = np.zeros((n_tx, n_rx, n_taps_time, n_time_steps), dtype=np.complex64)
    idx_time = np.clip(np.round(tau_sq / dt_t).astype(np.int64), 0, n_taps_time - 1)
    for t in range(n_time_steps):
        a_ts = a_sq[..., t]
        np.add.at(cir_time, (txg[valid], rxg[valid], idx_time[valid], t), a_ts[valid])

    # --- Per-path top-K arrays, picked by |a| at t=0 per (tx, rx) ---
    path_amp     = np.zeros((n_tx, n_rx, n_paths_max, n_time_steps), dtype=np.complex64)
    path_delay   = np.zeros((n_tx, n_rx, n_paths_max), dtype=np.float32)
    path_doppler = np.zeros((n_tx, n_rx, n_paths_max), dtype=np.float32)
    path_valid_o = np.zeros((n_tx, n_rx, n_paths_max), dtype=bool)
    amp0 = np.abs(a_t0)
    for ri in range(n_rx):
        for ti in range(n_tx):
            v = valid[ri, ti]
            if not np.any(v):
                continue
            score = amp0[ri, ti] * v.astype(np.float32)
            order = np.argsort(-score)
            k = min(int(v.sum()), n_paths_max)
            sel = order[:k]
            path_amp[ti, ri, :k, :] = a_sq[ri, ti, sel, :]
            path_delay[ti, ri, :k]  = tau_sq[ri, ti, sel]
            path_doppler[ti, ri, :k]= dop_sq[ri, ti, sel]
            path_valid_o[ti, ri, :k]= True

    return {
        "cir": cir_static,                "delays": delays_static,
        "cir_time": cir_time,             "delays_time": delays_time,
        "path_amp": path_amp,             "path_delay": path_delay,
        "path_doppler": path_doppler,     "path_valid": path_valid_o,
    }


# ════════════════════════════════════════════════════════════════════════════
# GPU worker  -- runs in main process (we serialize Sionna calls so the
# single laptop GPU is never asked to host two contexts at once).
# ════════════════════════════════════════════════════════════════════════════
class GPUSim:
    def __init__(self, samples_per_src: int):
        import torch                                        # noqa: F401  (lazy)
        import sionna                                       # noqa: F401
        from sionna.rt import (
            load_scene, Transmitter, Receiver, PlanarArray, PathSolver, RadioMaterial
        )
        self.torch         = torch
        self.load_scene    = load_scene
        self.Transmitter   = Transmitter
        self.Receiver      = Receiver
        self.PlanarArray   = PlanarArray
        self.PathSolver    = PathSolver
        self.RadioMaterial = RadioMaterial
        self.samples_per_src = int(samples_per_src)
        print(f"[gpu] sionna={sionna.__version__}  torch={torch.__version__}  "
              f"cuda={torch.cuda.is_available()}  samples_per_src={self.samples_per_src}")

    def _run_one_band(self, xml_path, freq_hz, band_name, body_velocity):
        scene = self.load_scene(xml_path)
        scene.frequency = freq_hz

        # Body material per band
        d = BODY_DIELECTRIC[band_name]
        try:
            mat = self.RadioMaterial(name="body_skin",
                                     relative_permittivity=d["eps"],
                                     conductivity=d["sigma"])
            scene.add(mat)
        except Exception:
            try:
                m = scene.radio_materials["body_skin"]
                m.relative_permittivity = d["eps"]
                m.conductivity          = d["sigma"]
            except Exception as e:
                print(f"  !! material override failed for {band_name}: {e}")

        ant = self.PlanarArray(num_rows=1, num_cols=1,
                               vertical_spacing=0.5, horizontal_spacing=0.5,
                               pattern="tr38901", polarization="V")
        scene.tx_array = ant
        scene.rx_array = ant
        for ti, pos in enumerate(TX_POSITIONS):
            scene.add(self.Transmitter(name=f"tx{ti}", position=pos,
                                       orientation=[0., 0., 0.]))
        for ri, pos in enumerate(RX_POSITIONS):
            scene.add(self.Receiver(name=f"rx{ri}", position=pos,
                                    orientation=[0., 0., 0.]))

        # Velocities: Tx/Rx static, body moves with provided velocity
        zero = [0., 0., 0.]
        for ti in range(len(TX_POSITIONS)):
            try: scene.get(f"tx{ti}").velocity = zero
            except Exception: pass
        for ri in range(len(RX_POSITIONS)):
            try: scene.get(f"rx{ri}").velocity = zero
            except Exception: pass
        body_set = False
        for body_id in ("body_mesh", "body", "body_skin"):
            try:
                obj = scene.get(body_id)
                if obj is not None:
                    obj.velocity = list(map(float, body_velocity))
                    body_set = True
                    break
            except Exception:
                continue
        if not body_set:
            # Fallback: walk all scene objects, set velocity on whichever isn't tx/rx/room
            try:
                for name, obj in getattr(scene, "objects", {}).items():
                    if name.startswith(("tx", "rx", "room")):
                        continue
                    try:
                        obj.velocity = list(map(float, body_velocity)); body_set = True; break
                    except Exception:
                        continue
            except Exception:
                pass

        solver = self.PathSolver()
        paths  = solver(scene,
                        max_depth=MAX_DEPTH,
                        samples_per_src=self.samples_per_src,
                        los=True,
                        specular_reflection=True,
                        diffuse_reflection=False,
                        refraction=True)

        a_t, tau = paths.cir(sampling_frequency=DOPPLER_FS_HZ,
                             num_time_steps=DOPPLER_TIME_STEPS,
                             normalize_delays=False,
                             out_type="numpy")
        try:
            doppler = np.asarray(paths.doppler, dtype=np.float32)
        except Exception:
            doppler = None

        feats = extract_features(a_t, tau, doppler,
                                 n_tx=len(TX_POSITIONS), n_rx=len(RX_POSITIONS),
                                 n_taps_static=N_TAPS_STATIC,
                                 n_taps_time=N_TAPS_TIME,
                                 n_paths_max=N_PATHS_MAX,
                                 n_time_steps=DOPPLER_TIME_STEPS)

        del scene, solver, paths, a_t, tau, doppler
        if self.torch.cuda.is_available():
            self.torch.cuda.empty_cache()
        gc.collect()
        return feats

    def simulate(self, xml_path, body_velocity):
        out = {}
        for band_name, freq_hz in BANDS.items():
            try:
                feats = self._run_one_band(xml_path, freq_hz, band_name, body_velocity)
            except RuntimeError as e:
                msg = str(e).lower()
                if "out of memory" in msg or "cuda" in msg:
                    # OOM backoff: halve samples_per_src, retry once
                    self.samples_per_src = max(self.samples_per_src // 2, 50_000)
                    if self.torch.cuda.is_available():
                        self.torch.cuda.empty_cache()
                    print(f"  ⚠ CUDA OOM on {band_name}; "
                          f"retrying with samples_per_src={self.samples_per_src}")
                    feats = self._run_one_band(xml_path, freq_hz, band_name, body_velocity)
                else:
                    raise
            for k, v in feats.items():
                out[f"{k}_{band_name}"] = v
        out["body_velocity"]   = np.asarray(body_velocity, dtype=np.float32)
        out["n_tx"]            = np.int32(len(TX_POSITIONS))
        out["n_rx"]            = np.int32(len(RX_POSITIONS))
        out["n_taps_static"]   = np.int32(N_TAPS_STATIC)
        out["n_taps_time"]     = np.int32(N_TAPS_TIME)
        out["n_paths_max"]     = np.int32(N_PATHS_MAX)
        out["n_time_steps"]    = np.int32(DOPPLER_TIME_STEPS)
        out["doppler_fs_hz"]   = np.float32(DOPPLER_FS_HZ)
        out["freq_24ghz"]      = np.float64(BANDS["24ghz"])
        out["freq_5ghz"]       = np.float64(BANDS["5ghz"])
        out["freq_60ghz"]      = np.float64(BANDS["60ghz"])
        return out


# ════════════════════════════════════════════════════════════════════════════
# Frame discovery + sequence marker helpers
# ════════════════════════════════════════════════════════════════════════════
def list_sequences(frames_root: str):
    return sorted(d for d in os.listdir(frames_root)
                  if os.path.isdir(os.path.join(frames_root, d)))


def list_frames(seq_dir: str):
    return sorted(d for d in os.listdir(seq_dir) if d.startswith("frame_"))


def seq_done_path(seq_dir: str) -> str:
    return os.path.join(seq_dir, SEQ_DONE_MARKER)


def is_seq_done(seq_dir: str, full_n: int) -> bool:
    p = seq_done_path(seq_dir)
    if not os.path.exists(p):
        return False
    try:
        with open(p) as f:
            info = json.load(f)
        return info.get("status") == "complete" and info.get("frame_count") == full_n
    except Exception:
        return False


def write_seq_done(seq_dir: str, seq_name: str, full_n: int):
    with open(seq_done_path(seq_dir), "w") as f:
        json.dump({"sequence": seq_name, "frame_count": full_n,
                   "status": "complete",
                   "completed_at": time.strftime("%Y-%m-%d %H:%M:%S")}, f, indent=2)


def all_frames_have_cir(seq_dir: str, frames):
    for fr in frames:
        if not os.path.exists(os.path.join(seq_dir, fr, "cir.npz")):
            return False
    return True


# ════════════════════════════════════════════════════════════════════════════
# Main sweep with prep/write overlap
# ════════════════════════════════════════════════════════════════════════════
def run_sweep(args):
    frames_root = args.frames_root
    room_obj    = args.room_obj
    out_name    = args.out_name
    scratch     = args.scratch_dir
    os.makedirs(scratch, exist_ok=True)

    sim = GPUSim(samples_per_src=args.samples_per_src)

    seqs = list_sequences(frames_root)
    if not seqs:
        raise SystemExit(f"no sequences under {frames_root}")

    # Apply restart
    if args.start_sequence:
        if args.start_sequence not in seqs:
            raise SystemExit(f"--start-sequence {args.start_sequence!r} not found")
        seqs = seqs[seqs.index(args.start_sequence):]

    print(f"sweeping {len(seqs)} sequences from {frames_root}")
    n_total = sum(len(list_frames(os.path.join(frames_root, s))) for s in seqs)
    print(f"total frame folders: {n_total:,}")

    n_done = n_skip = n_err = processed = 0
    t0 = time.time()

    # Pools
    prep_pool   = ProcessPoolExecutor(max_workers=args.workers)
    writer_pool = ProcessPoolExecutor(max_workers=max(1, args.writers))
    in_flight_writes: list[Future] = []

    try:
        for si, seq in enumerate(seqs):
            sd = os.path.join(frames_root, seq)
            full_frames = list_frames(sd)
            if not full_frames:
                continue

            # Apply per-sequence start-frame only for first seq under restart
            active = full_frames
            if args.start_sequence and si == 0 and args.start_frame is not None:
                if args.start_frame in full_frames:
                    active = full_frames[full_frames.index(args.start_frame):]
                else:
                    # numeric match
                    target = int(re.search(r"\d+", str(args.start_frame)).group())
                    for i, fr in enumerate(full_frames):
                        m = re.search(r"\d+$", fr)
                        if m and int(m.group()) == target:
                            active = full_frames[i:]; break

            if args.skip_existing and is_seq_done(sd, len(full_frames)):
                n_skip += len(active); processed += len(active)
                print(f"[seq skip] {si+1}/{len(seqs)} {seq} ({len(active)} marked complete)")
                continue

            print(f"[seq {si+1}/{len(seqs)}] {seq}  ({len(active)} active)")
            seq_had_err = False

            # Build (fid, frame_dir, next_frame_dir) and pre-submit prep
            prep_args_list = []
            for i, fr in enumerate(active):
                fd = os.path.join(sd, fr)
                out_path = os.path.join(fd, out_name)
                if args.skip_existing and os.path.exists(out_path):
                    n_skip += 1; processed += 1
                    continue
                # next frame for velocity
                next_fd = None
                # next frame index in full_frames, not just active
                full_idx = full_frames.index(fr) if fr in full_frames else -1
                if 0 <= full_idx < len(full_frames) - 1:
                    next_fd = os.path.join(sd, full_frames[full_idx + 1])
                fid = f"{seq}__{fr}"
                prep_args_list.append((fid, fd, next_fd, room_obj, scratch))

            if not prep_args_list:
                # Maybe write sequence marker
                if all_frames_have_cir(sd, full_frames):
                    write_seq_done(sd, seq, len(full_frames))
                continue

            # Submit a lookahead window of prep tasks
            lookahead = max(args.workers * 2, 2)
            iterator = iter(prep_args_list)
            in_flight_prep: dict[str, Future] = {}
            order: list[str] = []

            def submit_next():
                try:
                    a = next(iterator)
                except StopIteration:
                    return False
                fid = a[0]
                in_flight_prep[fid] = prep_pool.submit(prep_frame, a)
                order.append(fid)
                return True

            for _ in range(lookahead):
                if not submit_next():
                    break

            # Drain in submission order (preserves frame order on disk)
            while order:
                fid = order.pop(0)
                fut = in_flight_prep.pop(fid)
                status, *rest = fut.result()
                # Eagerly refill prep slots
                submit_next()

                if status != "ok":
                    n_err += 1; processed += 1; seq_had_err = True
                    print(f"  PREP-ERR {fid}: {rest[0]}")
                    continue

                _, xml_path, vel, scratch_dir = rest
                seq_name, fr = fid.split("__", 1)
                out_dir = os.path.join(frames_root, seq_name, fr)
                out_path = os.path.join(out_dir, out_name)
                tmp_path = out_path + ".tmp"

                t_f = time.time()
                try:
                    payload = sim.simulate(xml_path, vel)
                    in_flight_writes.append(
                        writer_pool.submit(save_result,
                                           (out_path, tmp_path, payload, scratch_dir))
                    )
                    n_done += 1; processed += 1
                    dt_f = time.time() - t_f
                    if args.verbose or processed % args.log_every == 0:
                        rate = processed / max(time.time() - t0, 1e-6)
                        eta_h = (n_total - processed) / max(rate, 1e-6) / 3600
                        nz0 = float(np.max(np.abs(payload["cir_24ghz"]))) if "cir_24ghz" in payload else 0
                        print(f"  {fr}  vel={[f'{v:+.3f}' for v in vel]}  "
                              f"|cir_24g|max={nz0:.3e}  t={dt_f:4.1f}s  "
                              f"prog {processed:,}/{n_total:,}  "
                              f"rate {rate:.2f} fps  ETA {eta_h:.2f}h")
                except KeyboardInterrupt:
                    print("\nInterrupted by user.")
                    raise
                except Exception as e:
                    n_err += 1; processed += 1; seq_had_err = True
                    print(f"  GPU-ERR {fr}: {type(e).__name__}: {e}")
                    traceback.print_exc()
                    if os.path.exists(tmp_path):
                        try: os.remove(tmp_path)
                        except OSError: pass

                # Periodically drain finished writes
                if len(in_flight_writes) >= max(args.writers * 4, 8):
                    still = []
                    for w in in_flight_writes:
                        if w.done():
                            try:
                                w.result()
                            except Exception as e:
                                print(f"  WRITE-ERR: {e}")
                        else:
                            still.append(w)
                    in_flight_writes = still

            # Drain remaining writes for this sequence before marker
            for w in in_flight_writes:
                try:
                    w.result()
                except Exception as e:
                    print(f"  WRITE-ERR (drain): {e}")
            in_flight_writes = []

            if not seq_had_err and all_frames_have_cir(sd, full_frames):
                write_seq_done(sd, seq, len(full_frames))

    finally:
        # Drain everything
        for w in in_flight_writes:
            try: w.result()
            except Exception: pass
        prep_pool.shutdown(wait=True)
        writer_pool.shutdown(wait=True)

    print()
    print("FULL SWEEP DONE")
    print(f"  new frames  : {n_done:,}")
    print(f"  skipped     : {n_skip:,}")
    print(f"  errors      : {n_err:,}")
    print(f"  wall time   : {(time.time()-t0)/3600:.2f} h")


# ════════════════════════════════════════════════════════════════════════════
# Smoke test
# ════════════════════════════════════════════════════════════════════════════
def run_smoke(args):
    seqs = list_sequences(args.frames_root)
    for seq in seqs:
        sd = os.path.join(args.frames_root, seq)
        frs = list_frames(sd)
        if len(frs) < 2:
            continue
        fr  = frs[0]
        nxt = frs[1]
        fd  = os.path.join(sd, fr)
        ndr = os.path.join(sd, nxt)
        if not os.path.exists(os.path.join(fd, "body.obj")):
            continue
        print(f"smoke: seq={seq}  frame={fr}  next={nxt}")

        os.makedirs(args.scratch_dir, exist_ok=True)
        status, fid, xml_path, vel, scratch = prep_frame(
            (f"{seq}__{fr}", fd, ndr, args.room_obj, args.scratch_dir)
        )
        if status != "ok":
            raise SystemExit(f"prep failed: {xml_path}")
        print(f"  prep OK   xml={xml_path}  velocity={vel}")

        sim = GPUSim(samples_per_src=args.samples_per_src)
        t0 = time.time()
        result = sim.simulate(xml_path, vel)
        dt = time.time() - t0
        print(f"  sim wall  : {dt:.2f}s")
        for b in BANDS:
            ct = result[f"cir_time_{b}"]
            pd = result[f"path_doppler_{b}"]
            mc = float(np.max(np.abs(ct))) if ct.size else 0.0
            md = float(np.max(np.abs(pd))) if pd.size else 0.0
            print(f"  {b:>5}: cir_time {ct.shape}  max|cir|={mc:.3e}  max|doppler|={md:.2f} Hz")
        if all(np.max(np.abs(result[f"cir_{b}"])) == 0 for b in BANDS):
            raise SystemExit("ALL bands returned zero CIR")
        print("  SMOKE OK")
        return
    raise SystemExit("no frame found with body.obj")


# ════════════════════════════════════════════════════════════════════════════
# CLI
# ════════════════════════════════════════════════════════════════════════════
def parse_args():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--frames-root", required=True,
                   help="root with per-sequence subdirs containing frame_*/body.obj")
    p.add_argument("--room-obj", required=True, help="path to static room.obj")
    p.add_argument("--scratch-dir", default=os.path.join(os.getcwd(), "sionna_scratch"),
                   help="local scratch dir for cleaned OBJs + XML")
    p.add_argument("--out-name", default="cir.npz",
                   help="per-frame output filename written into each frame dir")
    p.add_argument("--workers", type=int, default=3,
                   help="CPU prep workers (default 3; safe for 8-core laptops)")
    p.add_argument("--writers", type=int, default=2,
                   help="CPU writer workers for savez_compressed (default 2)")
    p.add_argument("--samples-per-src", type=int, default=500_000,
                   help="Sionna samples_per_src; 6GB VRAM safe default 500k")
    p.add_argument("--log-every", type=int, default=50,
                   help="print a progress line every N frames")
    p.add_argument("--verbose", action="store_true",
                   help="print every frame's status (overrides --log-every)")
    p.add_argument("--skip-existing", action="store_true", default=True,
                   help="skip frames where cir.npz already exists")
    p.add_argument("--no-skip-existing", dest="skip_existing", action="store_false")
    p.add_argument("--start-sequence", default=None,
                   help="restart: name of sequence to start at")
    p.add_argument("--start-frame", default=None,
                   help="restart: frame folder name OR frame number to start at")
    p.add_argument("--smoke", action="store_true",
                   help="run a single-frame end-to-end test and exit")
    return p.parse_args()


def main():
    args = parse_args()
    if args.smoke:
        run_smoke(args)
    else:
        run_sweep(args)


if __name__ == "__main__":
    # spawn-friendly for Windows + Linux + macOS
    try:
        mp.set_start_method("spawn", force=False)
    except RuntimeError:
        pass
    main()
