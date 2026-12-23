"""Standalone float64 3D non-paraxial thick-toric optical verification suite for P05 v1.2.0.

Self-contained NumPy float64 verification module (zero external sandbox or JAX required).
Run from repository root:
    python3 sim/p05_harris_thick_audit.py
    pytest sim/test_p05_harris_thick_audit.py

Implements and cross-verifies:
  A0: Frozen P05 baseline reproduction (evidence/results.json parity).
  A1: W. F. Harris (2002) / Atchison & Cooke (2024b) thin-lens tilt matrix H, inverse H^-1,
      tensor equivalence A*Q*P0*Q, spherical reduction to the scalar tilted thin-lens equations,
      and Atchison & Cooke (2024b) Table 1 Example 2 verification.
  A2: Exact zero-thickness Snell angular factor vs. first-order approximation,
      plus matched front-curve (+1 D, +8 D) x thickness (0.01, 1.5, 2.0 mm) factorial.
  A3: Reference-surface comparison (actual rear exit point, back-vertex plane z=t_c,
      plane normal to gaze through rear vertex, and 27 mm vertex sphere)
      holding the exiting chief ray fixed.
  A4: 3D non-paraxial vector-Snell thick-toric ray tracer (both barrel/torus_u and
      tire/torus_v surfaces, arbitrary cylinder axis rotation, strict invalid-ray / NaN /
      TIR / backward-intersection rejection with zero silent clamping), full 2x2 local
      power matrix F = -U X^-1, Richardson extrapolation, independent Coddington
      differential-vergence verification, 3-level Celik GCI, rotational covariance,
      and 4-arm x 3-chief-ray comparison.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable

import numpy as np

ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# A1. Power vectors, 2x2 power matrices, and Harris thin-lens tilt algebra
# ---------------------------------------------------------------------------

def sph_cyl_to_power_vec(sphere_D: float, cyl_D: float, axis_deg: float) -> np.ndarray:
    """Convert (S, C, axis_deg) to Thibos power vector [M, J180, J45]."""
    a2 = math.radians(2.0 * axis_deg)
    M = sphere_D + 0.5 * cyl_D
    J180 = -0.5 * cyl_D * math.cos(a2)
    J45 = -0.5 * cyl_D * math.sin(a2)
    return np.array([M, J180, J45], dtype=np.float64)


def power_vec_to_sph_cyl_minus(vec: np.ndarray) -> tuple[float, float, float]:
    """Convert [M, J180, J45] to minus-cylinder (S, C <= 0, axis_deg in [0, 180))."""
    M, J180, J45 = float(vec[0]), float(vec[1]), float(vec[2])
    C = -2.0 * math.hypot(J180, J45)
    S = M - 0.5 * C
    if abs(C) < 1e-14:
        axis_deg = 0.0
    else:
        axis_deg = (0.5 * math.degrees(math.atan2(J45, J180))) % 180.0
    return S, C, axis_deg


def power_vec_to_matrix(vec: np.ndarray) -> np.ndarray:
    """Convert [M, J180, J45] to symmetric 2x2 dioptric power matrix P."""
    M, J180, J45 = float(vec[0]), float(vec[1]), float(vec[2])
    return np.array([[M + J180, J45], [J45, M - J180]], dtype=np.float64)


def matrix_to_power_vec(P: np.ndarray) -> np.ndarray:
    """Convert symmetric 2x2 power matrix P to [M, J180, J45]."""
    M = 0.5 * (P[0, 0] + P[1, 1])
    J180 = 0.5 * (P[0, 0] - P[1, 1])
    J45 = 0.5 * (P[0, 1] + P[1, 0])
    return np.array([M, J180, J45], dtype=np.float64)


def angular_factor_approx(tilt_deg: float, mu: float, n_a: float = 1.0) -> float:
    """First-order thin-lens angular prefactor A = 1 + (n_a / (2 * mu)) * sin^2(phi)."""
    phi = math.radians(tilt_deg)
    return 1.0 + (n_a / (2.0 * mu)) * (math.sin(phi) ** 2)


def angular_factor_exact_snell(tilt_deg: float, mu: float, n_a: float = 1.0) -> float:
    """Exact zero-thickness Snell oblique angular factor (sqrt(mu^2 - n_a^2 sin^2 phi) - n_a cos phi) / (mu - n_a)."""
    phi = math.radians(tilt_deg)
    sin_p = math.sin(phi)
    cos_p = math.cos(phi)
    rad = mu * mu - (n_a * sin_p) ** 2
    if rad <= 0.0:
        raise ValueError("Invalid refractive geometry for exact Snell angular factor.")
    return (math.sqrt(rad) - n_a * cos_p) / (mu - n_a)


def harris_tilt_matrix(
    tilt_deg: float,
    axis_deg: float,
    mu: float,
    n_a: float = 1.0,
    exact_angular: bool = False,
) -> np.ndarray:
    """3x3 power-vector tilt matrix H for tilt `tilt_deg` about axis `axis_deg`."""
    phi = math.radians(tilt_deg)
    th = math.radians(axis_deg)
    A = angular_factor_exact_snell(tilt_deg, mu, n_a) if exact_angular else angular_factor_approx(tilt_deg, mu, n_a)
    q = 1.0 / math.cos(phi)
    t = math.tan(phi) ** 2
    b = (q - 1.0) ** 2
    c = math.cos(2.0 * th)
    s = math.sin(2.0 * th)
    return 0.5 * A * np.array(
        [
            [2.0 + t, -t * c, -t * s],
            [-t * c, 2.0 * q + b * c * c, b * c * s],
            [-t * s, b * c * s, 2.0 * q + b * s * s],
        ],
        dtype=np.float64,
    )


def harris_tilt_tensor(
    P0: np.ndarray,
    tilt_deg: float,
    axis_deg: float,
    mu: float,
    n_a: float = 1.0,
    exact_angular: bool = False,
    inverse: bool = False,
) -> np.ndarray:
    """2x2 tensor formulation P_tilted = A * Q * P0 * Q (or inverse A^-1 Q^-1 P Q^-1)."""
    phi = math.radians(tilt_deg)
    th = math.radians(axis_deg)
    A = angular_factor_exact_snell(tilt_deg, mu, n_a) if exact_angular else angular_factor_approx(tilt_deg, mu, n_a)
    q = 1.0 / math.cos(phi)
    a = np.array([math.cos(th), math.sin(th)], dtype=np.float64)
    aa = np.outer(a, a)
    I2 = np.eye(2, dtype=np.float64)
    if not inverse:
        Q = aa + q * (I2 - aa)
        return A * (Q @ P0 @ Q)
    Q_inv = aa + (1.0 / q) * (I2 - aa)
    return (1.0 / A) * (Q_inv @ P0 @ Q_inv)


# ---------------------------------------------------------------------------
# A4. Exact 3D non-paraxial thick-toric vector-Snell ray tracer (zero clamping)
# ---------------------------------------------------------------------------

def make_toric_radii(
    B_u: float,
    B_v: float,
    F_1: float,
    t_c: float,
    n: float,
) -> tuple[float, float, float, float, float]:
    """Compute exact (R1, R2u, R2v, F2u, F2v) for spherical front F1 and toric rear giving untilted BVP (B_u, B_v)."""
    for name, val in (("B_u", B_u), ("B_v", B_v), ("F_1", F_1), ("t_c", t_c), ("n", n)):
        if not math.isfinite(val):
            raise ValueError(f"Non-finite optical parameter {name}={val}")
    if t_c < 0.0:
        raise ValueError(f"Negative center thickness t_c={t_c}")
    if n <= 1.0:
        raise ValueError(f"Invalid refractive index n={n} <= 1.0")
    denom = 1.0 - (t_c / n) * F_1
    if denom <= 0.0:
        raise ValueError(f"Non-physical thick-lens denominator {denom} for F1={F_1}, t_c={t_c}, n={n}")
    F_front_eff = F_1 / denom
    F2u = B_u - F_front_eff
    F2v = B_v - F_front_eff
    R1 = (n - 1.0) / F_1 if abs(F_1) > 1e-12 else math.inf
    R2u = (1.0 - n) / F2u if abs(F2u) > 1e-12 else math.inf
    R2v = (1.0 - n) / F2v if abs(F2v) > 1e-12 else math.inf
    return R1, R2u, R2v, F2u, F2v


def sphere_sag_and_grad(u: float, v: float, R: float) -> tuple[float, float, float]:
    """Exact spherical sag z(u,v) - z_v and gradient (dz/du, dz/dv). Raises on NaN or domain error."""
    if not (math.isfinite(u) and math.isfinite(v)) or math.isnan(R):
        raise ValueError(f"Non-finite spherical surface input: u={u}, v={v}, R={R}")
    if not math.isfinite(R):
        return 0.0, 0.0, 0.0
    r2 = u * u + v * v
    rad = R * R - r2
    if rad <= 0.0:
        raise ValueError(f"Ray outside spherical aperture: r^2={r2} >= R^2={R*R}")
    s = math.sqrt(rad)
    sgn = 1.0 if R > 0.0 else -1.0
    sag = R - sgn * s
    du = sgn * u / s
    dv = sgn * v / s
    return sag, du, dv


def torus_sag_grad_hess(
    u: float,
    v: float,
    R_u: float,
    R_v: float,
    form: str = "torus_u",
) -> tuple[float, float, float, float, float, float]:
    """Exact circular torus sag z - t_c, gradient (zu, zv), and Hessian (zuu, zuv, zvv).

    `torus_u`: circle of radius R_v in v-z plane revolved around axis parallel to v at z = t_c + R_u.
    `torus_v`: circle of radius R_u in u-z plane revolved around axis parallel to u at z = t_c + R_v.
    Both satisfy z_uu(0,0) = 1/R_u, z_vv(0,0) = 1/R_v, z_uv(0,0) = 0 and reduce identically to a sphere when R_u == R_v.
    """
    if form == "torus_v":
        sag, gv, gu, hvv, huv, huu = torus_sag_grad_hess(v, u, R_v, R_u, form="torus_u")
        return sag, gu, gv, huu, huv, hvv
    if form != "torus_u":
        raise ValueError(f"Unsupported surface form: {form}")
    if not (math.isfinite(u) and math.isfinite(v)) or math.isnan(R_u) or math.isnan(R_v):
        raise ValueError(f"Non-finite toric surface input: u={u}, v={v}, R_u={R_u}, R_v={R_v}")

    if not math.isfinite(R_u) and not math.isfinite(R_v):
        return 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    if not math.isfinite(R_u) or not math.isfinite(R_v):
        raise ValueError("Toric surface requires finite principal radii for both meridians.")
    if R_u * R_v <= 0.0:
        raise ValueError("Same-sign principal radii expected for this circular torus parameterization.")

    sgn = 1.0 if R_u > 0.0 else -1.0
    au, av = abs(R_u), abs(R_v)

    rad_v = av * av - v * v
    if rad_v <= 0.0:
        raise ValueError(f"Ray outside sagittal torus domain: v^2={v*v} >= R_v^2={av*av}")
    s_v = math.sqrt(rad_v)

    W = au - av + s_v
    if W <= 0.0:
        raise ValueError(f"Degenerate torus radius W={W} <= 0")
    W_v = -v / s_v
    W_vv = -(av * av) / (s_v ** 3)

    rad_u = W * W - u * u
    if rad_u <= 0.0:
        raise ValueError(f"Ray outside tangential torus domain: u^2={u*u} >= W^2={W*W}")
    s_u = math.sqrt(rad_u)

    sag = sgn * (au - s_u)
    zu = sgn * (u / s_u)
    zv = -sgn * (W * W_v / s_u)
    zuu = sgn * (W * W) / (s_u ** 3)
    zuv = -sgn * (u * W * W_v) / (s_u ** 3)
    zvv = sgn * (u * u * W_v * W_v - W * W_vv * s_u * s_u) / (s_u ** 3)
    return sag, zu, zv, zuu, zuv, zvv


def _intersect_explicit_surface(
    p0: np.ndarray,
    d: np.ndarray,
    z_v: float,
    sag_grad_fn: Callable[[float, float], tuple[float, float, float]],
    axis_rad: float = 0.0,
    require_forward: bool = True,
) -> tuple[np.ndarray, np.ndarray, tuple[float, float]]:
    """Intersect ray p(t) = p0 + t*d with z = z_v + sag(u, v) in rotated local frame."""
    if not (np.all(np.isfinite(p0)) and np.all(np.isfinite(d)) and math.isfinite(z_v) and math.isfinite(axis_rad)):
        raise ValueError("Non-finite ray or surface parameter.")
    ca, sa = math.cos(axis_rad), math.sin(axis_rad)
    if abs(d[2]) < 1e-12:
        raise ValueError("Ray nearly parallel to z-plane; cannot initialize surface intersection.")
    t = (z_v - p0[2]) / d[2]
    for _ in range(40):
        p = p0 + t * d
        u = ca * p[0] + sa * p[1]
        v = -sa * p[0] + ca * p[1]
        sag, su, sv = sag_grad_fn(u, v)
        f = p[2] - (z_v + sag)
        if abs(f) < 1e-15:
            if require_forward and t <= 0.0:
                raise ValueError(f"Backward ray intersection rejected: t={t} <= 0")
            sx = ca * su - sa * sv
            sy = sa * su + ca * sv
            n_vec = np.array([sx, sy, -1.0], dtype=np.float64)
            n_hat = n_vec / np.linalg.norm(n_vec)
            return p, n_hat, (u, v)
        du_dt = ca * d[0] + sa * d[1]
        dv_dt = -sa * d[0] + ca * d[1]
        df = d[2] - (su * du_dt + sv * dv_dt)
        if abs(df) < 1e-14:
            raise ValueError("Singular Newton derivative during ray-surface intersection.")
        step = f / df
        t -= step
        if abs(step) < 1e-15:
            p = p0 + t * d
            u = ca * p[0] + sa * p[1]
            v = -sa * p[0] + ca * p[1]
            sag, su, sv = sag_grad_fn(u, v)
            if abs(p[2] - (z_v + sag)) >= 1e-13:
                raise ValueError("Newton step vanished without converging on surface.")
            if require_forward and t <= 0.0:
                raise ValueError(f"Backward ray intersection rejected: t={t} <= 0")
            sx = ca * su - sa * sv
            sy = sa * su + ca * sv
            n_vec = np.array([sx, sy, -1.0], dtype=np.float64)
            n_hat = n_vec / np.linalg.norm(n_vec)
            return p, n_hat, (u, v)
    raise ValueError("Newton ray-surface intersection failed to converge within 40 iterations.")


def refract_snell_strict(d_in: np.ndarray, n_hat: np.ndarray, n1: float, n2: float) -> tuple[np.ndarray, float, float]:
    """Exact 3D vector Snell refraction with strict NaN / TIR / backward-ray checks."""
    if not (
        np.all(np.isfinite(d_in))
        and np.all(np.isfinite(n_hat))
        and math.isfinite(n1)
        and math.isfinite(n2)
        and n1 > 0.0
        and n2 > 0.0
    ):
        raise ValueError("Non-finite or non-positive refraction input.")
    cos_i = -float(np.dot(n_hat, d_in))
    if cos_i <= 1e-12:
        raise ValueError(f"Invalid ray incidence: cos_i={cos_i} <= 0 (grazing or backward ray).")
    eta = n1 / n2
    sin2_i = max(0.0, 1.0 - cos_i * cos_i)
    sin2_t = eta * eta * sin2_i
    if sin2_t >= 1.0 - 1e-15:
        raise ValueError(f"Total internal reflection encountered: sin2_t={sin2_t}")
    cos_t = math.sqrt(1.0 - sin2_t)
    d_out = eta * d_in + (eta * cos_i - cos_t) * n_hat
    d_out = d_out / np.linalg.norm(d_out)
    return d_out, cos_i, cos_t


def trace_single_ray_toric(
    p0: np.ndarray,
    d_in: np.ndarray,
    R1: float,
    R2u: float,
    R2v: float,
    t_c: float,
    n: float,
    rear_form: str = "torus_u",
    rear_axis_deg: float = 0.0,
) -> dict:
    """Trace a single 3D ray strictly through spherical front (z=0, R1) and toric rear (z=t_c, R2u, R2v)."""
    d_in = np.asarray(d_in, dtype=np.float64)
    d_in = d_in / np.linalg.norm(d_in)
    p0 = np.asarray(p0, dtype=np.float64)

    p1, n1_hat, _ = _intersect_explicit_surface(p0, d_in, 0.0, lambda u, v: sphere_sag_and_grad(u, v, R1), 0.0)
    d1, cos_i1, cos_t1 = refract_snell_strict(d_in, n1_hat, 1.0, n)

    axis_rad = math.radians(rear_axis_deg)

    def rear_fn(u: float, v: float) -> tuple[float, float, float]:
        sag, su, sv, _, _, _ = torus_sag_grad_hess(u, v, R2u, R2v, form=rear_form)
        return sag, su, sv

    p2, n2_hat, uv2 = _intersect_explicit_surface(p1, d1, t_c, rear_fn, axis_rad)
    if float(np.dot(p2 - p1, d1)) <= 0.0:
        raise ValueError("Non-positive internal path length between front and rear surfaces.")
    d2, cos_i2, cos_t2 = refract_snell_strict(d1, n2_hat, n, 1.0)
    return {
        "p1": p1,
        "d1": d1,
        "n1_hat": n1_hat,
        "cos_i1": cos_i1,
        "cos_t1": cos_t1,
        "p2": p2,
        "d2": d2,
        "n2_hat": n2_hat,
        "cos_i2": cos_i2,
        "cos_t2": cos_t2,
        "uv2": uv2,
        "d_int": float(np.linalg.norm(p2 - p1)),
    }


def make_transverse_basis(d_unit: np.ndarray, ref_vec: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Construct right-handed orthonormal transverse basis (e1, e2) orthogonal to unit ray d_unit."""
    d_unit = d_unit / np.linalg.norm(d_unit)
    if ref_vec is None:
        ref_vec = np.array([0.0, 1.0, 0.0], dtype=np.float64)
        if abs(float(np.dot(d_unit, ref_vec))) > 0.9:
            ref_vec = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    e2 = ref_vec - float(np.dot(ref_vec, d_unit)) * d_unit
    e2 = e2 / np.linalg.norm(e2)
    e1 = np.cross(e2, d_unit)
    e1 = e1 / np.linalg.norm(e1)
    return e1, e2


def find_chief_ray_start(
    aim_mode: str,
    d_nominal: np.ndarray,
    R1: float,
    R2u: float,
    R2v: float,
    t_c: float,
    n: float,
    rear_form: str = "torus_u",
    rear_axis_deg: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Solve for incident chief-ray origin p0 and direction d_in under three physical aim conventions:

    - `front_vertex`: d_in = d_nominal, passes through front vertex (0, 0, 0).
    - `rear_vertex`: d_in = d_nominal, refracted chief ray exits at rear vertex (0, 0, t_c).
    - `fixed_exit_rear_vertex`: exiting chief ray passes through rear vertex (0, 0, t_c) with
      exiting direction d_exit = d_nominal.
    """
    d_nom = np.asarray(d_nominal, dtype=np.float64)
    d_nom = d_nom / np.linalg.norm(d_nom)
    if aim_mode == "front_vertex":
        return -0.02 * d_nom, d_nom

    if aim_mode == "rear_vertex":
        e1, e2 = make_transverse_basis(d_nom)
        ab = np.zeros(2, dtype=np.float64)
        for _ in range(30):
            p0 = -0.02 * d_nom + ab[0] * e1 + ab[1] * e2
            res = trace_single_ray_toric(p0, d_nom, R1, R2u, R2v, t_c, n, rear_form, rear_axis_deg)
            err = res["p2"][:2]
            if np.linalg.norm(err) < 1e-15:
                return p0, d_nom
            eps = 1e-7
            J = np.zeros((2, 2), dtype=np.float64)
            for j, ej in enumerate((e1, e2)):
                r_p = trace_single_ray_toric(p0 + eps * ej, d_nom, R1, R2u, R2v, t_c, n, rear_form, rear_axis_deg)["p2"][:2]
                r_m = trace_single_ray_toric(p0 - eps * ej, d_nom, R1, R2u, R2v, t_c, n, rear_form, rear_axis_deg)["p2"][:2]
                J[:, j] = (r_p - r_m) / (2.0 * eps)
            delta = np.linalg.solve(J, err)
            ab -= delta
            if np.linalg.norm(delta) < 1e-15:
                p0 = -0.02 * d_nom + ab[0] * e1 + ab[1] * e2
                res = trace_single_ray_toric(p0, d_nom, R1, R2u, R2v, t_c, n, rear_form, rear_axis_deg)
                if np.linalg.norm(res["p2"][:2]) < 1e-13:
                    return p0, d_nom
        raise ValueError("Failed to converge rear_vertex chief ray.")

    if aim_mode == "fixed_exit_rear_vertex":
        p2_target = np.array([0.0, 0.0, t_c], dtype=np.float64)
        n2_rev = np.array([0.0, 0.0, 1.0], dtype=np.float64)
        d1_rev, _, _ = refract_snell_strict(-d_nom, n2_rev, 1.0, n)
        p1, n1_fwd, _ = _intersect_explicit_surface(p2_target, d1_rev, 0.0, lambda u, v: sphere_sag_and_grad(u, v, R1), 0.0)
        d_in_rev, _, _ = refract_snell_strict(d1_rev, -n1_fwd, n, 1.0)
        d_in = -d_in_rev
        p0 = p1 - 0.02 * d_in
        chk = trace_single_ray_toric(p0, d_in, R1, R2u, R2v, t_c, n, rear_form, rear_axis_deg)
        if np.linalg.norm(chk["p2"] - p2_target) > 1e-13 or np.linalg.norm(chk["d2"] - d_nom) > 1e-13:
            raise ValueError("Reverse-trace fixed_exit_rear_vertex failed forward round-trip verification.")
        return p0, d_in

    raise ValueError(f"Unknown aim_mode: {aim_mode}")


def trace_toric_power_matrix(
    B_u: float,
    B_v: float,
    F_1: float,
    t_c: float,
    n: float,
    tilt_deg: float,
    tilt_azimuth_deg: float = 0.0,
    rear_axis_deg: float = 0.0,
    rear_form: str = "torus_u",
    aim_mode: str = "front_vertex",
    h_bundle: float = 1e-5,
) -> dict:
    """Compute full 2x2 local power matrix F = -U X^-1 at the chief-ray exit point via 3D vector Snell."""
    for name, val in (
        ("tilt_deg", tilt_deg),
        ("tilt_azimuth_deg", tilt_azimuth_deg),
        ("rear_axis_deg", rear_axis_deg),
        ("h_bundle", h_bundle),
    ):
        if not math.isfinite(val):
            raise ValueError(f"Non-finite optical parameter {name}={val}")
    if h_bundle <= 0.0:
        raise ValueError(f"Non-positive ray-bundle spacing h_bundle={h_bundle}")
    R1, R2u, R2v, F2u, F2v = make_toric_radii(B_u, B_v, F_1, t_c, n)
    phi = math.radians(tilt_deg)
    az = math.radians(tilt_azimuth_deg)
    d_nom = np.array([math.sin(phi) * math.cos(az), math.sin(phi) * math.sin(az), math.cos(phi)], dtype=np.float64)
    sag_ref = np.array([-math.sin(az), math.cos(az), 0.0], dtype=np.float64)

    p0_chief, d_in = find_chief_ray_start(aim_mode, d_nom, R1, R2u, R2v, t_c, n, rear_form, rear_axis_deg)
    e1_in, e2_in = make_transverse_basis(d_in, ref_vec=sag_ref)

    chief = trace_single_ray_toric(p0_chief, d_in, R1, R2u, R2v, t_c, n, rear_form, rear_axis_deg)
    p2_0 = chief["p2"]
    u0 = chief["d2"]
    b1_out, b2_out = make_transverse_basis(u0, ref_vec=sag_ref)

    def proj_ray_to_plane(ray_res: dict, p_plane: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        u = ray_res["d2"]
        denom = float(np.dot(u, u0))
        if abs(denom) < 1e-12:
            raise ValueError("Exiting ray perpendicular to chief ray.")
        s = float(np.dot(p_plane - ray_res["p2"], u0)) / denom
        q = ray_res["p2"] + s * u
        dq = q - p_plane
        q_xy = np.array([float(np.dot(dq, b1_out)), float(np.dot(dq, b2_out))], dtype=np.float64)
        u_xy = np.array([float(np.dot(u, b1_out)) / denom, float(np.dot(u, b2_out)) / denom], dtype=np.float64)
        return q_xy, u_xy

    rays_p = [
        trace_single_ray_toric(p0_chief + h_bundle * e1_in, d_in, R1, R2u, R2v, t_c, n, rear_form, rear_axis_deg),
        trace_single_ray_toric(p0_chief - h_bundle * e1_in, d_in, R1, R2u, R2v, t_c, n, rear_form, rear_axis_deg),
        trace_single_ray_toric(p0_chief + h_bundle * e2_in, d_in, R1, R2u, R2v, t_c, n, rear_form, rear_axis_deg),
        trace_single_ray_toric(p0_chief - h_bundle * e2_in, d_in, R1, R2u, R2v, t_c, n, rear_form, rear_axis_deg),
    ]
    q1p, u1p = proj_ray_to_plane(rays_p[0], p2_0)
    q1m, u1m = proj_ray_to_plane(rays_p[1], p2_0)
    q2p, u2p = proj_ray_to_plane(rays_p[2], p2_0)
    q2m, u2m = proj_ray_to_plane(rays_p[3], p2_0)

    X = np.column_stack([(q1p - q1m) / (2.0 * h_bundle), (q2p - q2m) / (2.0 * h_bundle)])
    U = np.column_stack([(u1p - u1m) / (2.0 * h_bundle), (u2p - u2m) / (2.0 * h_bundle)])
    F_mat = -U @ np.linalg.inv(X)
    asym = abs(float(F_mat[0, 1] - F_mat[1, 0]))
    F_sym = 0.5 * (F_mat + F_mat.T)
    eigvals = np.linalg.eigvalsh(F_sym)
    F_t = float(F_sym[0, 0])
    F_s = float(F_sym[1, 1])
    C_minus = float(eigvals[0] - eigvals[1])
    return {
        "F_mat": F_mat,
        "F_sym": F_sym,
        "symmetry_err_D": asym,
        "F_t_D": F_t,
        "F_s_D": F_s,
        "F_offdiag_D": float(F_sym[0, 1]),
        "F_t_minus_F_s_D": F_t - F_s,
        "C_minus_D": C_minus,
        "C_D": C_minus,
        "M_D": 0.5 * (F_t + F_s),
        "eigvals_D": eigvals.tolist(),
        "tilt_deg": tilt_deg,
        "tilt_azimuth_deg": tilt_azimuth_deg,
        "p1_mm": (chief["p1"] * 1e3).tolist(),
        "p2_mm": (p2_0 * 1e3).tolist(),
        "d_in": d_in.tolist(),
        "u0": u0.tolist(),
        "d_int_mm": chief["d_int"] * 1e3,
        "exit_angle_deg": math.degrees(math.acos(max(-1.0, min(1.0, float(u0[2]))))),
        "chief": chief,
        "R1": R1,
        "R2u": R2u,
        "R2v": R2v,
        "F2u": F2u,
        "F2v": F2v,
    }


def trace_toric_power_matrix_extrapolated(
    B_u: float,
    B_v: float,
    F_1: float,
    t_c: float,
    n: float,
    tilt_deg: float,
    tilt_azimuth_deg: float = 0.0,
    rear_axis_deg: float = 0.0,
    rear_form: str = "torus_u",
    aim_mode: str = "front_vertex",
    h_fine: float = 1e-5,
) -> dict:
    """Richardson-extrapolated (p=2 from 2h and h) 2x2 power matrix matching exact differential limit."""
    tr_c = trace_toric_power_matrix(B_u, B_v, F_1, t_c, n, tilt_deg, tilt_azimuth_deg, rear_axis_deg, rear_form, aim_mode, h_bundle=2.0 * h_fine)
    tr_f = trace_toric_power_matrix(B_u, B_v, F_1, t_c, n, tilt_deg, tilt_azimuth_deg, rear_axis_deg, rear_form, aim_mode, h_bundle=h_fine)
    F_mat = (4.0 * tr_f["F_mat"] - tr_c["F_mat"]) / 3.0
    asym = abs(float(F_mat[0, 1] - F_mat[1, 0]))
    F_sym = 0.5 * (F_mat + F_mat.T)
    eigvals = np.linalg.eigvalsh(F_sym)
    C_minus = float(eigvals[0] - eigvals[1])
    out = dict(tr_f)
    out.update({
        "F_mat": F_mat,
        "F_sym": F_sym,
        "symmetry_err_D": asym,
        "F_t_D": float(F_sym[0, 0]),
        "F_s_D": float(F_sym[1, 1]),
        "F_offdiag_D": float(F_sym[0, 1]),
        "F_t_minus_F_s_D": float(F_sym[0, 0] - F_sym[1, 1]),
        "C_minus_D": C_minus,
        "C_D": C_minus,
        "M_D": 0.5 * float(F_sym[0, 0] + F_sym[1, 1]),
        "eigvals_D": eigvals.tolist(),
        "raw_h_fine_Ft_D": tr_f["F_t_D"],
        "raw_h_fine_Fs_D": tr_f["F_s_D"],
    })
    return out


def coddington_aligned_verification(
    B_u: float,
    B_v: float,
    F_1: float,
    t_c: float,
    n: float,
    tilt_deg: float,
    rear_form: str = "torus_u",
    aim_mode: str = "front_vertex",
) -> dict:
    """Independent Coddington differential-vergence trace in the aligned x-z plane (az=0, rear_axis=0)."""
    R1, R2u, R2v, _, _ = make_toric_radii(B_u, B_v, F_1, t_c, n)
    phi = math.radians(tilt_deg)
    d_nom = np.array([math.sin(phi), 0.0, math.cos(phi)], dtype=np.float64)
    p0_chief, d_in = find_chief_ray_start(aim_mode, d_nom, R1, R2u, R2v, t_c, n, rear_form, 0.0)
    chief = trace_single_ray_toric(p0_chief, d_in, R1, R2u, R2v, t_c, n, rear_form, 0.0)

    k1 = 1.0 / R1 if math.isfinite(R1) else 0.0
    c_i1, c_t1 = chief["cos_i1"], chief["cos_t1"]
    Ls1 = (n * c_t1 - 1.0 * c_i1) * k1
    Lt1 = (n * c_t1 - 1.0 * c_i1) * k1 / (c_t1 * c_t1)

    d_int = chief["d_int"]
    Ls2_in = Ls1 / (1.0 - (d_int / n) * Ls1)
    Lt2_in = Lt1 / (1.0 - (d_int / n) * Lt1)

    u2, v2 = chief["uv2"]
    assert abs(v2) < 1e-13, f"Aligned check requires v2=0, got {v2}"
    _, zu, zv, zuu, zuv, zvv = torus_sag_grad_hess(u2, 0.0, R2u, R2v, form=rear_form)
    assert abs(zv) < 1e-13 and abs(zuv) < 1e-13
    W = math.sqrt(1.0 + zu * zu)
    k2_t = zuu / (W ** 3)
    k2_s = zvv / W

    c_i2, c_t2 = chief["cos_i2"], chief["cos_t2"]
    d_n2 = 1.0 * c_t2 - n * c_i2
    Ls_out = Ls2_in + d_n2 * k2_s
    Lt_out = (Lt2_in * (c_i2 * c_i2) + d_n2 * k2_t) / (c_t2 * c_t2)
    return {
        "F_s_codd_D": float(Ls_out),
        "F_t_codd_D": float(Lt_out),
        "C_codd_D": float(Lt_out - Ls_out),
        "k2_t": float(k2_t),
        "k2_s": float(k2_s),
    }


def transfer_vergence_matrix(F_mat: np.ndarray, signed_dist_m: float) -> np.ndarray:
    """Propagate 2x2 vergence matrix F in air along chief ray by signed_dist_m: F(d) = F (I - d F)^-1."""
    I2 = np.eye(2, dtype=np.float64)
    return F_mat @ np.linalg.inv(I2 - signed_dist_m * F_mat)


def reference_surface_comparison(
    trace_res: dict,
    t_c: float,
    tilt_deg: float,
    r_vs_m: float = 0.027,
    tilt_azimuth_deg: float | None = None,
) -> dict:
    """Hold exiting chief ray fixed and re-reference F_sym to four surfaces."""
    if not (math.isfinite(t_c) and math.isfinite(tilt_deg) and math.isfinite(r_vs_m) and r_vs_m > 0.0):
        raise ValueError("Invalid reference-surface geometry parameter.")
    az_deg = float(trace_res.get("tilt_azimuth_deg", 0.0)) if tilt_azimuth_deg is None else float(tilt_azimuth_deg)
    if not math.isfinite(az_deg):
        raise ValueError("Non-finite tilt_azimuth_deg.")
    p2 = np.array(trace_res["p2_mm"], dtype=np.float64) * 1e-3
    u0 = np.array(trace_res["u0"], dtype=np.float64)
    F0 = trace_res["F_sym"]
    rv = np.array([0.0, 0.0, t_c], dtype=np.float64)
    phi = math.radians(tilt_deg)
    az = math.radians(az_deg)
    d_nom = np.array([math.sin(phi) * math.cos(az), math.sin(phi) * math.sin(az), math.cos(phi)], dtype=np.float64)

    s_exit = 0.0
    s_zplane = (t_c - p2[2]) / u0[2]
    s_nom_plane = -float(np.dot(p2 - rv, d_nom)) / float(np.dot(u0, d_nom))
    q = p2 - (rv + r_vs_m * d_nom)
    b_half = float(np.dot(q, u0))
    c = float(np.dot(q, q)) - r_vs_m * r_vs_m
    disc = b_half * b_half - c
    if disc < 0.0:
        raise ValueError("Exiting chief ray misses vertex sphere.")
    r1 = -b_half - math.sqrt(disc)
    r2 = -b_half + math.sqrt(disc)
    s_vs = r1 if abs(r1) < abs(r2) else r2

    out = {}
    for label, s in [
        ("exit_point", s_exit),
        ("back_vertex_plane_z_tc", s_zplane),
        ("rear_vertex_plane_normal_to_gaze", s_nom_plane),
        ("vertex_sphere_27mm", s_vs),
    ]:
        F_ref = transfer_vergence_matrix(F0, s)
        out[label] = {
            "signed_dist_mm": float(s * 1e3),
            "F_t_D": float(F_ref[0, 0]),
            "F_s_D": float(F_ref[1, 1]),
            "C_D": float(F_ref[0, 0] - F_ref[1, 1]),
        }
    out["delta_vs_minus_gaze_plane_Ft_D"] = out["vertex_sphere_27mm"]["F_t_D"] - out["rear_vertex_plane_normal_to_gaze"]["F_t_D"]
    out["delta_vs_minus_back_plane_Ft_D"] = out["vertex_sphere_27mm"]["F_t_D"] - out["back_vertex_plane_z_tc"]["F_t_D"]
    out["delta_vs_minus_exit_Ft_D"] = out["vertex_sphere_27mm"]["F_t_D"] - out["exit_point"]["F_t_D"]
    out["delta_zplane_minus_exit_Ft_D"] = out["back_vertex_plane_z_tc"]["F_t_D"] - out["exit_point"]["F_t_D"]
    return out


def celik_gci(f3: float, f2: float, f1: float, r: float = 2.0) -> dict:
    e32 = f3 - f2
    e21 = f2 - f1
    monotone = (e32 * e21 > 0.0) and (abs(e21) < abs(e32))
    p_obs = math.log(abs(e32 / e21)) / math.log(r) if (abs(e21) > 1e-15 and abs(e32) > 1e-15) else 2.0
    p_eff = max(0.5, min(p_obs, 4.0))
    ea21 = abs(e21 / f1) if abs(f1) > 1e-15 else abs(e21)
    gci_fine = 1.25 * ea21 / (r ** p_eff - 1.0)
    f_ext = (r ** p_eff * f1 - f2) / (r ** p_eff - 1.0)
    return {
        "f3": float(f3),
        "f2": float(f2),
        "f1": float(f1),
        "monotone": bool(monotone),
        "p_observed": float(p_obs),
        "gci_fine_pct": float(gci_fine * 100.0),
        "f_extrapolated": float(f_ext),
    }


def run_full_audit() -> dict:
    """Run A1-A4 thick-toric verification study and return machine-readable receipt dictionary."""
    tilt_rss = math.hypot(20.0, 10.0)  # 22.360679774997898 deg
    tilt_orth = math.degrees(math.acos(math.cos(math.radians(20.0)) * math.cos(math.radians(10.0))))
    n_hi = 1.67
    target_D = -8.0

    # --- A1: Harris matrix verification ---
    rng_errs_tensor = []
    rng_errs_inv = []
    for S in (-8.0, -4.0, +4.0, +20.0):
        for C in (0.0, -1.5, -2.79):
            for ax in (0.0, 35.0, 90.0, 145.0):
                for phi in (0.0, 10.0, 20.0):
                    for th in (0.0, 35.0, 90.0):
                        v0 = sph_cyl_to_power_vec(S, C, ax)
                        P0 = power_vec_to_matrix(v0)
                        H = harris_tilt_matrix(phi, th, mu=1.67, n_a=1.0)
                        v_t_vec = H @ v0
                        v_t_ten = matrix_to_power_vec(harris_tilt_tensor(P0, phi, th, mu=1.67, n_a=1.0))
                        rng_errs_tensor.append(float(np.max(np.abs(v_t_vec - v_t_ten))))
                        v_back = np.linalg.solve(H, v_t_vec)
                        rng_errs_inv.append(float(np.max(np.abs(v_back - v0))))

    martin_equiv_errs = []
    for S in (-8.0, -4.0, +4.0):
        for n_val in (1.50, 1.67):
            for phi in (0.0, 10.0, 20.0, tilt_rss):
                v_t = harris_tilt_matrix(phi, 0.0, mu=n_val, n_a=1.0) @ sph_cyl_to_power_vec(S, 0.0, 0.0)
                P_t = power_vec_to_matrix(v_t)
                Fs_h, Ft_h = float(P_t[0, 0]), float(P_t[1, 1])
                rad = math.radians(phi)
                Fs_m = S * (1.0 + math.sin(rad) ** 2 / (2.0 * n_val))
                Ft_m = Fs_m * (1.0 + math.tan(rad) ** 2)
                martin_equiv_errs.append(max(abs(Fs_h - Fs_m), abs(Ft_h - Ft_m)))

    # Atchison & Cooke (2024b) Table 1 Example 2 check (assumed aqueous index n_a = 1.336)
    v_iol_target = sph_cyl_to_power_vec(20.0, -2.79, 90.0)
    H_iol = harris_tilt_matrix(20.0, 35.0, mu=1.5, n_a=1.336)
    ac_ex2_clean = power_vec_to_sph_cyl_minus(np.linalg.solve(H_iol, v_iol_target))

    def harris_sphere_inverse_principals(target: float, phi_deg: float, n_val: float, exact_ang: bool) -> tuple[float, float]:
        H = harris_tilt_matrix(phi_deg, 90.0, mu=n_val, n_a=1.0, exact_angular=exact_ang)
        v_req = np.linalg.solve(H, sph_cyl_to_power_vec(target, 0.0, 0.0))
        P_req = power_vec_to_matrix(v_req)
        return float(P_req[0, 0]), float(P_req[1, 1])

    Bt_approx, Bs_approx = harris_sphere_inverse_principals(target_D, tilt_rss, n_hi, exact_ang=False)
    Bt_exact, Bs_exact = harris_sphere_inverse_principals(target_D, tilt_rss, n_hi, exact_ang=True)
    Bt_orth_approx, Bs_orth_approx = harris_sphere_inverse_principals(target_D, tilt_orth, n_hi, exact_ang=False)

    # --- A2: Zero-thickness angular approximation & base x thickness factorial ---
    A_approx_rss = angular_factor_approx(tilt_rss, n_hi, 1.0)
    A_exact_rss = angular_factor_exact_snell(tilt_rss, n_hi, 1.0)
    sec2_rss = 1.0 / (math.cos(math.radians(tilt_rss)) ** 2)
    Ft_thin_approx = target_D * A_approx_rss * sec2_rss
    Ft_thin_exact = target_D * A_exact_rss * sec2_rss
    uncomp_steep = trace_toric_power_matrix(target_D, target_D, 8.0, 0.0020, n_hi, tilt_rss, aim_mode="front_vertex")

    thin_form_checks = {}
    for label, F1_val in [("equiconcave_-4base", -4.0), ("flat_1base", 1.0), ("steep_8base", 8.0)]:
        r = trace_toric_power_matrix(target_D, target_D, F1_val, 1e-5, n_hi, tilt_rss, aim_mode="front_vertex")
        thin_form_checks[label] = {
            "F_s_D": r["F_s_D"],
            "F_t_D": r["F_t_D"],
            "err_Ft_vs_martin_D": r["F_t_D"] - Ft_thin_approx,
            "err_Ft_vs_exact_zero_thick_D": r["F_t_D"] - Ft_thin_exact,
        }

    factorial = {}
    max_codd_diff_factorial = 0.0
    for aim in ("front_vertex", "rear_vertex", "fixed_exit_rear_vertex"):
        factorial[aim] = {}
        for F1_val in (1.0, 8.0):
            for tc_mm in (0.01, 1.5, 2.0):
                key = f"F1_{int(F1_val)}D_tc_{tc_mm:.2f}mm"
                tr = trace_toric_power_matrix_extrapolated(Bt_approx, Bs_approx, F1_val, tc_mm * 1e-3, n_hi, tilt_rss, rear_form="torus_u", aim_mode=aim)
                cd = coddington_aligned_verification(Bt_approx, Bs_approx, F1_val, tc_mm * 1e-3, n_hi, tilt_rss, rear_form="torus_u", aim_mode=aim)
                cd_diff = max(abs(tr["F_s_D"] - cd["F_s_codd_D"]), abs(tr["F_t_D"] - cd["F_t_codd_D"]))
                max_codd_diff_factorial = max(max_codd_diff_factorial, cd_diff)
                factorial[aim][key] = {
                    "F_s_D": tr["F_s_D"],
                    "F_t_D": tr["F_t_D"],
                    "C_D": tr["C_D"],
                    "res_Fs_D": tr["F_s_D"] - target_D,
                    "res_Ft_D": tr["F_t_D"] - target_D,
                    "max_abs_res_D": max(abs(tr["F_s_D"] - target_D), abs(tr["F_t_D"] - target_D)),
                    "coddington_diff_D": cd_diff,
                }

    # --- A4: 4 comparison arms x 3 chief-ray aims + barrel vs tire torus + exact orthogonal angle ---
    arms_spec = [
        ("uncompensated_sphere", target_D, target_D),
        ("p05_spherical_tan_comp", Bt_approx, Bt_approx),
        ("harris_approx_toric_comp", Bt_approx, Bs_approx),
        ("harris_exact_ang_toric_comp", Bt_exact, Bs_exact),
    ]
    arms_results = {}
    max_codd_diff_arms = 0.0
    max_sym_err_all = 0.0
    for arm_name, Bu, Bv in arms_spec:
        arms_results[arm_name] = {}
        for aim in ("front_vertex", "rear_vertex", "fixed_exit_rear_vertex"):
            tr_u = trace_toric_power_matrix_extrapolated(Bu, Bv, 8.0, 0.0020, n_hi, tilt_rss, rear_form="torus_u", aim_mode=aim)
            tr_v = trace_toric_power_matrix_extrapolated(Bu, Bv, 8.0, 0.0020, n_hi, tilt_rss, rear_form="torus_v", aim_mode=aim)
            cd_u = coddington_aligned_verification(Bu, Bv, 8.0, 0.0020, n_hi, tilt_rss, rear_form="torus_u", aim_mode=aim)
            cd_v = coddington_aligned_verification(Bu, Bv, 8.0, 0.0020, n_hi, tilt_rss, rear_form="torus_v", aim_mode=aim)
            diff_u = max(abs(tr_u["F_s_D"] - cd_u["F_s_codd_D"]), abs(tr_u["F_t_D"] - cd_u["F_t_codd_D"]))
            diff_v = max(abs(tr_v["F_s_D"] - cd_v["F_s_codd_D"]), abs(tr_v["F_t_D"] - cd_v["F_t_codd_D"]))
            max_codd_diff_arms = max(max_codd_diff_arms, diff_u, diff_v)
            max_sym_err_all = max(max_sym_err_all, tr_u["symmetry_err_D"], tr_v["symmetry_err_D"])
            arms_results[arm_name][aim] = {
                "B_t_D": Bu,
                "B_s_D": Bv,
                "torus_u": {
                    "F_s_D": tr_u["F_s_D"],
                    "F_t_D": tr_u["F_t_D"],
                    "C_D": tr_u["C_D"],
                    "res_Fs_D": tr_u["F_s_D"] - target_D,
                    "res_Ft_D": tr_u["F_t_D"] - target_D,
                    "coddington_diff_D": diff_u,
                    "p2_x_mm": tr_u["p2_mm"][0],
                    "exit_angle_deg": tr_u["exit_angle_deg"],
                },
                "torus_v": {
                    "F_s_D": tr_v["F_s_D"],
                    "F_t_D": tr_v["F_t_D"],
                    "C_D": tr_v["C_D"],
                    "res_Fs_D": tr_v["F_s_D"] - target_D,
                    "res_Ft_D": tr_v["F_t_D"] - target_D,
                    "coddington_diff_D": diff_v,
                },
                "barrel_vs_tire_delta_Fs_D": tr_v["F_s_D"] - tr_u["F_s_D"],
                "barrel_vs_tire_delta_Ft_D": tr_v["F_t_D"] - tr_u["F_t_D"],
            }

    orth_harris = {}
    max_codd_diff_orth = 0.0
    for aim in ("front_vertex", "rear_vertex", "fixed_exit_rear_vertex"):
        tr = trace_toric_power_matrix_extrapolated(Bt_orth_approx, Bs_orth_approx, 8.0, 0.0020, n_hi, tilt_orth, rear_form="torus_u", aim_mode=aim)
        cd = coddington_aligned_verification(Bt_orth_approx, Bs_orth_approx, 8.0, 0.0020, n_hi, tilt_orth, rear_form="torus_u", aim_mode=aim)
        cd_diff = max(abs(tr["F_s_D"] - cd["F_s_codd_D"]), abs(tr["F_t_D"] - cd["F_t_codd_D"]))
        max_codd_diff_orth = max(max_codd_diff_orth, cd_diff)
        orth_harris[aim] = {
            "F_s_D": tr["F_s_D"],
            "F_t_D": tr["F_t_D"],
            "C_D": tr["C_D"],
            "res_Fs_D": tr["F_s_D"] - target_D,
            "res_Ft_D": tr["F_t_D"] - target_D,
            "coddington_diff_D": cd_diff,
        }

    # --- A3: Reference-surface comparison ---
    tr_harris_fv = trace_toric_power_matrix_extrapolated(Bt_approx, Bs_approx, 8.0, 0.0020, n_hi, tilt_rss, rear_form="torus_u", aim_mode="front_vertex")
    ref_surface_harris_fv = reference_surface_comparison(tr_harris_fv, 0.0020, tilt_rss, r_vs_m=0.027)
    ref_surface_uncomp_fv = reference_surface_comparison(uncomp_steep, 0.0020, tilt_rss, r_vs_m=0.027)

    # --- 3-level bundle convergence (Celik GCI) ---
    g_c = trace_toric_power_matrix(Bt_approx, Bs_approx, 8.0, 0.0020, n_hi, tilt_rss, rear_form="torus_u", aim_mode="front_vertex", h_bundle=0.00020)
    g_m = trace_toric_power_matrix(Bt_approx, Bs_approx, 8.0, 0.0020, n_hi, tilt_rss, rear_form="torus_u", aim_mode="front_vertex", h_bundle=0.00010)
    g_f = trace_toric_power_matrix(Bt_approx, Bs_approx, 8.0, 0.0020, n_hi, tilt_rss, rear_form="torus_u", aim_mode="front_vertex", h_bundle=0.00005)
    gci_toric_Ft = celik_gci(g_c["F_t_D"], g_m["F_t_D"], g_f["F_t_D"], r=2.0)
    gci_toric_Fs = celik_gci(g_c["F_s_D"], g_m["F_s_D"], g_f["F_s_D"], r=2.0)

    # --- Rotational covariance, non-aligned symmetry, untilted recovery, two-sphere shortcut bias ---
    base_rot = trace_toric_power_matrix_extrapolated(Bt_approx, Bs_approx, 8.0, 0.0020, n_hi, tilt_rss, tilt_azimuth_deg=0.0, rear_axis_deg=0.0, aim_mode="front_vertex")
    rot_37 = trace_toric_power_matrix_extrapolated(Bt_approx, Bs_approx, 8.0, 0.0020, n_hi, tilt_rss, tilt_azimuth_deg=37.0, rear_axis_deg=37.0, aim_mode="front_vertex")
    rot_cov_err = float(np.max(np.abs(base_rot["F_sym"] - rot_37["F_sym"])))
    non_aligned = trace_toric_power_matrix_extrapolated(Bt_approx, Bs_approx, 8.0, 0.0020, n_hi, tilt_rss, tilt_azimuth_deg=0.0, rear_axis_deg=25.0, aim_mode="front_vertex")
    untilt = trace_toric_power_matrix_extrapolated(Bt_approx, Bs_approx, 8.0, 0.0020, n_hi, 0.0, aim_mode="front_vertex")
    untilt_err = max(abs(untilt["F_t_D"] - Bt_approx), abs(untilt["F_s_D"] - Bs_approx))
    sph_bs_only = trace_toric_power_matrix_extrapolated(Bs_approx, Bs_approx, 8.0, 0.0020, n_hi, tilt_rss, aim_mode="front_vertex")
    two_sphere_shortcut_bias_Fs_D = sph_bs_only["F_s_D"] - tr_harris_fv["F_s_D"]

    # Flat formatted summary strings for Typst #R(...) bindings
    fv = arms_results["harris_approx_toric_comp"]["front_vertex"]["torus_u"]
    rv = arms_results["harris_approx_toric_comp"]["rear_vertex"]["torus_u"]
    fx = arms_results["harris_approx_toric_comp"]["fixed_exit_rear_vertex"]["torus_u"]
    fxe = arms_results["harris_exact_ang_toric_comp"]["fixed_exit_rear_vertex"]["torus_u"]
    sfv = arms_results["p05_spherical_tan_comp"]["front_vertex"]["torus_u"]
    srv = arms_results["p05_spherical_tan_comp"]["rear_vertex"]["torus_u"]
    sfx = arms_results["p05_spherical_tan_comp"]["fixed_exit_rear_vertex"]["torus_u"]
    summary = {
        "harris_sphere_max_err_D": f"{max(martin_equiv_errs):.2e}",
        "harris_tensor_max_err_D": f"{max(rng_errs_tensor):.2e}",
        "ac_ex2_S_D": f"{ac_ex2_clean[0]:.2f}",
        "ac_ex2_C_D": f"{ac_ex2_clean[1]:.2f}",
        "ac_ex2_axis_deg": f"{ac_ex2_clean[2]:.1f}",
        "harris_Bt_D": f"{Bt_approx:.3f}",
        "harris_Bs_D": f"{Bs_approx:.3f}",
        "harris_cyl_D": f"{Bs_approx - Bt_approx:.3f}",
        "angular_share_Ft_D": f"{Ft_thin_exact - Ft_thin_approx:.3f}",
        "finite_form_share_Ft_D": f"{uncomp_steep['F_t_D'] - Ft_thin_exact:.3f}",
        "thin_8base_exact_err_D": f"{abs(thin_form_checks['steep_8base']['err_Ft_vs_exact_zero_thick_D']):.4f}",
        "sphere_fv_C_D": f"{sfv['C_D']:.3f}",
        "sphere_rv_C_D": f"{srv['C_D']:.3f}",
        "sphere_fx_C_D": f"{sfx['C_D']:.3f}",
        "harris_fv_Fs_D": f"{fv['F_s_D']:.3f}",
        "harris_fv_Ft_D": f"{fv['F_t_D']:.3f}",
        "harris_fv_C_D": f"{fv['C_D']:.3f}",
        "harris_fv_res_Ft_D": f"{fv['res_Ft_D']:.3f}",
        "harris_rv_Fs_D": f"{rv['F_s_D']:.3f}",
        "harris_rv_Ft_D": f"{rv['F_t_D']:.3f}",
        "harris_rv_C_D": f"{rv['C_D']:.3f}",
        "harris_rv_res_Ft_D": f"{rv['res_Ft_D']:.3f}",
        "harris_fx_Fs_D": f"{fx['F_s_D']:.3f}",
        "harris_fx_Ft_D": f"{fx['F_t_D']:.3f}",
        "harris_fx_C_D": f"{fx['C_D']:.3f}",
        "harris_fx_res_Ft_D": f"{fx['res_Ft_D']:.3f}",
        "harris_fxe_Fs_D": f"{fxe['F_s_D']:.3f}",
        "harris_fxe_Ft_D": f"{fxe['F_t_D']:.3f}",
        "harris_fxe_C_D": f"{fxe['C_D']:.3f}",
        "harris_fxe_res_Ft_D": f"{fxe['res_Ft_D']:.3f}",
        "barrel_vs_tire_fv_dFs_D": f"{abs(arms_results['harris_approx_toric_comp']['front_vertex']['barrel_vs_tire_delta_Fs_D']):.6f}",
        "two_sphere_bias_Fs_D": f"{two_sphere_shortcut_bias_Fs_D:.5f}",
        "ref_vs_minus_gaze_comp_D": f"{ref_surface_harris_fv['delta_vs_minus_gaze_plane_Ft_D']:.5f}",
        "ref_vs_minus_bvp_comp_D": f"{ref_surface_harris_fv['delta_vs_minus_back_plane_Ft_D']:.4f}",
        "ref_vs_minus_bvp_uncomp_D": f"{ref_surface_uncomp_fv['delta_vs_minus_back_plane_Ft_D']:.4f}",
        "p2_exit_x_uncomp_mm": f"{uncomp_steep['p2_mm'][0]:.3f}",
        "p2_exit_x_comp_mm": f"{fv['p2_x_mm']:.3f}",
        "coddington_arms_max_D": f"{max_codd_diff_arms:.2e}",
        "coddington_factorial_max_D": f"{max_codd_diff_factorial:.2e}",
        "coddington_orth_max_D": f"{max_codd_diff_orth:.2e}",
        "rot_cov_37deg_D": f"{rot_cov_err:.2e}",
        "untilt_recovery_D": f"{untilt_err:.2e}",
        "toric_gci_Ft_pct": f"{gci_toric_Ft['gci_fine_pct']:.4f}",
        "toric_gci_p_obs": f"{gci_toric_Ft['p_observed']:.3f}",
        "orth_fv_res_Ft_D": f"{orth_harris['front_vertex']['res_Ft_D']:.3f}",
        "orth_rv_res_Ft_D": f"{orth_harris['rear_vertex']['res_Ft_D']:.3f}",
        "orth_fx_res_Ft_D": f"{orth_harris['fixed_exit_rear_vertex']['res_Ft_D']:.3f}",
        "fact_fv_1base_1p5_res_Ft_D": f"{factorial['front_vertex']['F1_1D_tc_1.50mm']['res_Ft_D']:.3f}",
        "fact_fv_1base_2p0_res_Ft_D": f"{factorial['front_vertex']['F1_1D_tc_2.00mm']['res_Ft_D']:.3f}",
        "fact_fv_8base_1p5_res_Ft_D": f"{factorial['front_vertex']['F1_8D_tc_1.50mm']['res_Ft_D']:.3f}",
        "fact_fv_8base_2p0_res_Ft_D": f"{factorial['front_vertex']['F1_8D_tc_2.00mm']['res_Ft_D']:.3f}",
        "fact_fx_1base_2p0_res_Ft_D": f"{factorial['fixed_exit_rear_vertex']['F1_1D_tc_2.00mm']['res_Ft_D']:.3f}",
        "fact_fx_8base_1p5_res_Ft_D": f"{factorial['fixed_exit_rear_vertex']['F1_8D_tc_1.50mm']['res_Ft_D']:.3f}",
        "fact_fx_8base_2p0_res_Ft_D": f"{factorial['fixed_exit_rear_vertex']['F1_8D_tc_2.00mm']['res_Ft_D']:.3f}",
    }

    return {
        "schema": "p05.harris_thick_audit.v1",
        "tilt_rss_deg": tilt_rss,
        "tilt_orth_deg": tilt_orth,
        "summary": summary,
        "A1_harris_matrix": {
            "max_tensor_vs_vector_err_D": max(rng_errs_tensor),
            "max_inverse_roundtrip_err_D": max(rng_errs_inv),
            "max_sphere_vs_martin_err_D": max(martin_equiv_errs),
            "atchison_cooke_ex2_clean_sph_cyl_ax": list(ac_ex2_clean),
            "atchison_cooke_ex2_reported": [17.94, -2.64, 66.3],
            "harris_approx_untilted_target_Bt_Bs_D": [Bt_approx, Bs_approx],
            "harris_approx_untilted_minus_cyl_x180": [Bt_approx, Bs_approx - Bt_approx, 180.0],
            "harris_exact_untilted_target_Bt_Bs_D": [Bt_exact, Bs_exact],
        },
        "A2_zero_thickness_and_factorial": {
            "A_approx_rss": A_approx_rss,
            "A_exact_snell_rss": A_exact_rss,
            "Ft_thin_approx_D": Ft_thin_approx,
            "Ft_thin_exact_snell_D": Ft_thin_exact,
            "angular_approx_share_of_uncomp_Ft_err_D": Ft_thin_exact - Ft_thin_approx,
            "finite_form_share_of_uncomp_Ft_err_D": uncomp_steep["F_t_D"] - Ft_thin_exact,
            "total_uncomp_Ft_err_vs_martin_D": uncomp_steep["F_t_D"] - Ft_thin_approx,
            "thin_0p01mm_form_checks": thin_form_checks,
            "factorial_harris_comp": factorial,
        },
        "A3_reference_surfaces": {
            "harris_comp_front_vertex_aim": ref_surface_harris_fv,
            "uncomp_steep_front_vertex_aim": ref_surface_uncomp_fv,
        },
        "A4_toric_arms_and_gates": {
            "arms": arms_results,
            "exact_orth_angle_harris_comp": orth_harris,
            "gci_toric_Ft": gci_toric_Ft,
            "gci_toric_Fs": gci_toric_Fs,
            "max_coddington_diff_arms_D": max_codd_diff_arms,
            "max_coddington_diff_factorial_D": max_codd_diff_factorial,
            "max_coddington_diff_orth_D": max_codd_diff_orth,
            "max_coddington_diff_D": max(max_codd_diff_arms, max_codd_diff_factorial, max_codd_diff_orth),
            "max_matrix_symmetry_err_D": max_sym_err_all,
            "non_aligned_25deg_symmetry_err_D": non_aligned["symmetry_err_D"],
            "rotational_covariance_37deg_err_D": rot_cov_err,
            "untilted_recovery_err_D": untilt_err,
            "two_sphere_shortcut_bias_Fs_D": two_sphere_shortcut_bias_Fs_D,
        },
    }


def main() -> None:
    res = run_full_audit()
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "evidence" / "harris_thick_audit.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path.relative_to(ROOT) if out_path.is_relative_to(ROOT) else out_path}")
    s = res["summary"]
    print(
        f"Harris thick audit OK: arms_codd={s['coddington_arms_max_D']} D, "
        f"fact_codd={s['coddington_factorial_max_D']} D, "
        f"res_Ft=[fv:{s['harris_fv_res_Ft_D']}, rv:{s['harris_rv_res_Ft_D']}, fx:{s['harris_fx_res_Ft_D']}] D"
    )


if __name__ == "__main__":
    main()
