#!/usr/bin/env python3
"""Generate the three figures of paper/paper.typ as vector PDFs.

Run from the repository root: python3 paper/make_figures.py
Add --png to also write 300-DPI previews, which the paper does not use.

The release stores only rounded headline values for the original spherical/PAL study, so Figures 1 and 2
recompute those curves in NumPy with the equations of sim/p05_sandbox_worker.py and require exact agreement
with evidence/results.json. Figure 3 verifies evidence/harris_thick_audit.json directly against a live run of
sim/p05_harris_thick_audit.py. Figures are drawn at their placed width, so font sizes print at true size.
"""
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sim"))
import p05_harris_thick_audit as harris_audit

OUT = ROOT / "paper" / "figures"


def load(name):
    return json.loads((ROOT / "evidence" / name).read_text(encoding="utf-8"))


results = load("results.json")
expected = load("expected.json")
receipt = load("receipt.json")
audit = load("lean_audit.json")
FROZEN = expected["frozen_parameters"]
LIMITS = expected["tolerances"]

WIDTH = 6.80  # placed width in inches (letter page, 0.85 in side margins)

# Study inputs, as set in sim/p05_sandbox_worker.py
N_CR39, N_HIGH = FROZEN["n_cr39"], FROZEN["n_high_index"]
WRAP_DEG = FROZEN["wrap_breakdown_angle_deg"]
ANGLES = (0.0, 4.0, 8.0, 10.0, 12.0, 15.0, 18.0, 20.0, WRAP_DEG)
STEP = 1e-5  # ray-bundle half width (m)
THIN = 1e-5  # center thickness of the thin-lens limit (m)
LENSES = {  # back-vertex power (D), front power (D), center thickness (m), index
    "m8_8base": (-8.0, 8.0, 2.0e-3, N_HIGH),
    "m8_1base": (-8.0, 1.0, 1.5e-3, N_HIGH),
    "m4": (-4.0, 3.0, 1.8e-3, N_CR39),
    "p4": (4.0, 8.0, 4.2e-3, N_CR39),
    "m2": (-2.0, 4.0, 2.0e-3, N_CR39),
}
GRIDS_MM = (0.4, 0.2, 0.1)
ALERT_D = LIMITS["high_wrap_thick_breakdown_D_min"]

# Values quoted in paper.typ that the receipts do not contain
QUOTED = {
    "8-base meridional error at 20 deg": "0.247",
    "1-base meridional error at 22.36 deg": "0.124",
    "-4 D meridional error at 22.36 deg": "0.097",
    "-2 D meridional error at 22.36 deg": "0.062",
    "compensated lens F_s": "-6.924",
    "compensated lens cylinder": "-1.339",
    "map maximum on the 0.4 mm grid": "4.44",
    "lateral position of the map maximum (mm)": "8.1",
}

BLACK = "#000000"
GRID = "#5a6772"
# Okabe-Ito colors
BLUE = "#0072B2"
GREEN = "#009E73"
ORANGE = "#E69F00"
VERMILLION = "#D55E00"
# One color and marker per lens, shared by both panels of Figure 1
LENS_STYLE = {
    "m8_8base": dict(color=VERMILLION, marker="o", markersize=4.2, label="−8 D, 8-base"),
    "m8_1base": dict(color=BLUE, marker="s", markersize=4.0, label="−8 D, 1-base"),
    "m4": dict(color=GREEN, marker="^", markersize=4.6, label="−4 D, 3-base"),
    "p4": dict(color=ORANGE, marker="D", markersize=3.8, label="+4 D, 8-base"),
}
MARK = dict(linewidth=1.5, markeredgecolor=BLACK, markeredgewidth=0.4)
MASK = dict(facecolor="white", edgecolor="none", pad=1.0)
LEGEND = dict(frameon=True, facecolor="white", edgecolor="none", framealpha=1.0, fancybox=False, handlelength=1.8,
              handletextpad=0.5, labelspacing=0.3, borderpad=0.2, borderaxespad=0.2)

# Stop if Liberation Sans is missing instead of silently substituting another font.
font_manager.findfont("Liberation Sans", fallback_to_default=False)
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Liberation Sans", "DejaVu Sans"],
    "mathtext.fontset": "custom",
    "mathtext.rm": "Liberation Sans",
    "mathtext.sf": "Liberation Sans",
    "mathtext.tt": "Liberation Sans",
    "mathtext.cal": "Liberation Sans",
    "mathtext.it": "Liberation Sans:italic",
    "mathtext.bf": "Liberation Sans:bold",
    "mathtext.fallback": None,
    "font.size": 8.5,
    "axes.titlesize": 9,
    "axes.titlepad": 6,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.5,
    "text.color": BLACK,
    "axes.edgecolor": BLACK,
    "axes.labelcolor": BLACK,
    "xtick.color": BLACK,
    "ytick.color": BLACK,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.axisbelow": True,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})


def require(condition, message):
    if not condition:
        raise ValueError(f"Receipt check failed: {message}")


# Vector-Snell ray trace through two spherical surfaces


def lens_radii(f_v, f_1, t_c, n):
    """Surface radii (m) that give the back-vertex power f_v, and the back surface power (D)."""
    f_2 = f_v - f_1 / (1.0 - (t_c / n) * f_1)
    return (n - 1.0) / f_1, (1.0 - n) / f_2, f_2


def refract(points, rays, z_vertex, radius, n_in, n_out):
    """Intersect rays with a sphere through (0, 0, z_vertex) and apply the vector form of Snell's law."""
    k = 1.0 / radius
    relative = points - np.array([0.0, 0.0, z_vertex])
    a = k * np.sum(rays * rays, axis=-1)
    b_half = k * np.sum(relative * rays, axis=-1) - rays[..., 2]
    c = k * np.sum(relative * relative, axis=-1) - 2.0 * relative[..., 2]
    travel = c / (-b_half + np.sqrt(np.maximum(b_half * b_half - a * c, 1e-18)))
    hits = points + travel[..., None] * rays
    normals = np.stack([k * hits[..., 0], k * hits[..., 1], k * (hits[..., 2] - z_vertex) - 1.0], axis=-1)
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    cos_in = -np.sum(normals * rays, axis=-1)
    eta = n_in / n_out
    cos_out = np.sqrt(np.maximum(1.0 - eta**2 * np.maximum(1.0 - cos_in**2, 0.0), 1e-18))
    bent = eta * rays + (eta * cos_in - cos_out)[..., None] * normals
    return hits, bent / np.linalg.norm(bent, axis=-1, keepdims=True)


def trace_lens(points, rays, f_v, f_1, t_c, n):
    r_1, r_2, _ = lens_radii(f_v, f_1, t_c, n)
    hits, inside = refract(points, rays, 0.0, r_1, 1.0, n)
    return refract(hits, inside, t_c, r_2, n, 1.0)


def martin(f_v, n, tilt_deg):
    """Martin sagittal power, induced cylinder, and tangential power (D)."""
    theta = np.radians(tilt_deg)
    sphere = f_v * (1.0 + np.sin(theta) ** 2 / (2.0 * n))
    cylinder = sphere * np.tan(theta) ** 2
    return sphere, cylinder, sphere + cylinder


def oblique_powers(f_v, f_1, t_c, n, tilt_deg, step=STEP):
    """Ray-traced sagittal and tangential powers (D) and their differences from Martin's formulas."""
    theta = math.radians(tilt_deg)
    chief = np.array([math.sin(theta), 0.0, math.cos(theta)])
    tangential = np.array([math.cos(theta), 0.0, -math.sin(theta)])
    sagittal = np.array([0.0, 1.0, 0.0])
    start = -0.02 * chief
    points = np.stack([start, start + step * tangential, start - step * tangential,
                       start + step * sagittal, start - step * sagittal])
    hits, rays = trace_lens(points, np.broadcast_to(chief, (5, 3)), f_v, f_1, t_c, n)
    exit_t = np.array([rays[0, 2], 0.0, -rays[0, 0]])
    exit_t /= np.linalg.norm(exit_t)
    f_t = -np.dot(rays[1] - rays[2], exit_t) / np.dot(hits[1] - hits[2], exit_t)
    f_s = -np.dot(rays[3] - rays[4], sagittal) / np.dot(hits[3] - hits[4], sagittal)
    sphere_m, cylinder_m, tangential_m = martin(f_v, n, tilt_deg)
    return {
        "Fs": f_s, "Ft": f_t, "C": f_t - f_s, "Cm": cylinder_m,
        "err_Ft": abs(f_t - tangential_m),
        "err_C": abs(f_t - f_s - cylinder_m),
        "err_SE": abs(0.5 * (f_t + f_s) - (sphere_m + 0.5 * cylinder_m)),
        "max_err": max(abs(f_s - sphere_m), abs(f_t - tangential_m)),
    }


def focus_compression():
    """RMS beam radius before the +5 D test lens divided by the RMS radius in its focal plane."""
    f_v, f_1, t_c, n = 5.0, 6.0, 0.003, 1.50
    line = np.linspace(-5e-5, 5e-5, 9)
    px, py = np.meshgrid(line, line)
    inside = px * px + py * py <= (5e-5) ** 2
    px, py = px[inside], py[inside]
    points = np.stack([px, py, np.full_like(px, -0.01)], axis=-1)
    hits, rays = trace_lens(points, np.broadcast_to([0.0, 0.0, 1.0], points.shape), f_v, f_1, t_c, n)
    focus = hits + ((t_c + 1.0 / f_v - hits[..., 2]) / rays[..., 2])[..., None] * rays
    return math.sqrt(np.mean(px**2 + py**2)) / math.sqrt(np.mean(focus[..., 0] ** 2 + focus[..., 1] ** 2))


def traced_prism(f_v, f_1, t_c):
    """Signed vertical prism (prism diopters) for a ray that meets the CR-39 lens below its center."""
    points = np.array([[0.0, -FROZEN["prentice_y_read_m"], -0.02]])
    _, rays = trace_lens(points, np.array([[0.0, 0.0, 1.0]]), f_v, f_1, t_c, N_CR39)
    return 100.0 * rays[0, 1] / rays[0, 2]


# Progressive surface and its curvature


def pal_surface(x, y):
    """Surface height (m) of a corridor whose curvatures agree along x = 0 in the small-slope limit."""
    length = FROZEN["pal_corridor_L_m"]
    k_base, k_add = FROZEN["pal_base_D"] / (N_CR39 - 1.0), FROZEN["pal_add_D"] / (N_CR39 - 1.0)

    def first(u):
        return 2.5 * u**4 - 3.0 * u**5 + u**6

    def second(u):
        return 0.5 * u**5 - 0.5 * u**6 + u**7 / 7.0

    u = y / length + 0.5
    profile = 0.5 * k_base * y**2 + k_add * length**2 * (second(u) - second(0.5) - first(0.5) * (u - 0.5))
    curvature = k_base + k_add * (10.0 * u**3 - 15.0 * u**4 + 6.0 * u**5)
    return profile + 0.5 * curvature * x**2


def solve_surface(spacing_mm):
    """Surface astigmatism (D) from second-order finite differences of the surface height."""
    d = spacing_mm * 1e-3
    nx, ny = round(0.008 / d), round(0.007 / d)
    xs, ys = np.arange(-nx - 2, nx + 3) * d, np.arange(-ny - 2, ny + 3) * d
    z = pal_surface(*np.meshgrid(xs, ys, indexing="ij"))
    zx = (z[2:, 1:-1] - z[:-2, 1:-1]) / (2.0 * d)
    zy = (z[1:-1, 2:] - z[1:-1, :-2]) / (2.0 * d)
    zxx = (z[2:, 1:-1] - 2.0 * z[1:-1, 1:-1] + z[:-2, 1:-1]) / d**2
    zyy = (z[1:-1, 2:] - 2.0 * z[1:-1, 1:-1] + z[1:-1, :-2]) / d**2
    zxy = (z[2:, 2:] - z[2:, :-2] - z[:-2, 2:] + z[:-2, :-2]) / (4.0 * d**2)
    e, f, g = 1.0 + zx**2, zx * zy, 1.0 + zy**2
    w = np.sqrt(1.0 + zx**2 + zy**2)
    l_, m_, n_ = zxx / w, zxy / w, zyy / w
    det = e * g - f**2
    mean = (e * n_ - 2.0 * f * m_ + g * l_) / (2.0 * det)
    gauss = (l_ * n_ - m_**2) / det
    astig = 2.0 * (N_CR39 - 1.0) * np.sqrt(np.maximum(mean**2 - gauss, 0.0))
    power = (N_CR39 - 1.0) * mean
    xs, ys = xs[1:-1], ys[1:-1]
    i0, j0 = int(np.argmin(np.abs(xs))), int(np.argmin(np.abs(ys)))
    lateral = (-3.0 * astig[i0, j0] + 4.0 * astig[i0 + 1, j0] - astig[i0 + 2, j0]) / (2.0 * d)
    along = (power[i0, j0 + 1] - power[i0, j0 - 1]) / (2.0 * d)
    i_max, _ = np.unravel_index(np.argmax(astig), astig.shape)
    return {
        "x_mm": 1e3 * xs, "y_mm": 1e3 * ys, "astig": astig, "midpoint": astig[:, j0],
        "gradient": lateral, "ratio": lateral / along, "max": float(np.max(astig)), "max_x_mm": abs(1e3 * xs[i_max]),
        "x4": astig[int(np.argmin(np.abs(xs - 0.004))), j0],
        "corridor_y4": astig[i0, int(np.argmin(np.abs(ys - 0.004)))],
    }


def grid_convergence(coarse, middle, fine):
    """Observed order, fine-grid index (%), asymptotic ratio, and extrapolate for a refinement ratio of 2."""
    e32, e21 = coarse - middle, middle - fine
    require(e32 * e21 > 0 and abs(e21) < abs(e32), "monotone three-level convergence")
    order = math.log2(abs(e32 / e21))
    factor = 2.0**order
    index_fine = 1.25 * abs(e21 / fine) / (factor - 1.0)
    index_middle = 1.25 * abs(e32 / middle) / (factor - 1.0)
    extrapolate = (factor * fine - middle) / (factor - 1.0)
    return order, 100.0 * index_fine, index_middle / (factor * index_fine), extrapolate


def run_study():
    """Repeat every numerical case of the released study."""
    wrap = LENSES["m8_8base"]
    tilt = math.radians(WRAP_DEG)
    compensation = (1.0 + math.sin(tilt) ** 2 / (2.0 * N_HIGH)) * (1.0 + math.tan(tilt) ** 2)
    f_comp = FROZEN["wrap_breakdown_S_D"] / compensation
    orthogonal = math.degrees(math.acos(math.cos(math.radians(20.0)) * math.cos(math.radians(10.0))))
    od, os_ = FROZEN["prentice_F_od_D"], FROZEN["prentice_F_os_D"]
    thin_s = FROZEN["martin_test_S_D"]
    return {
        "compression": focus_compression(),
        "bundle": [oblique_powers(*wrap, WRAP_DEG, step)["C"] for step in (2e-4, 1e-4, 5e-5)],
        "thin": oblique_powers(thin_s, 0.5 * thin_s, THIN, N_CR39, FROZEN["martin_test_tilt_deg"]),
        "sweep": {name: [oblique_powers(*lens, angle) for angle in ANGLES] for name, lens in LENSES.items()},
        "orthogonal_deg": orthogonal,
        "orthogonal": oblique_powers(*wrap, orthogonal),
        "f_comp": f_comp,
        "compensated": oblique_powers(f_comp, *wrap[1:], WRAP_DEG),
        "prism_thin": abs(traced_prism(od, 0.5 * od, THIN) - traced_prism(os_, 0.5 * os_, THIN)),
        "prism_thick": abs(traced_prism(od, 4.5, 2.0e-3) - traced_prism(os_, 3.0, 1.8e-3)),
        "surfaces": [solve_surface(spacing) for spacing in GRIDS_MM],
    }


def headline_texts(study):
    """Every numeric receipt, recomputed and formatted as the study driver formats it."""
    order_b, index_b, ratio_b, _ = grid_convergence(*study["bundle"])
    thin, orthogonal, compensated = study["thin"], study["orthogonal"], study["compensated"]
    flat = study["sweep"]["m8_1base"][ANGLES.index(20.0)]
    wrap = study["sweep"]["m8_8base"][-1]
    target = FROZEN["wrap_breakdown_S_D"]
    prism = abs(FROZEN["prentice_F_od_D"] - FROZEN["prentice_F_os_D"]) * 100.0 * FROZEN["prentice_y_read_m"]
    slope = 1.875 * FROZEN["pal_add_D"] / FROZEN["pal_corridor_L_m"]
    floor = 2.0 * FROZEN["pal_add_D"] / FROZEN["pal_corridor_L_m"]
    gradients = [surface["gradient"] for surface in study["surfaces"]]
    order_s, index_s, ratio_s, extrapolate = grid_convergence(*gradients)
    fine = study["surfaces"][-1]
    exact = FROZEN["minkwitz_exact_ratio"]
    tolerance = LIMITS["frozen_analytical_abs_err_max"]
    require(abs(prism - FROZEN["prentice_exact_imbalance_PD"]) <= tolerance, "stored Prentice prediction")
    require(abs(slope - FROZEN["pal_quintic_peak_grad_D_m"]) <= tolerance, "stored corridor slope prediction")
    at_15 = ANGLES.index(15.0)
    texts = {
        "snell_focus_comp": f"{study['compression']:.2e}",
        "bundle_p_obs": f"{order_b:.3f}",
        "bundle_gci_fine_pct": f"{index_b:.4f}",
        "bundle_asym_ratio": f"{ratio_b:.5f}",
        "martin_thin_Fs_D": f"{thin['Fs']:.3f}",
        "martin_thin_Ft_D": f"{thin['Ft']:.3f}",
        "martin_thin_Cs_D": f"{thin['C']:.5f}",
        "martin_thin_Cm_D": f"{thin['Cm']:.5f}",
        "martin_thin_errC_D": f"{thin['err_C']:.2e}",
        "martin_thin_max_err_D": f"{thin['max_err']:.4f}",
        "flat1_Fs_D": f"{flat['Fs']:.3f}",
        "flat1_Ft_D": f"{flat['Ft']:.3f}",
        "flat1_C_snell_D": f"{flat['C']:.3f}",
        "flat1_C_martin_D": f"{flat['Cm']:.3f}",
        "flat1_max_err_D": f"{flat['max_err']:.3f}",
        "flat1_uncomp_Ft_shift_D": f"{abs(flat['Ft'] - target):.3f}",
        "wrap8_ang_deg": f"{WRAP_DEG:.2f}",
        "wrap8_F2_D": f"{lens_radii(*LENSES['m8_8base'])[2]:.2f}",
        "wrap8_Fs_D": f"{wrap['Fs']:.3f}",
        "wrap8_Ft_D": f"{wrap['Ft']:.3f}",
        "wrap8_C_snell_D": f"{wrap['C']:.3f}",
        "wrap8_C_martin_D": f"{wrap['Cm']:.3f}",
        "wrap8_err_Ft_D": f"{wrap['err_Ft']:.3f}",
        "wrap8_err_C_D": f"{wrap['err_C']:.3f}",
        "wrap8_err_SE_D": f"{wrap['err_SE']:.3f}",
        "wrap8_uncomp_Ft_shift_D": f"{abs(wrap['Ft'] - target):.3f}",
        "wrap8_orth_ang_deg": f"{study['orthogonal_deg']:.2f}",
        "wrap8_orth_err_Ft_D": f"{orthogonal['err_Ft']:.3f}",
        "wrap8_comp_Fv_D": f"{study['f_comp']:.3f}",
        "wrap8_post_comp_Ft_D": f"{compensated['Ft']:.3f}",
        "wrap8_post_comp_res_D": f"{abs(compensated['Ft'] - target):.3f}",
        "m4_15_C_snell_D": f"{abs(study['sweep']['m4'][at_15]['C']):.3f}",
        "p4_15_C_snell_D": f"{abs(study['sweep']['p4'][at_15]['C']):.3f}",
        "p4_22_max_err_D": f"{study['sweep']['p4'][-1]['max_err']:.3f}",
        "prentice_exact_PD": f"{prism:.2f}",
        "prentice_thin_snell_PD": f"{study['prism_thin']:.4f}",
        "prentice_thin_err_PD": f"{abs(study['prism_thin'] - prism):.4f}",
        "prentice_thick_snell_PD": f"{study['prism_thick']:.3f}",
        "prentice_thick_delta_PD": f"{study['prism_thick'] - prism:.3f}",
        "pal_max_astig_D": f"{fine['max']:.2f}",
        "pal_mvt_floor_D_m": f"{floor:.2f}",
        "pal_mvt_floor_D_mm": f"{1e-3 * floor:.3f}",
        "pal_peak_grad_D_m": f"{slope:.2f}",
        "pal_mink_exact_D_m": f"{exact * slope:.2f}",
        "pal_gci_f3_D_m": f"{gradients[0]:.2f}",
        "pal_gci_f2_D_m": f"{gradients[1]:.2f}",
        "pal_gci_f1_D_m": f"{gradients[2]:.2f}",
        "pal_gci_fext_D_m": f"{extrapolate:.2f}",
        "pal_p_obs": f"{order_s:.3f}",
        "pal_gci_fine_pct": f"{index_s:.4f}",
        "pal_asym_ratio": f"{ratio_s:.5f}",
        "pal_mink_ratio_fine": f"{fine['ratio']:.5f}",
        "pal_mink_ratio_err_pct": f"{100.0 * abs(fine['ratio'] - exact) / exact:.4f}",
        "pal_astig_4mm_D": f"{fine['x4']:.3f}",
        "pal_corridor_y4mm_nonlin_D": f"{fine['corridor_y4']:.4f}",
    }
    for passed, name in (
        (study["compression"] >= LIMITS["snell_focus_compression_min"], "focusing"),
        (index_b <= 100.0 * LIMITS["snell_bundle_gci_fine_rel_max"], "ray-bundle convergence"),
        (thin["err_C"] <= LIMITS["martin_thin_limit_abs_err_D_max"], "thin-lens cylinder"),
        (wrap["max_err"] >= LIMITS["high_wrap_thick_breakdown_D_min"], "wrap disagreement"),
        (abs(study["prism_thin"] - prism) <= LIMITS["prentice_thin_limit_abs_err_PD_max"], "thin-lens prism"),
        (index_s <= 100.0 * LIMITS["weingarten_gci_fine_rel_max"], "surface convergence"),
        (abs(fine["ratio"] - exact) / exact <= LIMITS["minkwitz_apex_ratio_rel_err_max"], "Minkwitz ratio"),
    ):
        require(passed, f"{name} gate")
    return texts


def quoted_texts(study):
    """Values that the paper quotes but the receipts do not store."""
    sweep, surfaces = study["sweep"], study["surfaces"]
    return {
        "8-base meridional error at 20 deg": f"{sweep['m8_8base'][ANGLES.index(20.0)]['max_err']:.3f}",
        "1-base meridional error at 22.36 deg": f"{sweep['m8_1base'][-1]['max_err']:.3f}",
        "-4 D meridional error at 22.36 deg": f"{sweep['m4'][-1]['max_err']:.3f}",
        "-2 D meridional error at 22.36 deg": f"{sweep['m2'][-1]['max_err']:.3f}",
        "compensated lens F_s": f"{study['compensated']['Fs']:.3f}",
        "compensated lens cylinder": f"{study['compensated']['C']:.3f}",
        "map maximum on the 0.4 mm grid": f"{surfaces[0]['max']:.2f}",
        "lateral position of the map maximum (mm)": f"{surfaces[-1]['max_x_mm']:.1f}",
    }


def check_proof_record():
    """Check the theorem counts and the artifact digest against the released Lean sources."""
    def count(path, prefix):
        source = (ROOT / "lean" / path).read_text(encoding="utf-8")
        return str(len(re.findall(rf"(?m)^{prefix} ", source)))

    certificate = "FormalGenP05StaticCertificate.lean"
    digest = hashlib.sha256((ROOT / "lean" / certificate).read_bytes()).hexdigest()
    require(digest == audit["static_wrapper"]["certificate_sha256"], "digest of the FormalGen artifact")
    library = count("OptoFormalWave2/SpectacleOptics.lean", "theorem")
    bridges = count("Projects/P05.lean", "theorem")
    return {
        "project": "P05",
        "vendor_commit_short": receipt["vendor"]["vendor_commit"][:8],
        "fg_static_theorems": count(certificate, "theorem"),
        "fg_static_axioms_audited": count(certificate, "#print axioms"),
        "fg_static_sha_short": digest[:12],
        "wave2_spec_theorems": library,
        "bridge_p05_theorems": bridges,
        "total_custom_theorems": str(int(library) + int(bridges)),
    }


def check_receipts():
    """Stop unless the recomputed study and the Lean sources reproduce every stored headline value."""
    study = run_study()
    numeric, record = headline_texts(study), check_proof_record()
    texts = {**numeric, **record}
    require(set(texts) == set(results), f"same keys: {sorted(set(texts) ^ set(results))}")
    for key, text in texts.items():
        require(text == results[key], f"{key}: computed {text}, stored {results[key]}")
    require(receipt["metrics"] == results, "replay receipt and results file agree")
    require(receipt["all_passed"] and all(check["passed"] for check in receipt["checks"]), "all stored gates passed")
    for name, text in quoted_texts(study).items():
        require(text == QUOTED[name], f"{name}: computed {text}, quoted {QUOTED[name]}")
    print(f"Receipts agree: {len(numeric)} numeric values and {len(record)} proof-record values recomputed; "
          f"{len(QUOTED)} further quoted values checked")
    return study


# Figures


def add_axes_inches(fig, left, bottom, width, height):
    """Add axes at a position given in inches."""
    fig_w, fig_h = fig.get_size_inches()
    return fig.add_axes([left / fig_w, bottom / fig_h, width / fig_w, height / fig_h])


def add_grid(ax):
    ax.grid(linestyle="--", linewidth=0.5, color=GRID, alpha=0.3)


def save(fig, name, png):
    """Write the vector PDF embedded in the paper and, on request, a 300-DPI preview."""
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.pdf"
    fig.savefig(path, metadata={"CreationDate": None})
    if png:
        fig.savefig(path.with_suffix(".png"), dpi=300)
    plt.close(fig)
    print(f"Generated {path.relative_to(ROOT)}{' and its PNG preview' if png else ''}")


def tilt_axis(ax, y_alert):
    ax.axhline(ALERT_D, linestyle="--", linewidth=0.9, color=BLACK, zorder=2)
    ax.text(0.5, y_alert, f"{ALERT_D:.2f} D", ha="left", va="bottom", bbox=MASK, zorder=2.5)
    ax.set_xlim(0, 24)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xlabel("Tilt angle (degrees)")
    add_grid(ax)


def fig1_oblique_wrap(study, png):
    fig = plt.figure(figsize=(WIDTH, 3.00))
    sweep = study["sweep"]

    # (a) Induced cylinder. Both −8 D lenses share one thin-lens curve because Martin's formula ignores form.
    ax = add_axes_inches(fig, 0.52, 0.48, 2.70, 2.18)
    for name in ("m8_8base", "m8_1base", "m4"):
        ax.plot(ANGLES, [abs(row["C"]) for row in sweep[name]], zorder=4, **LENS_STYLE[name], **MARK)
    dense = np.linspace(0.0, WRAP_DEG, 200)
    ax.plot(dense, np.abs(martin(FROZEN["wrap_breakdown_S_D"], N_HIGH, dense)[1]), linestyle=":", linewidth=1.4,
            color=BLACK, zorder=5, label="−8 D, thin-lens")
    tilt_axis(ax, ALERT_D + 0.05)
    ax.set_ylim(0, 2.0)
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.set_ylabel("Induced cylinder, magnitude (D)")
    ax.set_title("(a) Cylinder induced by tilt")
    ax.legend(loc="upper left", **LEGEND)

    # (b) Largest difference from Martin's formulas over the two principal meridians
    ax = add_axes_inches(fig, 3.95, 0.48, 2.70, 2.18)
    for name in ("m8_8base", "m8_1base", "m4", "p4"):
        ax.plot(ANGLES, [row["max_err"] for row in sweep[name]], zorder=4, **LENS_STYLE[name], **MARK)
    tilt_axis(ax, ALERT_D + 0.009)
    ax.set_ylim(0, 0.45)
    ax.set_yticks([0, 0.1, 0.2, 0.3, 0.4])
    ax.set_ylabel("Largest meridional error (D)")
    ax.set_title("(b) Error of the thin-lens formula")
    ax.legend(loc="upper left", **LEGEND)
    save(fig, "fig1_oblique_wrap", png)


def fig2_minkwitz_map(study, png):
    fig = plt.figure(figsize=(WIDTH, 2.72))
    surfaces = study["surfaces"]
    fine = surfaces[-1]
    bottom, height = 0.48, 1.8375

    # (a) Astigmatism map at equal scale. White contour lines also cover the seams between filled bands.
    ax = add_axes_inches(fig, 0.46, bottom, 2.10, height)
    levels = np.arange(0.0, 4.51, 0.5)
    require(fine["max"] <= levels[-1], "color scale covers the map maximum")
    filled = ax.contourf(fine["x_mm"], fine["y_mm"], fine["astig"].T, levels=levels, cmap="viridis")
    ax.contour(fine["x_mm"], fine["y_mm"], fine["astig"].T, levels=levels[1:-1], colors="white", linewidths=0.5)
    ax.axvline(0.0, linestyle="--", linewidth=0.9, color="white")
    ax.text(0.35, -6.35, "Corridor", ha="left", va="center", color="white")
    ax.set_xlim(-8, 8)
    ax.set_xticks([-8, -4, 0, 4, 8])
    ax.set_ylim(-7, 7)
    ax.set_yticks([-6, -3, 0, 3, 6])
    ax.set_xlabel("Lateral position x (mm)")
    ax.set_ylabel("Corridor position y (mm)", labelpad=1)
    ax.set_title("(a) Surface astigmatism (D)")
    bar = fig.colorbar(filled, cax=add_axes_inches(fig, 2.64, bottom, 0.10, height), ticks=[0, 1, 2, 3, 4])
    bar.outline.set_linewidth(0.6)

    # (b) Midpoint section. The corridor slope peaks at the midpoint, so the tangent lies above the floor.
    ax = add_axes_inches(fig, 3.42, bottom, 1.50, height)
    right = fine["x_mm"] >= -1e-9
    reach = np.array([0.0, 6.0])
    ax.plot(fine["x_mm"][right], fine["midpoint"][right], color=BLUE, linewidth=2.4, label="Solver", zorder=3)
    slope = FROZEN["minkwitz_exact_ratio"] * FROZEN["pal_quintic_peak_grad_D_m"]
    ax.plot(reach, 1e-3 * slope * reach, color=VERMILLION, linestyle="--", linewidth=1.2, label="Minkwitz tangent",
            zorder=4)
    floor = 2.0 * FROZEN["pal_add_D"] / FROZEN["pal_corridor_L_m"]
    ax.plot(reach, 1e-3 * floor * reach, color=GREEN, linestyle=":", linewidth=1.6, label="Corridor floor", zorder=4)
    ax.set_xlim(0, 6)
    ax.set_xticks([0, 2, 4, 6])
    ax.set_ylim(0, 5)
    ax.set_yticks([0, 1, 2, 3, 4, 5])
    ax.set_xlabel("Lateral position x (mm)")
    ax.set_ylabel("Astigmatism (D)", labelpad=2)
    ax.set_title("(b) Section at y = 0")
    add_grid(ax)
    ax.legend(loc="upper left", **LEGEND)

    # (c) Lateral gradient at the corridor midpoint on three grids
    ax = add_axes_inches(fig, 5.60, bottom, 1.08, height)
    gradients = [surface["gradient"] for surface in surfaces]
    extrapolate = grid_convergence(*gradients)[3]
    ax.plot(range(3), gradients, color=BLUE, marker="o", markersize=4.2, zorder=4, **MARK)
    ax.axhline(extrapolate, linestyle="--", linewidth=0.9, color=BLACK, zorder=2)
    ax.text(-0.35, extrapolate + 0.05, f"{extrapolate:.2f}", ha="left", va="bottom", bbox=MASK, zorder=2.5)
    ax.set_xlim(-0.45, 2.45)
    ax.set_xticks(range(3), [f"{spacing:.1f}" for spacing in GRIDS_MM])
    ax.set_ylim(534.4, 536.1)
    ax.set_yticks([534.5, 535.0, 535.5, 536.0], ["534.5", "535.0", "535.5", "536.0"])
    ax.set_xlabel("Grid spacing (mm)")
    ax.set_ylabel("Gradient (D/m)", labelpad=2)
    ax.set_title("(c) Refinement")
    add_grid(ax)
    save(fig, "fig2_minkwitz_map", png)


def check_harris_audit():
    """Verify evidence/harris_thick_audit.json matches a fresh run of sim/p05_harris_thick_audit.py."""
    stored = load("harris_thick_audit.json")
    fresh = harris_audit.run_full_audit()
    require(stored["summary"] == fresh["summary"], "stored and recomputed Harris thick-toric summaries agree")
    a4 = fresh["A4_toric_arms_and_gates"]
    require(a4["max_coddington_diff_D"] < 1e-9, "Coddington verification gate (< 1e-9 D)")
    require(a4["rotational_covariance_37deg_err_D"] < 1e-7, "rotational covariance gate")
    require(a4["untilted_recovery_err_D"] < 1e-9, "untilted recovery gate")
    print(
        f"Harris thick-toric receipts agree: {len(stored['summary'])} summary values verified "
        f"(max Coddington diff {a4['max_coddington_diff_D']:.2e} D)"
    )
    return fresh


def fig3_harris_chief_ray(harris_data, png):
    """Two-panel vector figure: (a) chief-ray aim vs reference surface; (b) base-curve x thickness factorial."""
    fig = plt.figure(figsize=(WIDTH, 3.05))
    arms = harris_data["A4_toric_arms_and_gates"]["arms"]
    fact = harris_data["A2_zero_thickness_and_factorial"]["factorial_harris_comp"]
    ref = harris_data["A3_reference_surfaces"]["harris_comp_front_vertex_aim"]

    # (a) Residual tangential power and cylinder magnitudes across compensation & chief-ray conventions
    ax = add_axes_inches(fig, 0.56, 0.62, 2.74, 2.08)
    labels = ["Sphere\n(front)", "Harris\n(front)", "Harris\n(rear)", "Harris\n(gaze)", "Exact A\n(gaze)"]
    cases = [
        arms["p05_spherical_tan_comp"]["front_vertex"]["torus_u"],
        arms["harris_approx_toric_comp"]["front_vertex"]["torus_u"],
        arms["harris_approx_toric_comp"]["rear_vertex"]["torus_u"],
        arms["harris_approx_toric_comp"]["fixed_exit_rear_vertex"]["torus_u"],
        arms["harris_exact_ang_toric_comp"]["fixed_exit_rear_vertex"]["torus_u"],
    ]
    x = np.arange(len(labels))
    w = 0.36
    res_ft = [abs(c["res_Ft_D"]) for c in cases]
    res_c = [abs(c["C_D"]) for c in cases]
    b1 = ax.bar(x - w / 2, res_ft, width=w, color=VERMILLION, edgecolor=BLACK, linewidth=0.5, label="|Tangential residual|", zorder=3)
    b2 = ax.bar(x + w / 2, res_c, width=w, color=BLUE, edgecolor=BLACK, linewidth=0.5, label="|Residual cylinder|", zorder=3)
    ax.axhline(ALERT_D, linestyle="--", linewidth=0.9, color=BLACK, zorder=4)
    ax.text(4.42, ALERT_D + 0.03, "0.25 D", ha="right", va="bottom", bbox=MASK, zorder=5)
    # Annotate key residual magnitudes cleanly without clipping the 0.25 D reference line
    for idx, rect in enumerate(b1):
        h = rect.get_height()
        dx = -0.04 if idx == 3 else 0.0
        ax.text(rect.get_x() + rect.get_width() / 2 + dx, h + 0.035, f"{h:.3f}", ha="center", va="bottom",
                fontsize=6.9, bbox=dict(facecolor="white", edgecolor="none", pad=0.4), zorder=6)
    for idx, rect in enumerate(b2):
        h = rect.get_height()
        if idx == 0:
            ax.text(rect.get_x() + rect.get_width() / 2, h + 0.03, f"{h:.3f}", ha="center", va="bottom",
                    fontsize=6.9, zorder=6)
        elif idx == 1:
            ax.text(rect.get_x() + rect.get_width() / 2 + 0.03, h + 0.012, f"{h:.3f}", ha="center", va="bottom",
                    fontsize=6.4, color=BLACK, bbox=dict(facecolor="white", edgecolor="none", pad=0.25), zorder=6)
        elif idx == 3:
            ax.text(rect.get_x() + rect.get_width() / 2 + 0.05, h + 0.03, f"{h:.3f}", ha="center", va="bottom",
                    fontsize=6.9, bbox=dict(facecolor="white", edgecolor="none", pad=0.4), zorder=6)
    vs_delta = abs(ref["delta_vs_minus_back_plane_Ft_D"])
    ax.text(
        2.6, 0.72,
        f"27 mm vertex sphere vs.\nback vertex plane: {vs_delta:.3f} D",
        ha="center", va="center", fontsize=7.5,
        bbox=dict(facecolor="white", edgecolor=GRID, linewidth=0.5, pad=2.5),
        zorder=5,
    )
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 1.55)
    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00, 1.25, 1.50])
    ax.set_ylabel("Residual magnitude (D)")
    ax.set_title("(a) Compensation and chief-ray aim (−8 D, 8-base)")
    add_grid(ax)
    ax.legend(loc="upper right", **LEGEND)

    # (b) Matched base curve x thickness factorial under Harris compensation (front-vertex vs fixed exiting gaze)
    ax = add_axes_inches(fig, 4.02, 0.62, 2.66, 2.08)
    tcs = [0.01, 1.5, 2.0]
    series = [
        ("front_vertex", 8, VERMILLION, "o", "-", "8-base, front vertex"),
        ("front_vertex", 1, BLUE, "s", "-", "1-base, front vertex"),
        ("fixed_exit_rear_vertex", 8, VERMILLION, "o", "--", "8-base, fixed gaze"),
        ("fixed_exit_rear_vertex", 1, BLUE, "s", "--", "1-base, fixed gaze"),
    ]
    for aim, base, color, marker, ls, label in series:
        ys = [abs(fact[aim][f"F1_{base}D_tc_{tc:.2f}mm"]["res_Ft_D"]) for tc in tcs]
        ax.plot(tcs, ys, color=color, marker=marker, linestyle=ls, markersize=4.3, label=label, zorder=4, **MARK)
    ax.axhline(ALERT_D, linestyle="--", linewidth=0.9, color=BLACK, zorder=2)
    ax.text(0.05, ALERT_D + 0.008, "0.25 D", ha="left", va="bottom", bbox=MASK, zorder=5)
    ax.set_xlim(-0.08, 2.15)
    ax.set_xticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax.set_ylim(0, 0.30)
    ax.set_yticks([0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30])
    ax.set_xlabel("Center thickness (mm)")
    ax.set_ylabel("|Tangential residual| (D)")
    ax.set_title("(b) Lens form and thickness (Harris comp., 22.36°)")
    add_grid(ax)
    ax.legend(loc="upper left", fontsize=7.6, **{k: v for k, v in LEGEND.items() if k != "fontsize"})
    save(fig, "fig3_harris_chief_ray", png)


def main():
    parser = argparse.ArgumentParser(description="Check the P05 receipts and draw the paper figures.")
    parser.add_argument("--png", action="store_true", help="also write 300-DPI PNG previews")
    png = parser.parse_args().png
    study = check_receipts()
    harris_data = check_harris_audit()
    fig1_oblique_wrap(study, png)
    fig2_minkwitz_map(study, png)
    fig3_harris_chief_ray(harris_data, png)


if __name__ == "__main__":
    main()
