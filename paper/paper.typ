// Compile from the repository root: typst compile --root . --creation-timestamp 1797465600 paper/paper.typ paper/paper.pdf
#import "opto_paper.typ": opto_paper, R, doi_link, toprule, midrule, bottomrule

#let data = json("../evidence/results.json")
#let expected = json("../evidence/expected.json")
#let receipt = json("../evidence/receipt.json")
#let audit = json("../evidence/lean_audit.json")
#let harris = json("../evidence/harris_thick_audit.json")
#let hs = harris.summary
#let limits = expected.tolerances
#let frozen = expected.frozen_parameters

#let num(key) = float(R(data, key))
#let hnum(key) = float(R(hs, key))
#let pct(x) = calc.round(100 * x, digits: 4)
#let pow10(x) = $10^(#int(calc.round(calc.log(x))))$
#let sci(value) = {
  let (mantissa, exponent) = value.replace("+", "").split("e")
  $#mantissa times 10^(#int(exponent))$
}
#let signed(value) = value.replace("-", "−")

// Print the magnitude of a float with a fixed number of decimals.
#let fixed(x, digits) = {
  let unit = calc.pow(10, digits)
  let scaled = int(calc.round(calc.abs(x) * unit))
  let fraction = str(calc.rem(scaled, unit))
  str(calc.quo(scaled, unit)) + "." + "0" * (digits - fraction.len()) + fraction
}

// Original v1.0.0 / v1.1.0 receipts and Lean sources must remain intact and pass.
#assert.eq(R(data, "project"), "P05")
#assert.eq(receipt.metrics, data)
#assert(receipt.all_passed)
#assert.eq(receipt.checks.len(), 12)
#assert(receipt.checks.all(c => c.passed))

#let count_lines(path, prefix) = str(read(path).matches(regex("(?m)^" + prefix + " ")).len())
#assert.eq(count_lines("../lean/FormalGenP05StaticCertificate.lean", "theorem"), R(data, "fg_static_theorems"))
#assert.eq(count_lines("../lean/FormalGenP05StaticCertificate.lean", "#print axioms"), R(data, "fg_static_axioms_audited"))
#assert.eq(count_lines("../lean/Projects/P05StaticCert.lean", "theorem"), R(data, "fg_static_theorems"))
#assert.eq(count_lines("../lean/OptoFormalWave2/SpectacleOptics.lean", "theorem"), R(data, "wave2_spec_theorems"))
#assert.eq(count_lines("../lean/Projects/P05.lean", "theorem"), R(data, "bridge_p05_theorems"))
#assert.eq(count_lines("../lean/Projects/P05Audit.lean", "#print axioms"), R(data, "total_custom_theorems"))
#assert(audit.passed)
#assert.eq(str(audit.wave2_spec_count), R(data, "wave2_spec_theorems"))
#assert.eq(str(audit.p05_bridge_count), R(data, "bridge_p05_theorems"))
#assert.eq(str(audit.total_audited_count), R(data, "total_custom_theorems"))
#assert(audit.static_wrapper.deterministic_transform_verified)
#assert(audit.static_wrapper.certificate_sha256.starts-with(R(data, "fg_static_sha_short")))
#assert(receipt.vendor.vendor_commit.starts-with(R(data, "vendor_commit_short")))

// Original numerical gates.
#assert(num("snell_focus_comp") >= limits.snell_focus_compression_min)
#assert(num("bundle_gci_fine_pct") <= 100 * limits.snell_bundle_gci_fine_rel_max)
#assert(num("martin_thin_errC_D") <= limits.martin_thin_limit_abs_err_D_max)
#assert(num("wrap8_err_Ft_D") >= limits.high_wrap_thick_breakdown_D_min)
#assert(num("prentice_thin_err_PD") <= limits.prentice_thin_limit_abs_err_PD_max)
#assert(num("pal_gci_fine_pct") <= 100 * limits.weingarten_gci_fine_rel_max)
#assert(num("pal_mink_ratio_err_pct") <= 100 * limits.minkwitz_apex_ratio_rel_err_max)
#assert(num("pal_gci_f3_D_m") < num("pal_gci_f2_D_m") and num("pal_gci_f2_D_m") < num("pal_gci_f1_D_m"))

// New v1.2.0 thick-toric and Harris matrix gates.
#assert.eq(harris.schema, "p05.harris_thick_audit.v1")
#assert(harris.A1_harris_matrix.max_sphere_vs_martin_err_D < 1e-12)
#assert(harris.A1_harris_matrix.max_tensor_vs_vector_err_D < 1e-12)
#assert(harris.A4_toric_arms_and_gates.max_coddington_diff_arms_D < 1e-10)
#assert(harris.A4_toric_arms_and_gates.max_coddington_diff_factorial_D < 1e-10)
#assert(harris.A4_toric_arms_and_gates.max_coddington_diff_orth_D < 1e-10)
#assert(harris.A4_toric_arms_and_gates.rotational_covariance_37deg_err_D < 1e-7)
#assert(harris.A4_toric_arms_and_gates.untilted_recovery_err_D < 1e-9)
#assert.eq(R(hs, "harris_Bt_D"), R(data, "wrap8_comp_Fv_D"))
#assert.eq(R(hs, "harris_fv_Ft_D"), R(data, "wrap8_post_comp_Ft_D"))

// Closed-form cross-checks.
#let tilt = frozen.wrap_breakdown_angle_deg * 1deg
#let martin_sphere = 1 + calc.pow(calc.sin(tilt), 2) / (2 * frozen.n_high_index)
#let martin_tangential = martin_sphere * (1 + calc.pow(calc.tan(tilt), 2))
#let thick_ratio = frozen.wrap_breakdown_tc_mm / 1000 / frozen.n_high_index
#let back_power = frozen.wrap_breakdown_S_D - frozen.wrap_breakdown_base_D / (1 - thick_ratio * frozen.wrap_breakdown_base_D)
#assert.eq("-" + fixed(frozen.wrap_breakdown_S_D / martin_tangential, 3), R(data, "wrap8_comp_Fv_D"))
#assert.eq("-" + fixed(frozen.wrap_breakdown_S_D * martin_sphere * calc.pow(calc.tan(tilt), 2), 3), R(data, "wrap8_C_martin_D"))
#assert.eq("-" + fixed(back_power, 2), R(data, "wrap8_F2_D"))
#assert.eq(fixed(calc.sqrt(20 * 20 + 10 * 10), 2), R(data, "wrap8_ang_deg"))
#assert.eq(fixed(calc.acos(calc.cos(20deg) * calc.cos(10deg)) / 1deg, 2), R(data, "wrap8_orth_ang_deg"))
#assert.eq(fixed((frozen.prentice_F_od_D - frozen.prentice_F_os_D) * 100 * frozen.prentice_y_read_m, 2), R(data, "prentice_exact_PD"))
#assert.eq(fixed(2 * frozen.pal_add_D / frozen.pal_corridor_L_m, 2), R(data, "pal_mvt_floor_D_m"))
#assert.eq(fixed(1.875 * frozen.pal_add_D / frozen.pal_corridor_L_m, 2), R(data, "pal_peak_grad_D_m"))
#assert.eq(fixed(2 * 1.875 * frozen.pal_add_D / frozen.pal_corridor_L_m, 2), R(data, "pal_mink_exact_D_m"))

#show: opto_paper.with(
  title: "Formal Separation of Ordered Prescription, Lensometer Target, and As-Worn Spectacle Power",
  running_title: "Ordered Prescription, Lensometer Target, and As-Worn Spectacle Power",
  subtitle: [Oblique Thick-Toric Ray Tracing, Chief-Ray Sensitivity, Minkwitz Corridor Bounds, and Machine-Checked Thin-Lens Identities],
  authors: ("Christopher Hamilton, O.D.",),
  affiliations: ("Hamilton Eye, Brandon, Florida, USA",),
  orcid: "0009-0007-5367-8615",
  email: "christopherhamiltonresearch@gmail.com",
  date: "December 23, 2026 (v1.2.0; first released December 9, 2026)",
  doi: "10.5281/zenodo.25565159",
  concept_doi: "10.5281/zenodo.25052803",
  keywords: (
    "spectacle optics",
    "oblique astigmatism",
    "tilted thin-lens compensation",
    "thick-toric ray tracing",
    "chief-ray convention",
    "progressive addition lenses",
    "Minkwitz theorem",
    "dioptric power matrix",
  ),
  abstract: [
    Eyeglasses can verify accurately on an untilted bench focimeter (lensometer) and still blur or distort vision on the face when frame tilt is left uncompensated. To separate the clinical refraction from the flat focimeter target and the power delivered behind a tilted frame, we pair machine-checked algebraic proofs of the standard thin-lens chain with 3D non-paraxial vector-Snell ray tracing and nonlinear surface curvature checks. For a spherical lens in air, W. F. Harris's thin-lens tilt matrix reduces identically to the scalar tilted thin-lens equations (often called Martin's tilt formulas in U.S. dispensing) to #sci(R(hs, "harris_sphere_max_err_D"))~D. On a thin $-4.00$~D lens at 10°, 3D ray tracing matches the thin-lens cylinder to #sci(R(data, "martin_thin_errC_D"))~D. On an uncompensated thick $-8.00$~D sports-wrap lens (8~D front curve, 2.0~mm thickness, $n = 1.67$) tilted at #R(data, "wrap8_ang_deg")°, the traced tangential power is #R(data, "wrap8_err_Ft_D")~D stronger in minus-power magnitude than the thin-lens prediction ($-10.092$~D vs. $-9.759$~D, signed difference $-0.333$~D: #signed(R(hs, "angular_share_Ft_D"))~D from the first-order tilt factor present even at zero thickness, plus #signed(R(hs, "finite_form_share_Ft_D"))~D from finite lens form). Applying full two-meridian Harris thin-lens compensation and tracing the resulting thick toric lens reduces residual cylinder relative to matched sphere-only compensation (#signed(R(hs, "sphere_fv_C_D"))~D front vertex, #signed(R(hs, "sphere_rv_C_D"))~D rear vertex, #signed(R(hs, "sphere_fx_C_D"))~D fixed exiting gaze) to #signed(R(hs, "harris_fv_C_D"))~D, #signed(R(hs, "harris_rv_C_D"))~D, and #signed(R(hs, "harris_fx_C_D"))~D respectively. Chief-ray aim moves the tangential residual from #signed(R(hs, "harris_fv_res_Ft_D"))~D (front vertex) to #signed(R(hs, "harris_rv_res_Ft_D"))~D (rear vertex) and #signed(R(hs, "harris_fx_res_Ft_D"))~D (fixed exiting gaze ray), whereas switching the reference surface between a 27~mm vertex sphere and the back-vertex plane shifts tangential power by under 0.02~D (#signed(R(hs, "ref_vs_minus_bvp_comp_D"))~D compensated). A curvature solver also recovers Minkwitz's ratio of 2 to #R(data, "pal_mink_ratio_err_pct")% at the corridor midpoint of a model progressive lens. These numerical results are not clinical validation, which requires calibrated focimeter measurements and prospective wearer studies.
  ],
)

= Introduction

A returned pair of eyeglasses can read accurately on an untilted bench focimeter (lensometer) and still cause blur, swim, or asthenopia on the wearer's face. In routine dispensing, a refraction is measured near perpendicular to the patient's line of sight. If that prescription is mounted in a heavily tilted or wrapped frame without tilt compensation, the effective as-worn power departs from the prescription. A laboratory can modify the flat focimeter power so that the tilted lens delivers the intended prescription as worn. Confusion arises when three distinct quantities are conflated: (1) the _refraction_ (the intended as-worn correction), (2) the _untilted flat focimeter target_ (equal to the vertex-adjusted refraction when tilt is uncompensated, or modified when tilt is compensated), and (3) the _as-worn power_ actually delivered behind the tilted frame.

Classical ophthalmic optics supplies exact tools for each step. Symmetric 2×2 dioptric power matrices represent sphere, cylinder, and axis in one object @keating1981, and Thibos power vectors provide an equivalent three-component representation @thibos1997. Oblique central refraction in tilted spherocylindrical thin lenses was formalized via power matrices and wavefront tracing by #cite(<keating1993>, form: "prose"), #cite(<keating1995>, form: "prose"), #cite(<blendowske2002>, form: "prose"), and #cite(<harris2002>, form: "prose"), and extended to arbitrary sequential tilts by #cite(<harris2006>, form: "prose"). #cite(<atchison2024a>, form: "prose") and #cite(<atchison2024b>, form: "prose") applied Harris's thin-lens matrix method and its inverse to tilted intraocular lenses. Thick-lens bending, oblique astigmatism, and customized as-worn spectacle design are treated extensively by #cite(<atchison1992>, form: "prose") and #cite(<alonso2019>, form: "prose"). Alongside oblique tilt, Prentice's rule describes vertical prism imbalance in anisometropia, and Minkwitz's theorem links the corridor power gradient of a progressive addition lens (PAL) to its lateral astigmatism @minkwitz1963.

Simple thin-lens formulas remain common in clinical dispensing because they are fast, but they neglect finite thickness, surface bending, higher-order oblique terms, and ray geometry. In this study we keep machine-checked algebraic identities for the thin-lens chain (documented in Appendix A) and test where thin-lens formulas break down using 3D non-paraxial vector-Snell ray tracing through thick spherical and thick toric lenses, cross-checked against independent Coddington differential-vergence propagation. The main result of this v1.2.0 revision is a clean causal decomposition for a steep $-8.00$~D wrapped lens: after full two-meridian Harris compensation, *chief-ray selection* (front vertex versus rear vertex versus fixed exiting gaze ray) shifts the residual error far more than choosing between a 27~mm vertex sphere and the back-vertex plane.

= Thin-Lens Equations and Proof Scope

== Vertex Shift, Oblique Tilt, Prism, and Corridor Floor

For an ordered distance sphere $S_0$ measured at vertex distance $d_"ordered"$ and worn at $d_"frame"$ (vertex shift $d_v = d_"ordered" - d_"frame"$), the vertex-adjusted untilted power $S_v$, the scalar tilted thin-lens powers ($S_p$, $C_"ind"$), the vertical prism slope $P_v$, and the Minkwitz corridor floor $M_"mink"$ are:

$ S_v = S_0 / (1 - d_v S_0), quad S_p = S_v (1 + s_2 / (2 n)), quad C_"ind" = S_p t_2, $

$ Delta"SE" = (S_p + C_"ind" / 2) - S_0, quad P_v = (F_"OD" - F_"OS") y_"read", quad M_"mink" = (2 "Add") / L, $

where $n$ is the lens refractive index, $s_2 = sin^2 theta$, $t_2 = tan^2 theta$ for tilt angle $theta$, $F_"OD"$ and $F_"OS"$ are the vertical powers of the right and left lenses, $y_"read"$ is the reading drop, $"Add"$ is the PAL addition, and $L$ is the corridor length. In U.S. ophthalmic dispensing texts these scalar tilted thin-lens equations are commonly referred to as Martin's tilt formulas; in academic ophthalmic optics they appear as the spherical special case of the tilted thin-lens equations @blendowske2002 @harris2002. The Prentice prism imbalance in prism diopters ($Delta$) is $100 P_v$, and $arctan(P_v)$ is the angle of a single equivalent prism with slope $P_v$ (distinct from $arctan(F_"OD" y_"read") - arctan(F_"OS" y_"read")$).

== General Spherocylindrical Tilt Matrix (Harris)

Representing a thin lens power by the symmetric matrix $P = mat(M + J_180, J_45; J_45, M - J_180)$ or power vector $f = (M, J_180, J_45)^T$ @thibos1997, tilting by angle $phi$ about axis $theta$ (unit vector $a = (cos theta, sin theta)^T$) transforms the power in a medium of index $n_a$ (with $n_a = 1$ in air and lens index $mu = n$) as @harris2002 @atchison2024b:

$ P_"tilted" = A Q P_0 Q, quad Q = a a^T + sec phi (I - a a^T), quad A = 1 + (n_a / (2 mu)) sin^2 phi, $

with exact thin-lens inverse compensation $P_0 = A^(-1) Q^(-1) P_"tilted" Q^(-1)$ (equivalently $f_"tilted" = H f_0$ and $f_0 = H^(-1) f_"tilted"$ in power-vector form). For a spherical spectacle lens in air ($n_a = 1$, $P_0 = F_v I$), the eigenvalues of $A Q (F_v I) Q$ are $F_s = A F_v$ and $F_t = A F_v sec^2 phi = F_s + F_s tan^2 phi$, matching the scalar tilted thin-lens equations identically.

Even at zero thickness, exact Snell refraction across coincident flat-normal surfaces gives a slightly larger angular factor than the first-order $sin^2 phi$ approximation $A$:

$ A_"exact" = (sqrt(mu^2 - n_a^2 sin^2 phi) - n_a cos phi) / (mu - n_a). $

Comparing $A$ against $A_"exact"$ separates the zero-thickness angular approximation from finite thickness and surface bending.

== Scope of Machine-Checked Algebraic Proofs

All closed-form thin-lens identities in Section 2.1—dioptric power-matrix trace, determinant, and transposition invariance, the lower bound on tilt-induced cylinder, the equivalence between vertical prism tolerance and anisometropia limits, and the mean-value floor $2 abs(P'(c)) >= 2 "Add"\/L$ on corridor slope—are mechanically checked in Lean 4.12.0 using standard axioms only (zero unproven obligations). Those proofs verify algebraic properties of the thin-lens formulas on a bounded parameter domain (powers within ±12~D, tilts up to 30°); they do not derive the formulas from Snell's law or bound thick-lens errors. Complete proof-checker provenance and theorem listings are placed in Appendix A so the main text stays focused on optical physics.

= Numerical Solvers

== Spherical Ray-Trace Solver (Baseline v1.0.0/v1.1.0)

The baseline solver (`sim/p05_sandbox_worker.py`, 64-bit JAX) sends parallel ray bundles through two spherical surfaces and applies the vector form of Snell's law at each surface. For front power $F_1$, center thickness $t_c$, and index $n$, the back power is set to reproduce untilted back-vertex power $F_v$ exactly:

$ F_2 = F_v - F_1 / (1 - (t_c\/n) F_1). $

The chief ray is aimed at the front vertex at tilt $theta$, and four neighboring rays give tangential power $F_t$ and sagittal power $F_s$ measured along the exiting chief ray from its rear-surface exit point. Five spherical lenses ($-2$, $-4$, $+4$, and two $-8$~D lenses) are swept from 0° to #R(data, "wrap8_ang_deg")°.

== Thick-Toric Vector-Snell and Coddington Solver (v1.2.0)

Because inverting Harris's matrix for a spherical target produces a spherocylindrical (toric) untilted blank, v1.2.0 adds a self-contained 64-bit NumPy thick-toric solver (`sim/p05_harris_thick_audit.py`) with zero external sandbox dependencies. The front surface remains spherical with power $F_1$, while the back surface matches exact untilted principal back-vertex powers $(B_u, B_v)$ via $F_(2j) = B_j - F_1 \/ (1 - (t_c\/n) F_1)$ and radii $R_(2j) = (1 - n) \/ F_(2j)$. Both exact circular toroidal realizations—revolving the sagittal arc around the tangential center (`torus_u`) and revolving the tangential arc around the sagittal center (`torus_v`)—are implemented with Newton-Raphson surface intersection (residual below $10^(-15)$~m) and strict rejection of non-finite parameters, aperture misses, backward intersections, and total internal reflection (no silent clamping).

From an exiting bundle projected onto a transverse orthonormal basis orthogonal to the exiting chief ray, the full 2×2 local wavefront vergence matrix is extracted as $F = -U X^(-1)$ and Richardson-extrapolated from half-widths $2h$ and $h$ ($h = 0.01$~mm). Three physical chief-ray conventions are tested cleanly:
1. _Front-vertex aim_ (baseline v1.1.0): incident ray tilted by $phi$ passes through $(0, 0, 0)$.
2. _Rear-vertex aim_: incident ray tilted by $phi$ is shifted laterally so the refracted chief ray exits at the back vertex $(0, 0, t_c)$.
3. _Fixed exiting gaze ray_: reverse-traced so the exiting chief ray passes through $(0, 0, t_c)$ along the nominal gaze direction $phi$.

Holding the exiting chief ray fixed, the local vergence matrix $F_0$ is propagated in air by signed distance $s$ via $F(s) = F_0 (I - s F_0)^(-1)$ to compare four reference surfaces: the rear-surface exit point, the back-vertex plane $z = t_c$, the plane through the rear vertex normal to the gaze ray, and a 27~mm vertex sphere through the rear vertex centered along the gaze ray. Every aligned thick-toric case (including the orthogonal-angle comparators) is cross-checked against analytical Coddington differential-vergence propagation computed along the same traced chief ray and surface geometry over the exact internal path length.

== Progressive Surface Curvature Solver

The PAL curvature solver tests Minkwitz's relation on a smooth $C^2$ surface (+2.00~D addition, 14~mm corridor, 4.00~D base, $n = 1.50$), $z(x, y) = f(y) + 1/2 kappa(y) x^2$ with $f''(y) = kappa(y)$ rising along a quintic curve. The corridor is umbilical in the small-slope limit by construction; central second-order differences compute exact nonlinear first and second fundamental forms, mean curvature $H$, Gaussian curvature $K$, and surface astigmatism $A = 2 (n - 1) sqrt(H^2 - K)$, with a one-sided second-order difference at $x = 0$.

@tbl:checks summarizes all numerical verification gates across both the baseline and v1.2.0 solvers, using three-level convergence indices @celik2008.

#figure(
  table(
    columns: (1.65fr, 1.55fr, 0.95fr),
    align: left + top,
    toprule,
    table.header([*Check*], [*Result*], [*Gate*]),
    midrule,
    [Stored closed-form predictions (v1.0)],
    [Prentice #R(data, "prentice_exact_PD")~$Delta$\; peak slope #R(data, "pal_peak_grad_D_m")~D/m],
    [Error $lt.eq$ #pow10(limits.frozen_analytical_abs_err_max)],
    [Active Snell focusing (+5.00~D, 0.1~mm)],
    [RMS radius reduced by #sci(R(data, "snell_focus_comp"))],
    [At least #limits.snell_focus_compression_min],
    [Spherical bundle refinement (0.20–0.05~mm)],
    [Monotone, order #R(data, "bundle_p_obs"), GCI #R(data, "bundle_gci_fine_pct")%],
    [GCI $lt.eq$ #pct(limits.snell_bundle_gci_fine_rel_max)%],
    [Thin lens vs. tilted thin-lens cylinder],
    [Error #sci(R(data, "martin_thin_errC_D"))~D],
    [Error $lt.eq$ #limits.martin_thin_limit_abs_err_D_max~D],
    [Thin lenses vs. Prentice's rule],
    [Error #R(data, "prentice_thin_err_PD")~$Delta$],
    [Error $lt.eq$ #limits.prentice_thin_limit_abs_err_PD_max~$Delta$],
    [Steep wrap vs. thin-lens formula (v1.0)],
    [Difference #R(data, "wrap8_err_Ft_D")~D],
    [At _least_ #limits.high_wrap_thick_breakdown_D_min~D],
    [Harris tensor vs. vector & sphere reduction],
    [Tensor #sci(R(hs, "harris_tensor_max_err_D"))~D\; sphere #sci(R(hs, "harris_sphere_max_err_D"))~D],
    [Error $< 10^(-12)$~D],
    [Atchison & Cooke (2024b) Table 1 Ex. 2],
    [+#R(hs, "ac_ex2_S_D") / #signed(R(hs, "ac_ex2_C_D")) × #R(hs, "ac_ex2_axis_deg")° (assumed $n_a = 1.336$)],
    [Matches reported +17.94/−2.64×66.3°],
    [Thick-toric Snell vs. Coddington (v1.2)],
    [24 arms #sci(R(hs, "coddington_arms_max_D"))~D\; 18 fact. #sci(R(hs, "coddington_factorial_max_D"))~D\; 3 orth. #sci(R(hs, "coddington_orth_max_D"))~D\; 72 grid $1.00 times 10^(-10)$~D],
    [Error $< 10^(-9)$~D],
    [Toric bundle GCI, covariance, & untilt],
    [Order #R(hs, "toric_gci_p_obs"), GCI #R(hs, "toric_gci_Ft_pct")%\; 37° cov. #sci(R(hs, "rot_cov_37deg_D"))~D\; untilt #sci(R(hs, "untilt_recovery_D"))~D],
    [GCI $< 0.01%$, cov. $< 10^(-7)$~D],
    [Surface-grid refinement (0.4–0.1~mm)],
    [Monotone, order #R(data, "pal_p_obs"), GCI #R(data, "pal_gci_fine_pct")%],
    [GCI $lt.eq$ #pct(limits.weingarten_gci_fine_rel_max)%],
    [Minkwitz ratio at midpoint],
    [#R(data, "pal_mink_ratio_fine") (error #R(data, "pal_mink_ratio_err_pct")%)],
    [Error $lt.eq$ #pct(limits.minkwitz_apex_ratio_rel_err_max)%],
    bottomrule,
  ),
  caption: [Numerical verification gates across baseline (v1.0.0/v1.1.0) and thick-toric (v1.2.0) solvers. The wrap disagreement gate is a minimum effect size rather than an accuracy bound. All five tests in `sim/test_p05_harris_thick_audit.py` and all 12 historical checks pass.],
) <tbl:checks>

= Results

== Thin-Lens Agreement

A symmetric equiconcave lens of $-4.00$~D with thickness 0.01~mm approaches the thin limit. At 10° of tilt, 3D ray tracing gives an induced cylinder of #signed(R(data, "martin_thin_Cs_D"))~D versus #signed(R(data, "martin_thin_Cm_D"))~D from the tilted thin-lens equation (error #sci(R(data, "martin_thin_errC_D"))~D; largest meridional error #R(data, "martin_thin_max_err_D")~D). For vertical prism imbalance ($-1.00$~D OD, $-4.00$~D OS, 10~mm reading drop), Prentice's rule predicts #R(data, "prentice_exact_PD")~$Delta$, traced thin lenses give #R(data, "prentice_thin_snell_PD")~$Delta$, and realistic thick meniscus lenses (front powers 4.5 and 3.0~D, thicknesses 2.0 and 1.8~mm) give #R(data, "prentice_thick_snell_PD")~$Delta$ (+#R(data, "prentice_thick_delta_PD")~$Delta$).

== Uncompensated Wrap Disagreement and Zero-Thickness Decomposition

We compare two uncompensated $-8.00$~D lenses ($n = 1.67$): a flat 1-base form ($F_1 = +1$~D, $t_c = 1.5$~mm) and a steep 8-base sports wrap ($F_1 = +8$~D, $t_c = 2.0$~mm, back surface #signed(R(data, "wrap8_F2_D"))~D). A frame with 20° wrap and 10° pantoscopic tilt has a root-sum-square angle of #R(data, "wrap8_ang_deg")° and an exact orthogonal-rotation angle of #R(data, "wrap8_orth_ang_deg")° (@fig:wrap, @tbl:lenses).

#figure(
  image("figures/fig1_oblique_wrap.pdf", width: 100%),
  caption: [Uncompensated spherical lenses traced by 3D vector Snell against the tilted thin-lens equations (identical to Harris's matrix for spheres in air). (a) Induced cylinder versus tilt. (b) Largest meridional error versus tilt. At #R(data, "wrap8_ang_deg")°, the steep 8-base $-8.00$~D lens reaches #R(data, "wrap8_err_Ft_D")~D while the flat 1-base lens stays near 0.124~D and the $+4.00$~D 8-base lens stays near #R(data, "p4_22_max_err_D")~D.],
) <fig:wrap>

#figure(
  table(
    columns: (2.15in, 1fr, 1fr, 1fr, 1fr, 1fr),
    align: (left + top, center, center, center, center, center),
    toprule,
    table.header(
      [*Uncompensated lens*], [*Traced $F_s$*], [*Traced $F_t$*], [*Traced $C$*], [*Thin-lens $C$*], [*Largest error*],
    ),
    midrule,
    [Thin $-4.00$~D, 10°, $n = 1.50$],
    signed(R(data, "martin_thin_Fs_D")), signed(R(data, "martin_thin_Ft_D")),
    signed(R(data, "martin_thin_Cs_D")), signed(R(data, "martin_thin_Cm_D")), R(data, "martin_thin_max_err_D"),
    [Flat $-8.00$~D, 20°, $n = 1.67$],
    signed(R(data, "flat1_Fs_D")), signed(R(data, "flat1_Ft_D")),
    signed(R(data, "flat1_C_snell_D")), signed(R(data, "flat1_C_martin_D")), R(data, "flat1_max_err_D"),
    [Steep $-8.00$~D, #R(data, "wrap8_ang_deg")°, $n = 1.67$],
    signed(R(data, "wrap8_Fs_D")), signed(R(data, "wrap8_Ft_D")),
    signed(R(data, "wrap8_C_snell_D")), signed(R(data, "wrap8_C_martin_D")), R(data, "wrap8_err_Ft_D"),
    bottomrule,
  ),
  caption: [Uncompensated spherical ray-traced oblique powers (front-vertex aim) against the tilted thin-lens equations, in diopters.],
) <tbl:lenses>

At #R(data, "wrap8_ang_deg")°, the uncompensated steep $-8.00$~D lens has a signed tangential discrepancy of $-0.33337$~D relative to the tilted thin-lens prediction (published as #R(data, "wrap8_err_Ft_D")~D magnitude; #R(data, "wrap8_orth_err_Ft_D")~D at the exact orthogonal angle). Separating the exact zero-thickness Snell factor $A_"exact" = 1.046691$ from the first-order factor $A = 1.043333$ shows that #signed(R(hs, "angular_share_Ft_D"))~D of that discrepancy arises from the angular approximation even before thickness enters, leaving #signed(R(hs, "finite_form_share_Ft_D"))~D from finite lens form. When center thickness is reduced to 0.01~mm, equiconcave ($-4$~D), flat ($+1$~D), and steep ($+8$~D) lenses all converge within 0.0015~D (maximum #R(hs, "thin_8base_exact_err_D")~D for 8-base) of the exact zero-thickness Snell prediction ($-9.791$~D). Thus surface bending alone does not create the wrap breakdown; finite thickness interacting with steep front and back curves does. At 20°, the 8-base error is 0.247~D versus #R(data, "flat1_max_err_D")~D for 1-base; at #R(data, "wrap8_ang_deg")°, the $+4.00$~D 8-base lens stays near #R(data, "p4_22_max_err_D")~D, while $-4.00$ and $-2.00$~D reach 0.097 and 0.062~D. Even small formula errors do not imply small induced cylinder: at 15°, the $-4.00$ and $+4.00$~D lenses already acquire induced cylinders of $−$#R(data, "m4_15_C_snell_D")~D and $+$#R(data, "p4_15_C_snell_D")~D.

== Corridor Astigmatism <sec:corridor>

For the model PAL (+2.00~D over 14~mm), the corridor floor is $2 "Add"\/L =$ #R(data, "pal_mvt_floor_D_m")~D/m (#R(data, "pal_mvt_floor_D_mm")~D/mm). The quintic corridor reaches a midpoint slope of #R(data, "pal_peak_grad_D_m")~D/m, so Minkwitz's relation predicts a lateral astigmatism gradient of #R(data, "pal_mink_exact_D_m")~D/m (@fig:corridor).

#figure(
  image("figures/fig2_minkwitz_map.pdf", width: 100%),
  caption: [Surface astigmatism of the model PAL (+2.00~D over 14~mm). (a) Map on the 0.1~mm grid (0.5~D white contours). (b) Section at the corridor midpoint against the Minkwitz tangent (#R(data, "pal_mink_exact_D_m")~D/m) and MVT corridor floor (#R(data, "pal_mvt_floor_D_m")~D/m). (c) Midpoint lateral gradient across three grids with Richardson extrapolate.],
) <fig:corridor>

The midpoint gradient converges monotonically across the three grids (#R(data, "pal_gci_f3_D_m"), #R(data, "pal_gci_f2_D_m"), and #R(data, "pal_gci_f1_D_m")~D/m; extrapolate #R(data, "pal_gci_fext_D_m")~D/m), recovering Minkwitz's ratio of 2 to #R(data, "pal_mink_ratio_err_pct")% (#R(data, "pal_mink_ratio_fine")). At 4~mm beside the midpoint, surface astigmatism is #R(data, "pal_astig_4mm_D")~D. The map maximum (#R(data, "pal_max_astig_D")~D at $x = 8.1$~mm, falling from 4.44~D on the 0.4~mm grid) is a grid-edge value rather than a converged surface invariant. At $y = +4$~mm along the corridor, nonzero surface slope ($1 + z_y^2 > 1$) breaks exact umbilicality and produces #R(data, "pal_corridor_y4mm_nonlin_D")~D of on-corridor astigmatism, which paraxial second derivatives miss.

== Two-Meridian Harris Compensation, Chief-Ray Aim, and Reference Surfaces <sec:harris>

In v1.1.0, compensating only the tangential sphere ($F_v =$ #signed(R(data, "wrap8_comp_Fv_D"))~D) left matched residual cylinders of #signed(R(hs, "sphere_fv_C_D"))~D (front-vertex aim), #signed(R(hs, "sphere_rv_C_D"))~D (rear-vertex aim), and #signed(R(hs, "sphere_fx_C_D"))~D (fixed exiting gaze ray) because the sagittal meridian was not compensated. Inverting Harris's thin-lens tilt matrix for an as-worn target of $-8.00$~D sphere at #R(data, "wrap8_ang_deg")° ($n = 1.67$) gives an untilted spherocylindrical lens with principal powers $B_t =$ #signed(R(hs, "harris_Bt_D"))~D in the tilt plane and $B_s =$ #signed(R(hs, "harris_Bs_D"))~D perpendicular to it—equivalently #signed(R(hs, "harris_Bt_D")) / #signed(R(hs, "harris_cyl_D")) × 180° in the local tilt-plane coordinate system where 180° denotes the local sagittal tilt axis (for combined 20° wrap and 10° pantoscopic tilt, the effective tilt axis is oblique in frame coordinates, and aligning the compensating cylinder axis to that oblique tilt axis is essential).

Tracing that thick toric 8-base lens ($t_c = 2.0$~mm) exposes two sharp findings (@tbl:harris, @fig:harris). First, full two-meridian compensation eliminates most of the induced cylinder within every matched chief-ray convention, dropping it from #signed(R(hs, "sphere_fv_C_D"))~D to #signed(R(hs, "harris_fv_C_D"))~D at front-vertex aim, from #signed(R(hs, "sphere_rv_C_D"))~D to #signed(R(hs, "harris_rv_C_D"))~D at rear-vertex aim, and from #signed(R(hs, "sphere_fx_C_D"))~D to #signed(R(hs, "harris_fx_C_D"))~D along a fixed exiting gaze ray through the rear vertex. Second, *chief-ray selection moves the residual error far more than the reference surface*: re-aiming from the front vertex (where the compensated chief ray exits #R(hs, "p2_exit_x_comp_mm")~mm laterally off the back vertex, compared with #R(hs, "p2_exit_x_uncomp_mm")~mm uncompensated) to the rear vertex or fixed exiting gaze ray drops the tangential residual from #signed(R(hs, "harris_fv_res_Ft_D"))~D to #signed(R(hs, "harris_rv_res_Ft_D"))~D and #signed(R(hs, "harris_fx_res_Ft_D"))~D (and to #signed(R(hs, "harris_fxe_res_Ft_D"))~D when exact $A_"exact"$ replaces first-order $A$). The exact orthogonal tilt angle (#R(data, "wrap8_orth_ang_deg")°) reproduces the same pattern (#signed(R(hs, "orth_fv_res_Ft_D"))~D front vertex, #signed(R(hs, "orth_rv_res_Ft_D"))~D rear vertex, #signed(R(hs, "orth_fx_res_Ft_D"))~D fixed exiting gaze).

#figure(
  table(
    columns: (1.75in, 1.35in, 0.72in, 0.72in, 0.75in, 0.80in),
    align: (left + top, left + top, center, center, center, center),
    toprule,
    table.header(
      [*Compensation arm*], [*Chief-ray aim*], [*$F_s$ (D)*], [*$F_t$ (D)*], [*Cyl (D)*], [*$F_t$ res. (D)*],
    ),
    midrule,
    [Uncompensated sphere], [Front vertex (v1.1)], signed(R(data, "wrap8_Fs_D")), signed(R(data, "wrap8_Ft_D")), signed(R(data, "wrap8_C_snell_D")), [−2.092],
    [Sphere-only comp. (v1.1)], [Front vertex (v1.1)], [−6.924], signed(R(data, "wrap8_post_comp_Ft_D")), signed(R(hs, "sphere_fv_C_D")), signed(R(hs, "harris_fv_res_Ft_D")),
    [Harris toric comp. ($A$)], [Front vertex], signed(R(hs, "harris_fv_Fs_D")), signed(R(hs, "harris_fv_Ft_D")), signed(R(hs, "harris_fv_C_D")), signed(R(hs, "harris_fv_res_Ft_D")),
    [Harris toric comp. ($A$)], [Rear vertex], signed(R(hs, "harris_rv_Fs_D")), signed(R(hs, "harris_rv_Ft_D")), signed(R(hs, "harris_rv_C_D")), signed(R(hs, "harris_rv_res_Ft_D")),
    [Harris toric comp. ($A$)], [Fixed exiting gaze], signed(R(hs, "harris_fx_Fs_D")), signed(R(hs, "harris_fx_Ft_D")), signed(R(hs, "harris_fx_C_D")), signed(R(hs, "harris_fx_res_Ft_D")),
    [Harris toric comp. ($A_"exact"$)], [Fixed exiting gaze], signed(R(hs, "harris_fxe_Fs_D")), signed(R(hs, "harris_fxe_Ft_D")), signed(R(hs, "harris_fxe_C_D")), signed(R(hs, "harris_fxe_res_Ft_D")),
    bottomrule,
  ),
  caption: [3D thick-toric ray-trace results for the steep $-8.00$~D 8-base wrap lens ($t_c = 2.0$~mm, $n = 1.67$, #R(data, "wrap8_ang_deg")°) across compensation arms and chief-ray conventions. Residuals are signed relative to the $-8.00$~D spherical target. For reference, matched sphere-only cylinders at rear-vertex and fixed-exiting aims are #signed(R(hs, "sphere_rv_C_D"))~D and #signed(R(hs, "sphere_fx_C_D"))~D.],
) <tbl:harris>

#figure(
  image("figures/fig3_harris_chief_ray.pdf", width: 100%),
  caption: [Full two-meridian Harris compensation and causal decomposition at #R(data, "wrap8_ang_deg")° ($n = 1.67$, target $-8.00$~D). (a) Residual tangential power and cylinder magnitudes across compensation and chief-ray conventions; the 27~mm vertex sphere versus back-vertex plane shift stays under 0.012~D. (b) Matched base-curve by thickness factorial under front-vertex aim (solid) and fixed exiting gaze ray (dashed). At 0.01~mm thickness, all forms collapse near 0.026~D (the first-order angular approximation error).],
) <fig:harris>

Holding the front-vertex exiting chief ray fixed, a 27~mm vertex sphere centered along the gaze direction shifts tangential power by #signed(R(hs, "ref_vs_minus_bvp_comp_D"))~D relative to the tilted back-vertex plane $z = t_c$ (#signed(R(hs, "ref_vs_minus_bvp_uncomp_D"))~D uncompensated, and −0.0121~D relative to the rear exit point) and by +#R(hs, "ref_vs_minus_gaze_comp_D")~D relative to the plane tangent to the vertex sphere at the rear vertex. For rear-vertex and fixed-exiting chief rays that exit at $(0, 0, t_c)$, all four reference surfaces meet at the back vertex with zero shift.

Three additional sensitivity checks close out the toric audit. Switching between barrel and tire circular toroids (`torus_u` vs. `torus_v`) shifts $F_s$ by only #R(hs, "barrel_vs_tire_fv_dFs_D")~D at front-vertex aim and 0.000000~D at rear-vertex aim. Substituting a second spherical trace of $B_s$ instead of tracing one true toric surface biases $F_s$ by #signed(R(hs, "two_sphere_bias_Fs_D"))~D. Finally, the matched base-curve × thickness factorial (@fig:harris(b)) under front-vertex aim moves the Harris-compensated tangential residual across #signed(R(hs, "fact_fv_1base_1p5_res_Ft_D"))~D (1-base, 1.5~mm), #signed(R(hs, "fact_fv_1base_2p0_res_Ft_D"))~D (1-base, 2.0~mm), #signed(R(hs, "fact_fv_8base_1p5_res_Ft_D"))~D (8-base, 1.5~mm), and #signed(R(hs, "fact_fv_8base_2p0_res_Ft_D"))~D (8-base, 2.0~mm); along a fixed exiting gaze ray the same four lenses stay at $-0.026$, #signed(R(hs, "fact_fx_1base_2p0_res_Ft_D")), #signed(R(hs, "fact_fx_8base_1p5_res_Ft_D")), and #signed(R(hs, "fact_fx_8base_2p0_res_Ft_D"))~D.

= Scope and Limits

@tbl:scope separates what is mathematically proved, what is numerically verified, and what remains outside this study.

#figure(
  table(
    columns: (1.35in, 1fr),
    align: left + top,
    toprule,
    table.header([*Evidence layer*], [*Scope and status in this study*]),
    midrule,
    [Mathematically proved \ (Lean 4.12.0, Appendix A)],
    [Algebraic properties of the thin-lens chain: power-matrix invariants, induced-cylinder bound and 20° witness, paraxial Minkwitz quotient and corridor slope floor, vertical prism equivalence, and 4 bridges to FormalGen's static artifact. Does not derive formulas from Snell's law or prove thick-lens bounds.],
    [Numerically verified \ (JAX & NumPy float64)],
    [Baseline spherical/Prentice/PAL sweeps (v1.0.0) plus v1.2.0 thick-toric Harris matrix audit across 4 compensation arms, 3 chief-ray aims, 4 reference surfaces, barrel/tire toric forms, and independent Coddington verification (all discrepancies $< 10^(-9)$~D).],
    [Requires bench or clinical validation],
    [Calibrated digital focimeter measurements, entrance-pupil and rotated-eye off-axis ray traces, customized freeform/atoric back surfaces, wearer adaptation, and remake rates. Contains no patient data and no physical lens measurements.],
    bottomrule,
  ),
  caption: [Separation of proved algebra, numerical verification, and physical or clinical questions not validated here.],
) <tbl:scope>

*Ocular entrance pupil versus eye center of rotation.* The v1.2.0 chief-ray sweep brackets front-vertex, rear-vertex, and fixed-exiting-ray conventions in primary gaze, but does not model a complete eye. In real wear, two distinct ocular reference locations govern viewing geometry: the _ocular entrance pupil_ (the corneal image of the physical iris aperture stop, roughly 3~mm behind the corneal apex), which constrains the chief ray in primary gaze, and the _eye center of rotation_ (roughly 27~mm behind the back vertex), which defines the vertex sphere and governs rotated off-axis gaze @atchison1992 @alonso2019. Extending the trace to an explicit entrance pupil and rotated gaze is the natural next modeling step.

*Tolerances are inputs.* Prescription lens tolerances are set by ANSI Z80.1-2020 @ansiz801; no table from that standard is reproduced here. The 0.25~D and 1.50~$Delta$ markers are illustrative inputs.

*Other limits.* The PAL study tests one smooth paraxially umbilical surface. The demonstration script `demo/remake_auditor_demo.py` evaluates the closed-form thin-lens model (accepting tilts strictly below 45°, outside the proved 30° Lean domain) and is not formally verified. The v1.0.0/v1.1.0 baseline checks were not preregistered; the stale header comment in `sim/p05_sandbox_worker.py` noted in v1.1.0 is corrected in v1.2.0 without modifying any executable code or receipts.

= Conclusion and Discussion

Separating the clinical refraction, the flat focimeter target, and the delivered as-worn power removes a common source of laboratory and chairside confusion. Three practical conclusions emerge from the thick-toric v1.2.0 audit:

1. _Two-meridian thin-lens compensation removes most induced cylinder._ Replacing scalar sphere-only adjustment with W. F. Harris's spherocylindrical matrix inverse reduces residual cylinder on the steep $-8.00$~D wrap lens within matched chief-ray conventions from #signed(R(hs, "sphere_fv_C_D"))~D to #signed(R(hs, "harris_fv_C_D"))~D (front-vertex aim) and from #signed(R(hs, "sphere_fx_C_D"))~D to #signed(R(hs, "harris_fx_C_D"))~D (fixed exiting gaze ray).
2. _Chief-ray convention outweighs reference-surface choice._ Referencing to a 27~mm vertex sphere versus the tilted back-vertex plane changes tangential power by under 0.02~D (#signed(R(hs, "ref_vs_minus_bvp_comp_D"))~D compensated), whereas switching chief-ray aim from the front vertex to a fixed exiting ray through the back vertex shifts the tangential residual by over 0.20~D (#signed(R(hs, "harris_fv_res_Ft_D"))~D to #signed(R(hs, "harris_fx_res_Ft_D"))~D). Bench and simulation comparisons must therefore specify _which ray_ is traced alongside the reference surface.
3. _Finite thickness and steep bending act together._ Neither steep base curvature at vanishing thickness nor moderate thickness on a flat curve alone drives the large wrap residual; their interaction does.

The next step is a bench validation measuring thick lenses of known front/back geometry on calibrated digital focimeters both untilted and at controlled tilts, followed by an entrance-pupil and rotated-gaze ray-trace study.

= Disclosures, Availability, and Version History

*Commercial disclosures.* The author is developing separate proprietary software for batch laboratory verification, inverse lens synthesis, and remake triage. The repository also describes a paid quality-assurance pack for optical laboratories and a commercial chairside reference suite. None of those proprietary tools is included in this preprint, which tests only fixed synthetic lens forms and published thin-lens equations. The materials are not cleared medical devices, prescribing directives, or regulatory opinions.

*Availability.* Proofs, simulation code, the self-contained v1.2.0 thick-toric audit and pytest suite, demonstration script, and receipts are distributed under Apache-2.0 at #link("https://github.com/hamiltoneyeinc/p05-spectacle-remake-auditor") (Zenodo DOI #doi_link("10.5281/zenodo.25565159")\; concept DOI #doi_link("10.5281/zenodo.25052803")). Historical versions remain archived at v1.0.0 (#doi_link("10.5281/zenodo.25052804")) and v1.1.0 (#doi_link("10.5281/zenodo.25332627")).

*Reproduction.* All v1.2.0 thick-toric calculations, tests, figures (Python 3 with `numpy`, `matplotlib`, `pytest`, and Liberation Sans), and this PDF (Typst 0.15.1) regenerate offline from the repository root with zero external sandbox dependencies:

```bash
python3 sim/p05_harris_thick_audit.py
pytest -v sim/test_p05_harris_thick_audit.py
python3 paper/make_figures.py
typst compile --root . --creation-timestamp 1797465600 paper/paper.typ paper/paper.pdf
```

Rebuilding the historical Lean 4 proofs still requires an external Lean 4.12.0 + Mathlib + FormalGen (`84c9d2a5`) environment; the baseline JAX driver (`sim/run_p05_study.py`) retains its original sandbox workspace paths.

#set list(tight: true, spacing: 0.25em)
*Version history.*
- *v1.2.0 (December 23, 2026):* Adds self-contained 3D thick-toric vector-Snell and Coddington verification (`sim/p05_harris_thick_audit.py`, `sim/test_p05_harris_thick_audit.py`, `evidence/harris_thick_audit.json`, and @fig:harris); proves Harris's spherical matrix matches the scalar tilted thin-lens equations; replaces the sphere-only $-1.339$~D headline with full two-meridian Harris compensation across three chief-ray aims, four reference surfaces, barrel/tire toric forms, and a matched base × thickness factorial; decomposes the $-0.333$~D discrepancy into angular approximation and finite lens form; adopts standard academic optics naming and adds primary-verified references (Keating 1993, 1995; Blendowske 2002; Harris 2002, 2006; Atchison 1992; Atchison and Cooke 2024a, 2024b; Alonso et al. 2019); clarifies the three powers and entrance-pupil vs. rotation-center roles; moves Lean 4 / FormalGen details to Appendix A; fixes the stale docstring in `sim/p05_sandbox_worker.py` without changing executable logic. All v1.0.0 Lean files and historical receipts remain unchanged.
- *v1.1.0 (December 17, 2026):* Rule 18 style rewrite, vector figures, corrected bridge counts (4 of 11), equal-tilt form comparison, $+4.00$~D control, sphere-only cylinder disclosure, paraxial PAL scope, and commercial disclosures (#doi_link("10.5281/zenodo.25332627")).
- *v1.0.0 (December 9, 2026):* First public release (#doi_link("10.5281/zenodo.25052804")\; `evidence/receipt.json` retains pre-release PDF digest `e2a8875a...`).

#heading(level: 1, numbering: none)[Appendix A: Machine-Checked Lean 4 Proof Inventory] <app:lean>

Unmodified upstream FormalGen @marom2026 (commit `84c9d2a5`, Apache-2.0) compiles the static two-map SI composition of Section 2.1 under Lean 4.12.0. The emitted Lean artifact (`lean/FormalGenP05StaticCertificate.lean`) contains #R(data, "fg_static_theorems") theorems and audits the axioms of #R(data, "fg_static_axioms_audited") declarations, with no `sorry` and only the standard Lean axioms `propext`, `Classical.choice`, and `Quot.sound`. Those theorems cover definedness, domain preservation, nonempty domains, unit consistency, composition, and equality with a frozen reference formula over vertex shifts within ±8~mm, indices 1.45–1.76, powers within ±12~D, reading drops 4–15~mm, additions 0.75–3.5~D, corridors 8–22~mm, $s_2 <= 0.25$, and $t_2 <= 0.35$ (independent inputs; tilts up to ~30°).

Two companion modules add #R(data, "total_custom_theorems") theorems audited in `lean/Projects/P05Audit.lean` (`evidence/lean_audit.json`): #R(data, "wave2_spec_theorems") in `OptoFormalWave2` and #R(data, "bridge_p05_theorems") bridges in `Projects.P05` transferring four statements to the SHA-256-verified namespace wrapper of FormalGen's static artifact (@tbl:theorems). All Lean files remain byte-for-byte identical to v1.0.0.

#figure(
  table(
    columns: (2.65in, 1fr),
    inset: (x: 4pt, y: 2.4pt),
    align: left + top,
    toprule,
    table.header([*Lean theorem*], [*Proved statement*]),
    midrule,
    [`keating_matrix_invariants`],
    [For every sphere $S$, cylinder $C$, and axis $theta$, the matrix $P$ with entries $S + C sin^2 theta$, $S + C cos^2 theta$, and $-C sin theta cos theta$ has trace $2S + C$ and determinant $S(S + C)$.],
    [`keating_transposition_invariant`],
    [The transposed prescription $(S + C, -C, theta + pi\/2)$ gives the same matrix, entry by entry.],
    [`martin_induced_cyl_bound` \ `bridge_p05_martin_cyl_lower_bound`],
    [If $n > 0$, $s_2 >= 0$, and $t_2 >= 0$, then $abs(C_"ind") >= abs(S) t_2$. The bridge states this for the emitted cylinder, with $S = S_v$, on the encoded domain.],
    [`martin_high_wrap_witness`],
    [For $S = -8$~D, $n = 1.67$, $s_2 = 0.1169$, and $t_2 = 0.1324$, $abs(C_"ind") > 1.07$~D. The two rationals are $sin^2 20°$ and $tan^2 20°$, rounded down.],
    [`minkwitz_exact_lateral_gradient`],
    [If $A(x) = abs(2 (n - 1) f''' x)$ and $x > 0$, then $A(x)\/x = 2 abs((n - 1) f''')$ (algebraic identity for the paraxial umbilical model).],
    [`minkwitz_corridor_lower_bound` \ `bridge_p05_minkwitz_mvt_floor`],
    [Let $L > 0$ and $"Add" > 0$, and let corridor power $P$ be differentiable on $[0, L]$ with $P(L) - P(0) = "Add"$. Then some interior point $c$ satisfies $2 abs(P'(c)) >= 2 "Add"\/L$. The bridge states this for the emitted $M_"mink"$.],
    [`prentice_vertical_fusion_iff` \ `bridge_p05_vertical_prism_fusion_iff`],
    [If $y_"read" > 0$, then $abs(F_"OD" - F_"OS") y_"read" <= P_"tol"$ iff $abs(F_"OD" - F_"OS") <= P_"tol"\/y_"read"$ ($P_"tol"$ is a dimensionless slope). The bridge states this for emitted $abs(P_v)$.],
    [`bridge_p05_candidate_matches_wave2`],
    [If $y_"read" >= 0$, emitted $C_"ind"$, $M_"mink"$, and $abs(P_v)$ equal the library formulas at $S_v$, while emitted $Delta"SE"$ equals $(S_p + C_"ind"\/2) - S_0$.],
    bottomrule,
  ),
  caption: [Machine-checked spectacle-optics theorems (Lean 4.12.0, preserved unchanged from v1.0.0). Names beginning with `bridge` belong to `Projects.P05` and refer to FormalGen's static artifact; all others belong to `OptoFormalWave2`. Every proof uses standard axioms only and contains no `sorry`.],
) <tbl:theorems>

#pagebreak()
#show bibliography: set text(size: 8.9pt)
#show bibliography: set par(leading: 0.48em, spacing: 0.42em)
#bibliography("refs.yml", style: "harvard-cite-them-right", title: [References])
