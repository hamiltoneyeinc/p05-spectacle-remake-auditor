"""Project P05 — Sandboxed Multi-Physics Verification Worker (runs inside bwrap --unshare-net).

Independent non-circular falsifiers for Spectacle & PAL Remake Auditor:
1. Frozen analytical predictions check (Keating invariants, Prentice 3.00 PD, quintic PAL peak gradient).
2. Independent 3D float64 JAX non-paraxial vector-Snell thick-lens oblique ray tracer:
   - Active Snell focusing compression check (> 1000x vs unrefracted baseline; fails if Snell disabled).
   - 3-level differential ray-bundle convergence (h = 0.20, 0.10, 0.05 mm, r = 2.0, Celik GCI <= 0.5%).
   - Thin-lens small-tilt convergence to the tilted thin-lens equations (-4.00 D, n = 1.50, 10 deg, err <= 0.02 D).
   - High-power wrapped thick-meniscus breakdown (-8.00 D, n = 1.67, B = +8.00 D, tc = 2.0 mm, 22.36 deg RSS wrap)
     exposing >= 0.25 D divergence from the thin-lens tilt formula, alongside a flat 1-base comparator (20 deg).
   - Full tilt/wrap sweep (0..22.36 deg) across CR-39 (-2, -4, +4 D) and high-index 1.67 (-8 D, 1-base and 8-base).
   - 3D vector-Snell vertical prism verification at y_read = 10 mm for OD -1.00 D / OS -4.00 D (thin-limit
     <= 0.05 PD vs Prentice 3.00 PD + thick meniscus deviation).
3. Independent 2D nonlinear Weingarten differential-geometry surface curvature solver on a smooth quintic
   S-curve umbilical PAL surface (Add = +2.00 D, L = 14 mm, B = 4.00 D, n = 1.50) across 3 uniform r = 2.0
   grids (dh = 0.4, 0.2, 0.1 mm):
   - Pure 2nd-order finite-difference first & second fundamental forms (E, F, G; L, M, N) -> exact
     principal curvatures kappa_1, kappa_2 -> surface astigmatism A(x, y) = (n - 1) |kappa_1 - kappa_2|.
   - Verifies monotone convergence (GCI <= 0.5%) to Minkwitz's exact 2.000 gradient ratio at the apex
     and quantifies finite-slope nonlinear departures along the corridor.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import jax
import jax.numpy as jnp
import numpy as np

jax.config.update("jax_enable_x64", True)

_HERE = Path(__file__).resolve().parent
EXPECTED_PATH = _HERE / "expected.json" if (_HERE / "expected.json").exists() else _HERE.parent / "evidence/expected.json"


def celik_gci(f3: float, f2: float, f1: float, r: float = 2.0) -> dict:
    e32 = f3 - f2
    e21 = f2 - f1
    monotone = (e32 * e21 > 0.0) and (abs(e21) < abs(e32))
    p_obs = math.log(abs(e32 / e21)) / math.log(r) if (abs(e21) > 1e-15 and abs(e32) > 1e-15) else 2.0
    p_eff = max(0.5, min(p_obs, 4.0))
    ea21 = abs(e21 / f1) if abs(f1) > 1e-15 else abs(e21)
    ea32 = abs(e32 / f2) if abs(f2) > 1e-15 else abs(e32)
    gci_fine = 1.25 * ea21 / (r ** p_eff - 1.0)
    gci_mid = 1.25 * ea32 / (r ** p_eff - 1.0)
    ar = gci_mid / ((r ** p_eff) * gci_fine) if gci_fine > 1e-15 else 1.0
    f_ext = (r ** p_eff * f1 - f2) / (r ** p_eff - 1.0)
    return {
        "f3_coarse": float(f3),
        "f2_mid": float(f2),
        "f1_fine": float(f1),
        "r21": r,
        "r32": r,
        "monotone": bool(monotone),
        "p_observed": float(p_obs),
        "ea21_rel": float(ea21),
        "gci_fine_rel": float(gci_fine),
        "gci_mid_rel": float(gci_mid),
        "asymptotic_ratio": float(ar),
        "f_extrapolated": float(f_ext),
    }


def make_lens_radii(F_v: float, F_1: float, t_c: float, n: float) -> tuple[float, float, float]:
    """Compute exact spherical radii (R1, R2) giving exact un-tilted back-vertex power F_v."""
    F_2 = F_v - F_1 / (1.0 - (t_c / n) * F_1)
    R_1 = (n - 1.0) / F_1 if abs(F_1) > 1e-12 else 1e9
    R_2 = (1.0 - n) / F_2 if abs(F_2) > 1e-12 else 1e9
    return R_1, R_2, F_2


def intersect_sphere_near_vertex(p0: jnp.ndarray, d: jnp.ndarray, z_v: float, R: float) -> jnp.ndarray:
    """Intersect ray p0 + t*d with spherical surface of radius R and vertex (0, 0, z_v) (center at z_v + R)."""
    # Exact quadratic avoiding catastrophic cancellation for large |R|:
    # (p0_x + t dx)^2 + (p0_y + t dy)^2 + (p0_z - z_v + t dz)^2 - 2 R (p0_z - z_v + t dz) = 0
    # Divide by R -> k*(|p_rel|^2 + 2 t (p_rel.d) + t^2) - 2 (p_rel_z + t dz) = 0, where k = 1 / R
    k = 1.0 / R
    p_rel = p0 - jnp.array([0.0, 0.0, z_v])
    a = k * jnp.sum(d * d, axis=-1)  # = k since |d|=1
    b_half = k * jnp.sum(p_rel * d, axis=-1) - d[..., 2]
    c = k * jnp.sum(p_rel * p_rel, axis=-1) - 2.0 * p_rel[..., 2]
    # Pick root continuously connected to plane limit k -> 0: t = -c / (b_half - sqrt(b_half^2 - a*c))
    # Since dz > 0, b_half ~ -dz < 0, so b_half - sqrt(...) ~ -2 dz != 0!
    disc = jnp.maximum(b_half * b_half - a * c, 1e-18)
    t = c / (-b_half + jnp.sqrt(disc))
    return p0 + t[..., None] * d


def refract_sphere(p_hit: jnp.ndarray, d_in: jnp.ndarray, z_v: float, R: float, n1: float, n2: float) -> jnp.ndarray:
    """Exact 3D vector Snell refraction at spherical surface with vertex z_v and signed radius R."""
    k = 1.0 / R
    # Outward unit normal pointing toward -z at vertex (0, 0, z_v):
    # Surface F(x,y,z) = k*(x^2 + y^2 + (z - z_v)^2) - 2*(z - z_v) = 0
    # grad F / 2 = (k*x, k*y, k*(z - z_v) - 1) -> at vertex (0, 0, -1), opposing +z ray!
    nx = k * p_hit[..., 0]
    ny = k * p_hit[..., 1]
    nz = k * (p_hit[..., 2] - z_v) - 1.0
    n_vec = jnp.stack([nx, ny, nz], axis=-1)
    n_hat = n_vec / jnp.linalg.norm(n_vec, axis=-1, keepdims=True)
    # cos_i = -n_hat . d_in > 0 for forward ray
    cos_i = -jnp.sum(n_hat * d_in, axis=-1)
    eta = n1 / n2
    sin2_t = eta * eta * jnp.maximum(1.0 - cos_i * cos_i, 0.0)
    cos_t = jnp.sqrt(jnp.maximum(1.0 - sin2_t, 1e-18))
    d_out = eta * d_in + (eta * cos_i - cos_t)[..., None] * n_hat
    return d_out / jnp.linalg.norm(d_out, axis=-1, keepdims=True)


def trace_through_lens(p0: jnp.ndarray, d_in: jnp.ndarray, R1: float, R2: float, t_c: float, n: float) -> tuple[jnp.ndarray, jnp.ndarray]:
    """Trace 3D ray batch (p0, d_in) through front (z=0, R1) and back (z=t_c, R2) spherical surfaces."""
    p1 = intersect_sphere_near_vertex(p0, d_in, 0.0, R1)
    d1 = refract_sphere(p1, d_in, 0.0, R1, 1.0, n)
    p2 = intersect_sphere_near_vertex(p1, d1, t_c, R2)
    d2 = refract_sphere(p2, d1, t_c, R2, n, 1.0)
    return p2, d2


def oblique_back_vertex_powers(F_v: float, F_1: float, t_c: float, n: float, tilt_deg: float, h_bundle: float = 1e-5) -> dict:
    """Compute exact 3D vector-Snell tangential (F_t) and sagittal (F_s) oblique back-vertex powers."""
    R1, R2, F2 = make_lens_radii(F_v, F_1, t_c, n)
    th = math.radians(tilt_deg)
    d_chief = jnp.array([math.sin(th), 0.0, math.cos(th)], dtype=jnp.float64)
    e_t = jnp.array([math.cos(th), 0.0, -math.sin(th)], dtype=jnp.float64)
    e_s = jnp.array([0.0, 1.0, 0.0], dtype=jnp.float64)

    # Aim chief ray through front vertex (0, 0, 0) starting at z_start = -0.02 m along -d_chief
    origin_chief = -0.02 * d_chief
    p0_batch = jnp.stack([
        origin_chief,
        origin_chief + h_bundle * e_t,
        origin_chief - h_bundle * e_t,
        origin_chief + h_bundle * e_s,
        origin_chief - h_bundle * e_s,
    ], axis=0)
    d_batch = jnp.broadcast_to(d_chief[None, :], (5, 3))
    p2, u2 = trace_through_lens(p0_batch, d_batch, R1, R2, t_c, n)

    u0 = u2[0]
    # Exiting tangential unit vector in x-z plane orthogonal to u0
    et_out = jnp.array([u0[2], 0.0, -u0[0]], dtype=jnp.float64)
    et_out = et_out / jnp.linalg.norm(et_out)
    es_out = jnp.array([0.0, 1.0, 0.0], dtype=jnp.float64)

    # Exact back-vertex oblique focal powers measured from exit chief point p2[0] along u0:
    # Ray p(s) = p2 + s * u2 hits chief ray when (p2_plus - p2_minus).e + s * (u2_plus - u2_minus).e = 0
    dp_t = float(jnp.dot(p2[1] - p2[2], et_out))
    du_t = float(jnp.dot(u2[1] - u2[2], et_out))
    dp_s = float(jnp.dot(p2[3] - p2[4], es_out))
    du_s = float(jnp.dot(u2[3] - u2[4], es_out))

    # Note: converging lens has du < 0 for dp > 0 -> s = -dp / du > 0 -> F = 1 / s = -du / dp > 0
    F_t = -du_t / dp_t
    F_s = -du_s / dp_s
    # Martin's formulas for comparison
    s2 = math.sin(th) ** 2
    t2 = math.tan(th) ** 2
    S_martin = F_v * (1.0 + s2 / (2.0 * n))
    C_martin = S_martin * t2
    Ft_martin = S_martin + C_martin
    return {
        "F_v_D": F_v,
        "F_1_D": F_1,
        "F_2_D": F2,
        "t_c_mm": t_c * 1e3,
        "n": n,
        "tilt_deg": tilt_deg,
        "h_bundle_mm": h_bundle * 1e3,
        "F_s_snell_D": F_s,
        "F_t_snell_D": F_t,
        "C_snell_D": F_t - F_s,
        "SE_snell_D": 0.5 * (F_t + F_s),
        "S_martin_D": S_martin,
        "C_martin_D": C_martin,
        "Ft_martin_D": Ft_martin,
        "SE_martin_D": S_martin + 0.5 * C_martin,
        "err_Fs_D": F_s - S_martin,
        "err_Ft_D": F_t - Ft_martin,
        "err_C_D": (F_t - F_s) - C_martin,
        "err_SE_D": 0.5 * (F_t + F_s) - (S_martin + 0.5 * C_martin),
        "max_meridional_err_D": max(abs(F_s - S_martin), abs(F_t - Ft_martin)),
    }


def check_active_snell_refraction() -> dict:
    """Direct active Snell-refraction gate on a +5.00 D CR-39 lens focusing a 0.1 mm collimated beam at z = t_c + 0.20 m."""
    F_v, F_1, t_c, n = 5.0, 6.0, 0.003, 1.50
    R1, R2, _ = make_lens_radii(F_v, F_1, t_c, n)
    z_focus = t_c + 1.0 / F_v
    lin = jnp.linspace(-5e-5, 5e-5, 9)
    px, py = jnp.meshgrid(lin, lin)
    mask = (px * px + py * py) <= (5e-5) ** 2
    px_f, py_f = px[mask], py[mask]
    p0 = jnp.stack([px_f, py_f, jnp.full_like(px_f, -0.01)], axis=-1)
    d_in = jnp.broadcast_to(jnp.array([[0.0, 0.0, 1.0]]), p0.shape)
    p2, u2 = trace_through_lens(p0, d_in, R1, R2, t_c, n)
    t_hit = (z_focus - p2[..., 2]) / u2[..., 2]
    p_foc = p2 + t_hit[..., None] * u2
    r_foc_rms = float(jnp.sqrt(jnp.mean(p_foc[..., 0] ** 2 + p_foc[..., 1] ** 2)))
    r_unrefr_rms = float(jnp.sqrt(jnp.mean(px_f ** 2 + py_f ** 2)))
    return {
        "r_focus_rms_m": r_foc_rms,
        "r_unrefr_rms_m": r_unrefr_rms,
        "focus_compression_ratio": r_unrefr_rms / max(r_foc_rms, 1e-18),
    }


def trace_vertical_prism(F_v: float, F_1: float, t_c: float, n: float, y_read_m: float) -> float:
    """Exact 3D Snell vertical prism (prism diopters, signed) for ray decentered at y = -y_read_m."""
    R1, R2, _ = make_lens_radii(F_v, F_1, t_c, n)
    p0 = jnp.array([[0.0, -y_read_m, -0.02]], dtype=jnp.float64)
    d_in = jnp.array([[0.0, 0.0, 1.0]], dtype=jnp.float64)
    _, u2 = trace_through_lens(p0, d_in, R1, R2, t_c, n)
    slope_y = float(u2[0, 1] / u2[0, 2])
    return 100.0 * slope_y  # prism diopters (cm per m = 100 * tan(delta))


def pal_quintic_surface(x: np.ndarray, y: np.ndarray, add_D: float, L_m: float, base_D: float, n: float) -> np.ndarray:
    """Smooth C^2 quintic umbilical PAL surface z(x, y) = f(y) + 0.5 * kappa(y) * x^2.

    Corridor spans y in [-L/2, +L/2], normalized u = y/L + 1/2 in [0, 1].
    Curvature kappa(y) = k0 + dk * (10 u^3 - 15 u^4 + 6 u^5).
    f''(y) = kappa(y) integrated twice analytically with f(0) = 0, f'(0) = 0 (flat apex at corridor midpoint y = 0).
    """
    k0 = base_D / (n - 1.0)
    dk = add_D / (n - 1.0)
    u = y / L_m + 0.5
    # Antiderivatives of s(u) = 10 u^3 - 15 u^4 + 6 u^5 wrt u:
    # S1(u) = 2.5 u^4 - 3 u^5 + u^6
    # S2(u) = 0.5 u^5 - 0.5 u^6 + (1/7) u^7
    def S1(val):
        return 2.5 * val**4 - 3.0 * val**5 + val**6

    def S2(val):
        return 0.5 * val**5 - 0.5 * val**6 + (1.0 / 7.0) * val**7

    u0 = 0.5
    # f'(y) = k0 * y + dk * L * (S1(u) - S1(0.5))
    # f(y)  = 0.5 * k0 * y^2 + dk * L^2 * (S2(u) - S2(0.5) - S1(0.5) * (u - 0.5))
    f_y = 0.5 * k0 * (y ** 2) + dk * (L_m ** 2) * (S2(u) - S2(u0) - S1(u0) * (u - u0))
    kappa_y = k0 + dk * (10.0 * u**3 - 15.0 * u**4 + 6.0 * u**5)
    return f_y + 0.5 * kappa_y * (x ** 2)


def solve_nonlinear_weingarten_pal(dh_m: float, add_D: float = 2.0, L_m: float = 0.014, base_D: float = 4.0, n: float = 1.50) -> dict:
    """Pure 2nd-order central-FD nonlinear Weingarten differential-geometry curvature solver on 2D PAL grid."""
    # Grid spanning x in [-8 mm, +8 mm], y in [-7 mm, +7 mm] with exact origin (0, 0) on grid
    nx_half = int(round(0.008 / dh_m))
    ny_half = int(round(0.007 / dh_m))
    xs = np.arange(-nx_half - 2, nx_half + 3, dtype=np.float64) * dh_m
    ys = np.arange(-ny_half - 2, ny_half + 3, dtype=np.float64) * dh_m
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    Z = pal_quintic_surface(X, Y, add_D, L_m, base_D, n)

    # Pure 2nd-order central finite differences on interior slice [1:-1, 1:-1]
    zx = (Z[2:, 1:-1] - Z[:-2, 1:-1]) / (2.0 * dh_m)
    zy = (Z[1:-1, 2:] - Z[1:-1, :-2]) / (2.0 * dh_m)
    zxx = (Z[2:, 1:-1] - 2.0 * Z[1:-1, 1:-1] + Z[:-2, 1:-1]) / (dh_m ** 2)
    zyy = (Z[1:-1, 2:] - 2.0 * Z[1:-1, 1:-1] + Z[1:-1, :-2]) / (dh_m ** 2)
    zxy = (Z[2:, 2:] - Z[2:, :-2] - Z[:-2, 2:] + Z[:-2, :-2]) / (4.0 * dh_m ** 2)

    # Exact nonlinear 1st & 2nd fundamental forms
    E = 1.0 + zx * zx
    F = zx * zy
    G = 1.0 + zy * zy
    W = np.sqrt(1.0 + zx * zx + zy * zy)
    L_ff = zxx / W
    M_ff = zxy / W
    N_ff = zyy / W
    denom = E * G - F * F
    H = (E * N_ff - 2.0 * F * M_ff + G * L_ff) / (2.0 * denom)
    K = (L_ff * N_ff - M_ff * M_ff) / denom
    # Exact principal curvature difference |kappa_1 - kappa_2| = 2 * sqrt(max(H^2 - K, 0))
    A_surf_D = 2.0 * (n - 1.0) * np.sqrt(np.maximum(H * H - K, 0.0))
    P_mean_D = (n - 1.0) * H

    # Interior coordinate arrays
    xi = xs[1:-1]
    yi = ys[1:-1]
    ix0 = int(np.argmin(np.abs(xi)))
    iy0 = int(np.argmin(np.abs(yi)))

    # At apex (x=0, y=0): A(0, 0) = 0; lateral gradient dA/dx via 2nd-order one-sided FD (-3 A0 + 4 A1 - A2)/(2 dh)
    # Wait: for A(x) = g * |x| + c3 * |x|^3, for x >= 0 it's smooth C^infty!
    # So 2nd-order forward FD at x=0: (-3*A(0) + 4*A(dh) - A(2*dh)) / (2*dh) has O(dh^2) truncation error!
    dA_dx_apex = (-3.0 * A_surf_D[ix0, iy0] + 4.0 * A_surf_D[ix0 + 1, iy0] - A_surf_D[ix0 + 2, iy0]) / (2.0 * dh_m)
    dP_dy_apex = (P_mean_D[ix0, iy0 + 1] - P_mean_D[ix0, iy0 - 1]) / (2.0 * dh_m)
    ratio_apex = dA_dx_apex / dP_dy_apex

    # Also measure exact nonlinear surface astigmatism at x = 4.0 mm, y = 0.0 mm (fixed physical location across all 3 grids!)
    ix_4mm = int(np.argmin(np.abs(xi - 0.004)))
    A_at_4mm_apex = float(A_surf_D[ix_4mm, iy0])
    # And off-apex at y = +4.0 mm (where surface slope zy != 0 -> nonlinear Weingarten metric departure A(0, 4mm) > 0!)
    iy_4mm = int(np.argmin(np.abs(yi - 0.004)))
    A_on_corridor_y4mm = float(A_surf_D[ix0, iy_4mm])
    A_at_x4mm_y4mm = float(A_surf_D[ix_4mm, iy_4mm])

    return {
        "dh_mm": dh_m * 1e3,
        "nx": len(xi),
        "ny": len(yi),
        "dA_dx_apex_D_m": float(dA_dx_apex),
        "dP_dy_apex_D_m": float(dP_dy_apex),
        "minkwitz_ratio_apex": float(ratio_apex),
        "A_at_x4mm_y0_D": A_at_4mm_apex,
        "A_on_corridor_y4mm_nonlinear_D": A_on_corridor_y4mm,
        "A_at_x4mm_y4mm_D": A_at_x4mm_y4mm,
        "max_astig_map_D": float(np.max(A_surf_D)),
        # Store fine-grid 2D astigmatism contour slice only for dh = 0.1 mm
        "x_mm_grid": (xi * 1e3).tolist() if abs(dh_m - 0.0001) < 1e-9 else None,
        "y_mm_grid": (yi * 1e3).tolist() if abs(dh_m - 0.0001) < 1e-9 else None,
        "A_map_D": A_surf_D.tolist() if abs(dh_m - 0.0001) < 1e-9 else None,
    }


def main() -> None:
    expected = json.loads(EXPECTED_PATH.read_text(encoding="utf-8"))
    fp = expected["frozen_parameters"]
    tol = expected["tolerances"]

    # 1. Frozen analytical predictions check
    prentice_exact = abs(fp["prentice_F_od_D"] - fp["prentice_F_os_D"]) * (fp["prentice_y_read_m"] * 100.0)
    pal_peak_grad_exact = 1.875 * fp["pal_add_D"] / fp["pal_corridor_L_m"]
    anal_err = max(
        abs(prentice_exact - fp["prentice_exact_imbalance_PD"]),
        abs(pal_peak_grad_exact - fp["pal_quintic_peak_grad_D_m"]),
    )

    # 2. Active Snell refraction gate
    refract_check = check_active_snell_refraction()

    # 3. 3-level ray-bundle differential convergence (h = 0.4, 0.2, 0.1 mm? Use h = 0.20, 0.10, 0.05 mm on -8 D, 20 deg wrap!)
    b_c = oblique_back_vertex_powers(fp["wrap_breakdown_S_D"], fp["wrap_breakdown_base_D"], fp["wrap_breakdown_tc_mm"] * 1e-3, fp["n_high_index"], fp["wrap_breakdown_angle_deg"], h_bundle=0.00020)
    b_m = oblique_back_vertex_powers(fp["wrap_breakdown_S_D"], fp["wrap_breakdown_base_D"], fp["wrap_breakdown_tc_mm"] * 1e-3, fp["n_high_index"], fp["wrap_breakdown_angle_deg"], h_bundle=0.00010)
    b_f = oblique_back_vertex_powers(fp["wrap_breakdown_S_D"], fp["wrap_breakdown_base_D"], fp["wrap_breakdown_tc_mm"] * 1e-3, fp["n_high_index"], fp["wrap_breakdown_angle_deg"], h_bundle=0.00005)
    gci_bundle = celik_gci(b_c["C_snell_D"], b_m["C_snell_D"], b_f["C_snell_D"], r=2.0)

    # 4. Thin-lens Martin's convergence (-4.00 D, n = 1.50, 10 deg, thin limit tc = 0.01 mm, symmetric equiconcave F1 = -2 D)
    martin_thin = oblique_back_vertex_powers(fp["martin_test_S_D"], 0.5 * fp["martin_test_S_D"], 1e-5, fp["n_cr39"], fp["martin_test_tilt_deg"], h_bundle=1e-5)

    # 5. High-power wrapped thick-meniscus breakdown:
    #    8-base sports wrap (-8.00 D, n = 1.67, B = +8.00 D, tc = 2.0 mm, single-angle RSS approx 22.36 deg
    #    plus exact orthogonal 3D rotation arccos(cos 20 * cos 10) = 22.27 deg, plus post-Martin-compensated trace!)
    wrap_thick = oblique_back_vertex_powers(fp["wrap_breakdown_S_D"], fp["wrap_breakdown_base_D"], fp["wrap_breakdown_tc_mm"] * 1e-3, fp["n_high_index"], fp["wrap_breakdown_angle_deg"], h_bundle=1e-5)
    orth_ang_deg = math.degrees(math.acos(math.cos(math.radians(20.0)) * math.cos(math.radians(10.0))))
    wrap_thick_orth = oblique_back_vertex_powers(fp["wrap_breakdown_S_D"], fp["wrap_breakdown_base_D"], fp["wrap_breakdown_tc_mm"] * 1e-3, fp["n_high_index"], orth_ang_deg, h_bundle=1e-5)
    # Post-compensation trace: invert Martin's tangential formula to target F_t = -8.00 D -> F_v_comp = -8.00 / ((1 + s2/(2n))*(1 + t2))
    th_w = math.radians(fp["wrap_breakdown_angle_deg"])
    martin_tan_fac = (1.0 + (math.sin(th_w) ** 2) / (2.0 * fp["n_high_index"])) * (1.0 + math.tan(th_w) ** 2)
    Fv_martin_comp = fp["wrap_breakdown_S_D"] / martin_tan_fac
    wrap_thick_post_comp = oblique_back_vertex_powers(Fv_martin_comp, fp["wrap_breakdown_base_D"], fp["wrap_breakdown_tc_mm"] * 1e-3, fp["n_high_index"], fp["wrap_breakdown_angle_deg"], h_bundle=1e-5)
    wrap_thick_post_comp["target_Ft_D"] = fp["wrap_breakdown_S_D"]
    wrap_thick_post_comp["post_comp_Ft_residual_D"] = abs(wrap_thick_post_comp["F_t_snell_D"] - fp["wrap_breakdown_S_D"])
    flat_1base = oblique_back_vertex_powers(fp["wrap_breakdown_S_D"], fp["flat_1base_comparator_base_D"], fp["flat_1base_comparator_tc_mm"] * 1e-3, fp["n_high_index"], fp["flat_1base_comparator_angle_deg"], h_bundle=1e-5)

    # 6. Full tilt/wrap sweep (0..22.36 deg) comparing thin-lens Martin vs exact 3D Snell thick meniscus
    tilt_angles = [0.0, 4.0, 8.0, 10.0, 12.0, 15.0, 18.0, 20.0, 22.360679774997898]
    sweeps = {}
    for label, Fv, F1, tc_mm, n_val in [
        ("m2_cr39", -2.0, 4.0, 2.0, 1.50),
        ("m4_cr39", -4.0, 3.0, 1.8, 1.50),
        ("p4_cr39", +4.0, 8.0, 4.2, 1.50),
        ("m8_1base_hi167", -8.0, 1.0, 1.5, 1.67),
        ("m8_8base_hi167", -8.0, 8.0, 2.0, 1.67),
    ]:
        sweeps[label] = [oblique_back_vertex_powers(Fv, F1, tc_mm * 1e-3, n_val, ang, h_bundle=1e-5) for ang in tilt_angles]

    # 7. Prentice vertical prism check (OD -1.00 D vs OS -4.00 D at y_read = 10 mm)
    # 7a. Thin-lens symmetric limit (tc = 0.01 mm, equiconcave F1 = Fv/2)
    p_od_thin = trace_vertical_prism(fp["prentice_F_od_D"], 0.5 * fp["prentice_F_od_D"], 1e-5, fp["n_cr39"], fp["prentice_y_read_m"])
    p_os_thin = trace_vertical_prism(fp["prentice_F_os_D"], 0.5 * fp["prentice_F_os_D"], 1e-5, fp["n_cr39"], fp["prentice_y_read_m"])
    p_imb_thin = abs(p_od_thin - p_os_thin)
    prentice_thin_err = abs(p_imb_thin - prentice_exact)
    # 7b. Realistic thick meniscus pair (B_OD = 4.5 D, tc = 2.0 mm; B_OS = 3.0 D, tc = 1.8 mm)
    p_od_thick = trace_vertical_prism(fp["prentice_F_od_D"], 4.5, 0.0020, fp["n_cr39"], fp["prentice_y_read_m"])
    p_os_thick = trace_vertical_prism(fp["prentice_F_os_D"], 3.0, 0.0018, fp["n_cr39"], fp["prentice_y_read_m"])
    p_imb_thick = abs(p_od_thick - p_os_thick)

    # 8. Nonlinear 2D Weingarten PAL Minkwitz 3-grid convergence (dh = 0.4, 0.2, 0.1 mm, r = 2.0)
    w_c = solve_nonlinear_weingarten_pal(0.0004, fp["pal_add_D"], fp["pal_corridor_L_m"], fp["pal_base_D"], fp["n_cr39"])
    w_m = solve_nonlinear_weingarten_pal(0.0002, fp["pal_add_D"], fp["pal_corridor_L_m"], fp["pal_base_D"], fp["n_cr39"])
    w_f = solve_nonlinear_weingarten_pal(0.0001, fp["pal_add_D"], fp["pal_corridor_L_m"], fp["pal_base_D"], fp["n_cr39"])
    gci_weingarten_grad = celik_gci(w_c["dA_dx_apex_D_m"], w_m["dA_dx_apex_D_m"], w_f["dA_dx_apex_D_m"], r=2.0)
    gci_weingarten_4mm = celik_gci(w_c["A_at_x4mm_y0_D"], w_m["A_at_x4mm_y0_D"], w_f["A_at_x4mm_y0_D"], r=2.0)
    minkwitz_ratio_rel_err = abs(w_f["minkwitz_ratio_apex"] - fp["minkwitz_exact_ratio"]) / fp["minkwitz_exact_ratio"]

    checks = {
        "frozen_analytical_ok": anal_err <= tol["frozen_analytical_abs_err_max"],
        "snell_active_refraction_ok": refract_check["focus_compression_ratio"] >= tol["snell_focus_compression_min"],
        "snell_bundle_monotone_ok": gci_bundle["monotone"],
        "snell_bundle_gci_ok": gci_bundle["gci_fine_rel"] <= tol["snell_bundle_gci_fine_rel_max"],
        "martin_thin_limit_ok": abs(martin_thin["err_C_D"]) <= tol["martin_thin_limit_abs_err_D_max"],
        "high_wrap_thick_breakdown_ok": wrap_thick["max_meridional_err_D"] >= tol["high_wrap_thick_breakdown_D_min"],
        "prentice_thin_limit_ok": prentice_thin_err <= tol["prentice_thin_limit_abs_err_PD_max"],
        "weingarten_monotone_ok": gci_weingarten_grad["monotone"],
        "weingarten_gci_ok": gci_weingarten_grad["gci_fine_rel"] <= tol["weingarten_gci_fine_rel_max"],
        "minkwitz_apex_ratio_ok": minkwitz_ratio_rel_err <= tol["minkwitz_apex_ratio_rel_err_max"],
    }
    checks = {k: bool(v) for k, v in checks.items()}

    out = {
        "project": "P05",
        "all_checks_passed": all(checks.values()),
        "checks": checks,
        "analytical": {
            "prentice_exact_PD": prentice_exact,
            "pal_quintic_peak_grad_D_m": pal_peak_grad_exact,
            "pal_minkwitz_peak_astig_grad_D_m": 2.0 * pal_peak_grad_exact,
            "pal_mvt_floor_astig_grad_D_m": 2.0 * fp["pal_add_D"] / fp["pal_corridor_L_m"],
        },
        "snell_refraction_gate": refract_check,
        "snell_bundle_gci": gci_bundle,
        "martin_thin_limit": martin_thin,
        "high_wrap_thick_breakdown": wrap_thick,
        "high_wrap_orth_angle_check": wrap_thick_orth,
        "high_wrap_post_martin_comp": wrap_thick_post_comp,
        "flat_1base_comparator": flat_1base,
        "oblique_sweeps": sweeps,
        "prentice_prism": {
            "exact_thin_PD": prentice_exact,
            "snell_thin_od_PD": p_od_thin,
            "snell_thin_os_PD": p_os_thin,
            "snell_thin_imbalance_PD": p_imb_thin,
            "snell_thin_abs_err_PD": prentice_thin_err,
            "snell_thick_od_PD": p_od_thick,
            "snell_thick_os_PD": p_os_thick,
            "snell_thick_imbalance_PD": p_imb_thick,
            "thick_vs_prentice_delta_PD": p_imb_thick - prentice_exact,
        },
        "weingarten_pal": {
            "gci_apex_grad": gci_weingarten_grad,
            "gci_x4mm_astig": gci_weingarten_4mm,
            "minkwitz_ratio_rel_err": minkwitz_ratio_rel_err,
            "grid_0p4mm": {k: v for k, v in w_c.items() if k not in ("x_mm_grid", "y_mm_grid", "A_map_D")},
            "grid_0p2mm": {k: v for k, v in w_m.items() if k not in ("x_mm_grid", "y_mm_grid", "A_map_D")},
            "grid_0p1mm": w_f,
        },
    }
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/opt/formalgen-optics/workspace/projects/p05/evidence/sandbox_raw.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_checks_passed": out["all_checks_passed"], "checks": checks}, indent=2))
    if not out["all_checks_passed"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
