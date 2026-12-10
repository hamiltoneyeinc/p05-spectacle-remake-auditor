"""Project P05 Study Driver: runs sandboxed 3D vector-Snell + 2D Weingarten PAL study,
generates publication figures, and builds Typst results.json."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

P05_DIR = Path("/opt/formalgen-optics/workspace/projects/p05")
EV_DIR = P05_DIR / "evidence"
PAPER_DIR = P05_DIR / "paper"
SANDBOX_SH = Path("/opt/formalgen-optics/bin/sandbox-sim.sh")


def fmt(val: float, nd: int = 3) -> str:
    return f"{val:.{nd}f}"


def fmt_sci(val: float, nd: int = 2) -> str:
    return f"{val:.{nd}e}"


def run_sandbox() -> dict:
    EV_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(SANDBOX_SH),
        "p05-study",
        str(P05_DIR),
        str(EV_DIR),
        "--",
        "/opt/formalgen-optics/.venv/bin/python",
        "/in/p05_sandbox_worker.py",
        "/out/sandbox_raw.json",
    ]
    subprocess.run(cmd, check=True)
    return json.loads((EV_DIR / "sandbox_raw.json").read_text(encoding="utf-8"))


def make_figures(raw: dict) -> None:
    PAPER_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.labelsize": 9,
        "legend.fontsize": 8,
        "figure.dpi": 220,
    })

    # Figure 1: Oblique Induced Cylinder & Thin-Lens Martin Breakdown on 1-Base vs 8-Base Sports Wrap
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.1))
    sw = raw["oblique_sweeps"]
    angs = [r["tilt_deg"] for r in sw["m8_8base_hi167"]]

    ax1.plot(angs, [abs(r["C_snell_D"]) for r in sw["m8_8base_hi167"]], "o-", color="#b2182b", linewidth=1.8, markersize=4.5, label="-8.0 D 8-Base (n=1.67, 3D Snell)")
    ax1.plot(angs, [abs(r["C_snell_D"]) for r in sw["m8_1base_hi167"]], "s--", color="#2b5c8f", linewidth=1.5, markersize=4.2, label="-8.0 D 1-Base (n=1.67, 3D Snell)")
    ax1.plot(angs, [abs(r["C_martin_D"]) for r in sw["m8_8base_hi167"]], ":", color="#333333", linewidth=1.5, label="-8.0 D Thin-Lens Martin Rule")
    ax1.plot(angs, [abs(r["C_snell_D"]) for r in sw["m4_cr39"]], "^-", color="#1b9e77", linewidth=1.4, markersize=4, label="-4.0 D 3-Base CR-39 (3D Snell)")
    ax1.axhline(0.25, color="#777777", linestyle="-.", linewidth=1.0, label="0.25 D Reference Alert")
    ax1.set_xlabel("Combined Frame Tilt / Wrap Angle (deg)")
    ax1.set_ylabel("Induced Oblique Cylinder |C| (D)")
    ax1.set_title("(A) As-Worn Oblique Astigmatism vs. Frame Tilt")
    ax1.grid(alpha=0.3)
    ax1.legend(loc="upper left", frameon=True, fontsize=7.5)

    # Panel B: Thin-lens Martin's error vs exact 3D thick-lens Snell (|Ft_snell - Ft_martin|)
    ax2.plot(angs, [r["max_meridional_err_D"] for r in sw["m8_8base_hi167"]], "o-", color="#b2182b", linewidth=1.8, markersize=4.5, label="-8.0 D 8-Base Sports Wrap (tc=2.0 mm)")
    ax2.plot(angs, [r["max_meridional_err_D"] for r in sw["m8_1base_hi167"]], "s-", color="#2b5c8f", linewidth=1.6, markersize=4.2, label="-8.0 D Flat 1-Base (tc=1.5 mm)")
    ax2.plot(angs, [r["max_meridional_err_D"] for r in sw["p4_cr39"]], "d-", color="#d95f02", linewidth=1.4, markersize=4.2, label="+4.0 D 8-Base CR-39 (tc=4.2 mm)")
    ax2.plot(angs, [r["max_meridional_err_D"] for r in sw["m4_cr39"]], "^-", color="#1b9e77", linewidth=1.4, markersize=4.0, label="-4.0 D 3-Base CR-39 (tc=1.8 mm)")
    ax2.axhline(0.25, color="#b2182b", linestyle="--", linewidth=1.1, label="0.25 D Breakdown Threshold")
    ax2.set_xlabel("Combined Frame Tilt / Wrap Angle (deg)")
    ax2.set_ylabel("Max Meridional Error |F_Snell - F_Martin| (D)")
    ax2.set_title("(B) Where Thin-Lens Martin's Formula Breaks Down")
    ax2.grid(alpha=0.3)
    ax2.legend(loc="upper left", frameon=True, fontsize=7.5)

    fig.tight_layout()
    fig.savefig(PAPER_DIR / "fig1_p05_oblique_wrap_breakdown.png", bbox_inches="tight")
    plt.close(fig)

    # Figure 2: 2D Nonlinear Weingarten PAL Astigmatism Map & 3-Grid Minkwitz Convergence
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.1))
    wf = raw["weingarten_pal"]["grid_0p1mm"]
    xm = np.array(wf["x_mm_grid"])
    ym = np.array(wf["y_mm_grid"])
    Amap = np.array(wf["A_map_D"]).T  # shape (ny, nx)
    amax = float(np.max(Amap))
    top_lvl = float(np.ceil(amax * 2.0) / 2.0)
    cf = ax1.contourf(xm, ym, Amap, levels=np.linspace(0.0, top_lvl, int(round(top_lvl * 4)) + 1), cmap="viridis")
    cs = ax1.contour(xm, ym, Amap, levels=[0.5, 1.0, 2.0, 3.0, 4.0], colors="white", linewidths=0.8)
    ax1.clabel(cs, fmt="%.1f D", fontsize=7.5)
    ax1.axvline(0.0, color="#ffdd55", linestyle="--", linewidth=1.0, label="Paraxially umbilical corridor (x=0)")
    cbar = fig.colorbar(cf, ax=ax1, shrink=0.92)
    cbar.set_label(f"Nonlinear Surface Astigmatism (D, max {amax:.2f} D)")
    ax1.set_xlabel("Lateral Position x (mm)")
    ax1.set_ylabel("Corridor Position y (mm, Distance → Near)")
    ax1.set_title("(A) Quintic PAL Nonlinear Weingarten Astigmatism (+2 D / 14 mm)")
    ax1.legend(loc="lower right", frameon=True, fontsize=7.5)

    # Panel B: Cross-section at y = 0 (apex) vs Minkwitz midpoint tangent + MVT floor reference + 3-grid GCI inset
    iy0 = int(np.argmin(np.abs(ym)))
    ax2.plot(xm, Amap[iy0, :], "-", color="#2b5c8f", linewidth=2.0, label="Nonlinear Weingarten A(x, y=0)")
    peak_mink = raw["analytical"]["pal_minkwitz_peak_astig_grad_D_m"]
    ax2.plot(xm, peak_mink * np.abs(xm) * 1e-3, "--", color="#d95f02", linewidth=1.4, label=f"Minkwitz midpoint tangent ({peak_mink/1e3:.3f} D/mm)")
    mvt_floor = raw["analytical"]["pal_mvt_floor_astig_grad_D_m"]
    ax2.plot(xm, mvt_floor * np.abs(xm) * 1e-3, ":", color="#1b9e77", linewidth=1.4, label=f"MVT floor reference 2Add/L ({mvt_floor/1e3:.3f} D/mm)")
    ax2.set_xlabel("Lateral Distance from Corridor x (mm)")
    ax2.set_ylabel("Surface Astigmatism (D)")
    ax2.set_title("(B) Midpoint Cross-Section, Minkwitz Tangent & MVT Reference")
    ax2.set_xlim(-6.0, 6.0)
    ax2.set_ylim(0.0, 3.6)
    ax2.grid(alpha=0.3)
    ax2.legend(loc="upper center", frameon=True, fontsize=7.5)

    gci = raw["weingarten_pal"]["gci_apex_grad"]
    inset = ax2.inset_axes([0.33, 0.14, 0.34, 0.34])
    hs = np.array([0.4, 0.2, 0.1, 0.0])
    gs = np.array([gci["f3_coarse"], gci["f2_mid"], gci["f1_fine"], gci["f_extrapolated"]])
    inset.plot(hs[:3] ** 2, gs[:3], "o-", color="#2b5c8f", markersize=4, linewidth=1.2)
    inset.plot([0.0], [gs[3]], "*", color="#b2182b", markersize=7)
    inset.set_title(f"GCI={gci['gci_fine_rel']*100:.3f}%, p={gci['p_observed']:.2f}", fontsize=7)
    inset.set_xlabel("Δh² (mm²)", fontsize=6.5)
    inset.set_ylabel("∂A/∂x (D/m)", fontsize=6.5)
    inset.tick_params(labelsize=6)
    inset.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(PAPER_DIR / "fig2_p05_minkwitz_weingarten.png", bbox_inches="tight")
    plt.close(fig)


def build_results_json(raw: dict) -> dict:
    fg_s = json.loads((P05_DIR / "formalgen_static/driver_summary.json").read_text(encoding="utf-8"))
    la = json.loads((EV_DIR / "lean_audit.json").read_text(encoding="utf-8"))

    bgci = raw["snell_bundle_gci"]
    mt = raw["martin_thin_limit"]
    wt = raw["high_wrap_thick_breakdown"]
    wo = raw["high_wrap_orth_angle_check"]
    wpc = raw["high_wrap_post_martin_comp"]
    f1 = raw["flat_1base_comparator"]
    pr = raw["prentice_prism"]
    wp = raw["weingarten_pal"]
    wg = wp["gci_apex_grad"]
    wf = wp["grid_0p1mm"]
    sw = raw["oblique_sweeps"]

    results = {
        "project": "P05",
        "vendor_commit_short": fg_s["vendor_commit"][:8],
        "fg_static_theorems": str(fg_s["num_theorems"]),
        "fg_static_axioms_audited": str(fg_s["num_axioms_audited"]),
        "fg_static_sha_short": fg_s["certificate_sha256"][:12],
        "wave2_spec_theorems": str(la["wave2_spec_count"]),
        "bridge_p05_theorems": str(la["p05_bridge_count"]),
        "total_custom_theorems": str(la["total_audited_count"]),
        # Snell refraction & bundle GCI
        "snell_focus_comp": fmt_sci(raw["snell_refraction_gate"]["focus_compression_ratio"], 2),
        "bundle_p_obs": fmt(bgci["p_observed"], 3),
        "bundle_gci_fine_pct": fmt(bgci["gci_fine_rel"] * 100.0, 4),
        "bundle_asym_ratio": fmt(bgci["asymptotic_ratio"], 5),
        # Thin-lens Martin convergence (-4 D, 10 deg)
        "martin_thin_Fs_D": fmt(mt["F_s_snell_D"], 3),
        "martin_thin_Ft_D": fmt(mt["F_t_snell_D"], 3),
        "martin_thin_Cs_D": fmt(mt["C_snell_D"], 5),
        "martin_thin_Cm_D": fmt(mt["C_martin_D"], 5),
        "martin_thin_errC_D": fmt_sci(abs(mt["err_C_D"]), 2),
        "martin_thin_max_err_D": fmt(mt["max_meridional_err_D"], 4),
        # Flat 1-base vs 8-base sports wrap breakdown (-8 D)
        "flat1_Fs_D": fmt(f1["F_s_snell_D"], 3),
        "flat1_Ft_D": fmt(f1["F_t_snell_D"], 3),
        "flat1_C_snell_D": fmt(f1["C_snell_D"], 3),
        "flat1_C_martin_D": fmt(f1["C_martin_D"], 3),
        "flat1_max_err_D": fmt(f1["max_meridional_err_D"], 3),
        "flat1_uncomp_Ft_shift_D": fmt(abs(f1["F_t_snell_D"] - f1["F_v_D"]), 3),
        "wrap8_ang_deg": fmt(wt["tilt_deg"], 2),
        "wrap8_F2_D": fmt(wt["F_2_D"], 2),
        "wrap8_Fs_D": fmt(wt["F_s_snell_D"], 3),
        "wrap8_Ft_D": fmt(wt["F_t_snell_D"], 3),
        "wrap8_C_snell_D": fmt(wt["C_snell_D"], 3),
        "wrap8_C_martin_D": fmt(wt["C_martin_D"], 3),
        "wrap8_err_Ft_D": fmt(abs(wt["err_Ft_D"]), 3),
        "wrap8_err_C_D": fmt(abs(wt["err_C_D"]), 3),
        "wrap8_err_SE_D": fmt(abs(wt["err_SE_D"]), 3),
        "wrap8_uncomp_Ft_shift_D": fmt(abs(wt["F_t_snell_D"] - wt["F_v_D"]), 3),
        "wrap8_orth_ang_deg": fmt(wo["tilt_deg"], 2),
        "wrap8_orth_err_Ft_D": fmt(abs(wo["err_Ft_D"]), 3),
        "wrap8_comp_Fv_D": fmt(wpc["F_v_D"], 3),
        "wrap8_post_comp_Ft_D": fmt(wpc["F_t_snell_D"], 3),
        "wrap8_post_comp_res_D": fmt(wpc["post_comp_Ft_residual_D"], 3),
        "pal_max_astig_D": fmt(wf["max_astig_map_D"], 2),
        # Other sweep highlights at 15 deg
        "m4_15_C_snell_D": fmt(abs(sw["m4_cr39"][5]["C_snell_D"]), 3),
        "p4_15_C_snell_D": fmt(abs(sw["p4_cr39"][5]["C_snell_D"]), 3),
        "p4_22_max_err_D": fmt(sw["p4_cr39"][-1]["max_meridional_err_D"], 3),
        # Prentice prism
        "prentice_exact_PD": fmt(pr["exact_thin_PD"], 2),
        "prentice_thin_snell_PD": fmt(pr["snell_thin_imbalance_PD"], 4),
        "prentice_thin_err_PD": fmt(pr["snell_thin_abs_err_PD"], 4),
        "prentice_thick_snell_PD": fmt(pr["snell_thick_imbalance_PD"], 3),
        "prentice_thick_delta_PD": fmt(pr["thick_vs_prentice_delta_PD"], 3),
        # Nonlinear 2D Weingarten PAL Minkwitz
        "pal_mvt_floor_D_m": fmt(raw["analytical"]["pal_mvt_floor_astig_grad_D_m"], 2),
        "pal_mvt_floor_D_mm": fmt(raw["analytical"]["pal_mvt_floor_astig_grad_D_m"] * 1e-3, 3),
        "pal_peak_grad_D_m": fmt(raw["analytical"]["pal_quintic_peak_grad_D_m"], 2),
        "pal_mink_exact_D_m": fmt(raw["analytical"]["pal_minkwitz_peak_astig_grad_D_m"], 2),
        "pal_gci_f3_D_m": fmt(wg["f3_coarse"], 2),
        "pal_gci_f2_D_m": fmt(wg["f2_mid"], 2),
        "pal_gci_f1_D_m": fmt(wg["f1_fine"], 2),
        "pal_gci_fext_D_m": fmt(wg["f_extrapolated"], 2),
        "pal_p_obs": fmt(wg["p_observed"], 3),
        "pal_gci_fine_pct": fmt(wg["gci_fine_rel"] * 100.0, 4),
        "pal_asym_ratio": fmt(wg["asymptotic_ratio"], 5),
        "pal_mink_ratio_fine": fmt(wf["minkwitz_ratio_apex"], 5),
        "pal_mink_ratio_err_pct": fmt(wp["minkwitz_ratio_rel_err"] * 100.0, 4),
        "pal_astig_4mm_D": fmt(wf["A_at_x4mm_y0_D"], 3),
        "pal_corridor_y4mm_nonlin_D": fmt(wf["A_on_corridor_y4mm_nonlinear_D"], 4),
    }
    (EV_DIR / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return results


def main() -> None:
    raw = run_sandbox()
    assert raw["all_checks_passed"] is True, raw["checks"]
    make_figures(raw)
    res = build_results_json(raw)
    print(json.dumps({"status": "P05_STUDY_COMPLETE", "wrap8_err_Ft_D": res["wrap8_err_Ft_D"], "pal_ratio": res["pal_mink_ratio_fine"]}, indent=2))


if __name__ == "__main__":
    main()
