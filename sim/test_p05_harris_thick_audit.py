"""Deterministic pytest verification suite for P05 v1.2.0 thick-toric and Harris matrix audit."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sim"))

from p05_harris_thick_audit import (
    coddington_aligned_verification,
    make_toric_radii,
    reference_surface_comparison,
    refract_snell_strict,
    run_full_audit,
    sphere_sag_and_grad,
    torus_sag_grad_hess,
    trace_single_ray_toric,
    trace_toric_power_matrix,
    trace_toric_power_matrix_extrapolated,
)

P05_RESULTS_PATH = ROOT / "evidence" / "results.json"


def test_a0_reproduces_frozen_p05_results_json() -> None:
    stored = json.loads(P05_RESULTS_PATH.read_text(encoding="utf-8"))
    tilt_rss = math.hypot(20.0, 10.0)
    thin = trace_toric_power_matrix(-4.0, -4.0, -2.0, 1e-5, 1.50, 10.0, aim_mode="front_vertex")
    assert f"{thin['F_s_D']:.3f}" == stored["martin_thin_Fs_D"]
    assert f"{thin['F_t_D']:.3f}" == stored["martin_thin_Ft_D"]
    assert f"{thin['C_D']:.5f}" == stored["martin_thin_Cs_D"]

    steep = trace_toric_power_matrix(-8.0, -8.0, 8.0, 0.0020, 1.67, tilt_rss, aim_mode="front_vertex")
    assert f"{steep['F_s_D']:.3f}" == stored["wrap8_Fs_D"]
    assert f"{steep['F_t_D']:.3f}" == stored["wrap8_Ft_D"]
    assert f"{steep['C_D']:.3f}" == stored["wrap8_C_snell_D"]

    flat = trace_toric_power_matrix(-8.0, -8.0, 1.0, 0.0015, 1.67, 20.0, aim_mode="front_vertex")
    assert f"{flat['F_s_D']:.3f}" == stored["flat1_Fs_D"]
    assert f"{flat['F_t_D']:.3f}" == stored["flat1_Ft_D"]


def test_a1_to_a4_numerical_acceptance_gates() -> None:
    res = run_full_audit()
    a1 = res["A1_harris_matrix"]
    assert a1["max_tensor_vs_vector_err_D"] < 1e-12
    assert a1["max_inverse_roundtrip_err_D"] < 1e-12
    assert a1["max_sphere_vs_martin_err_D"] < 1e-12

    s, c, ax = a1["atchison_cooke_ex2_clean_sph_cyl_ax"]
    assert abs(s - 17.94) < 0.005
    assert abs(c - (-2.64)) < 0.005
    assert abs(ax - 66.3) < 0.05

    bt, bs = a1["harris_approx_untilted_target_Bt_Bs_D"]
    assert f"{bt:.3f}" == "-6.558"
    assert bs < bt

    # A2 thin-limit agreement with exact zero-thickness Snell factor (< 0.0015 D at tc = 0.01 mm)
    a2 = res["A2_zero_thickness_and_factorial"]
    for label, row in a2["thin_0p01mm_form_checks"].items():
        assert abs(row["err_Ft_vs_exact_zero_thick_D"]) < 0.0015, f"{label}: {row}"

    # A3 reference-surface acceptance assertions
    a3_h = res["A3_reference_surfaces"]["harris_comp_front_vertex_aim"]
    a3_u = res["A3_reference_surfaces"]["uncomp_steep_front_vertex_aim"]
    assert abs(a3_h["delta_vs_minus_gaze_plane_Ft_D"]) < 0.0005
    assert abs(a3_h["delta_vs_minus_back_plane_Ft_D"] - (-0.011927)) < 1e-4
    assert abs(a3_u["delta_vs_minus_back_plane_Ft_D"] - (-0.017796)) < 1e-4
    assert abs(a3_h["delta_vs_minus_back_plane_Ft_D"]) < 0.02
    assert abs(a3_u["delta_vs_minus_back_plane_Ft_D"]) < 0.02

    # A4 gates: Coddington, rotational covariance, untilted recovery, symmetry, GCI
    a4 = res["A4_toric_arms_and_gates"]
    assert a4["max_coddington_diff_arms_D"] < 1e-10
    assert a4["max_coddington_diff_factorial_D"] < 1e-10
    assert a4["max_coddington_diff_orth_D"] < 1e-10
    assert a4["max_coddington_diff_D"] < 1e-9
    assert a4["rotational_covariance_37deg_err_D"] < 1e-7
    assert a4["untilted_recovery_err_D"] < 1e-9
    assert a4["max_matrix_symmetry_err_D"] < 1e-7
    assert a4["non_aligned_25deg_symmetry_err_D"] < 1e-7
    assert a4["gci_toric_Ft"]["monotone"] is True
    assert a4["gci_toric_Ft"]["gci_fine_pct"] < 0.01
    assert a4["gci_toric_Fs"]["monotone"] is True
    assert a4["gci_toric_Fs"]["gci_fine_pct"] < 0.01


def test_strict_invalid_geometry_rejection_no_silent_clamping() -> None:
    d_tir = np.array([math.sin(math.radians(45.0)), 0.0, math.cos(math.radians(45.0))])
    n_hat = np.array([0.0, 0.0, -1.0])
    with pytest.raises(ValueError, match="Total internal reflection"):
        refract_snell_strict(d_tir, n_hat, 1.67, 1.0)

    R1, R2u, R2v, _, _ = make_toric_radii(-8.0, -8.0, 8.0, 0.002, 1.67)
    with pytest.raises(ValueError, match="outside spherical aperture"):
        trace_single_ray_toric(np.array([0.5, 0.0, -0.02]), np.array([0.0, 0.0, 1.0]), R1, R2u, R2v, 0.002, 1.67)

    with pytest.raises(ValueError, match="Invalid ray incidence"):
        refract_snell_strict(np.array([0.0, 0.0, -1.0]), np.array([0.0, 0.0, -1.0]), 1.0, 1.67)

    with pytest.raises(ValueError, match="Non-finite"):
        trace_toric_power_matrix(float("nan"), float("nan"), 8.0, 0.002, 1.67, 0.0)

    with pytest.raises(ValueError, match="Backward ray intersection"):
        trace_single_ray_toric(np.array([0.0, 0.0, 0.010]), np.array([0.0, 0.0, 1.0]), R1, R2u, R2v, 0.002, 1.67)

    # Low-level surface & Snell NaN rejection (W1 regression lock)
    with pytest.raises(ValueError, match="Non-finite"):
        sphere_sag_and_grad(0.001, 0.0, float("nan"))
    with pytest.raises(ValueError, match="Non-finite"):
        torus_sag_grad_hess(0.001, 0.0, float("nan"), 0.05)
    with pytest.raises(ValueError, match="Non-finite"):
        refract_snell_strict(np.array([float("nan"), 0.0, 1.0]), np.array([0.0, 0.0, -1.0]), 1.0, 1.67)


def test_off_axis_cylinder_and_reference_surface_invariance() -> None:
    tilt_rss = math.hypot(20.0, 10.0)
    bt, bs = -6.5579737477235005, -7.667735886572236
    rot0 = trace_toric_power_matrix_extrapolated(bt, bs, 8.0, 0.002, 1.67, 0.0, rear_axis_deg=45.0)
    assert abs(rot0["C_minus_D"] - (bs - bt)) < 1e-9
    assert abs(rot0["C_D"] - (bs - bt)) < 1e-9

    tr_az0 = trace_toric_power_matrix_extrapolated(bt, bs, 8.0, 0.002, 1.67, tilt_rss, tilt_azimuth_deg=0.0, rear_axis_deg=0.0)
    tr_az90 = trace_toric_power_matrix_extrapolated(bt, bs, 8.0, 0.002, 1.67, tilt_rss, tilt_azimuth_deg=90.0, rear_axis_deg=90.0)
    ref0 = reference_surface_comparison(tr_az0, 0.002, tilt_rss)
    ref90 = reference_surface_comparison(tr_az90, 0.002, tilt_rss)
    assert abs(ref0["delta_vs_minus_back_plane_Ft_D"] - ref90["delta_vs_minus_back_plane_Ft_D"]) < 1e-10


def test_coddington_matches_ray_trace_across_grid() -> None:
    """Independent Coddington vs. 3D vector-Snell check across 72 aligned thick-toric cases."""
    max_err = 0.0
    for F1 in (1.0, 8.0):
        for tc_mm in (0.5, 2.0):
            for tilt in (10.0, 20.0, 22.360679774997898):
                for form in ("torus_u", "torus_v"):
                    for aim in ("front_vertex", "rear_vertex", "fixed_exit_rear_vertex"):
                        tr = trace_toric_power_matrix_extrapolated(-6.558, -7.668, F1, tc_mm * 1e-3, 1.67, tilt, rear_form=form, aim_mode=aim)
                        cd = coddington_aligned_verification(-6.558, -7.668, F1, tc_mm * 1e-3, 1.67, tilt, rear_form=form, aim_mode=aim)
                        err = max(abs(tr["F_s_D"] - cd["F_s_codd_D"]), abs(tr["F_t_D"] - cd["F_t_codd_D"]))
                        max_err = max(max_err, err)
    assert max_err < 1e-9, f"Coddington mismatch {max_err:.2e} D"
