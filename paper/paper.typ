// Compile from the repository root: typst compile --root . --creation-timestamp 1797465600 paper/paper.typ paper/paper.pdf
#import "opto_paper.typ": opto_paper, R, doi_link, toprule, midrule, bottomrule

#let data = json("../evidence/results.json")
#let expected = json("../evidence/expected.json")
#let receipt = json("../evidence/receipt.json")
#let audit = json("../evidence/lean_audit.json")
#let limits = expected.tolerances
#let frozen = expected.frozen_parameters

#let num(key) = float(R(data, key))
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

// The two receipts must agree, and every stored gate must have passed.
#assert.eq(R(data, "project"), "P05")
#assert.eq(receipt.metrics, data)
#assert(receipt.all_passed)
#assert.eq(receipt.checks.len(), 12)
#assert(receipt.checks.all(c => c.passed))

// Theorem counts come from the Lean sources and must match the receipts.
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

// Each stored value must satisfy its numerical gate.
#assert(num("snell_focus_comp") >= limits.snell_focus_compression_min)
#assert(num("bundle_gci_fine_pct") <= 100 * limits.snell_bundle_gci_fine_rel_max)
#assert(num("martin_thin_errC_D") <= limits.martin_thin_limit_abs_err_D_max)
#assert(num("wrap8_err_Ft_D") >= limits.high_wrap_thick_breakdown_D_min)
#assert(num("prentice_thin_err_PD") <= limits.prentice_thin_limit_abs_err_PD_max)
#assert(num("pal_gci_fine_pct") <= 100 * limits.weingarten_gci_fine_rel_max)
#assert(num("pal_mink_ratio_err_pct") <= 100 * limits.minkwitz_apex_ratio_rel_err_max)
#assert(num("pal_gci_f3_D_m") < num("pal_gci_f2_D_m") and num("pal_gci_f2_D_m") < num("pal_gci_f1_D_m"))

// Closed-form values must reproduce the receipts.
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
  subtitle: [Machine-Checked Oblique Pose, Minkwitz PAL Swim, and Vertical Prism Imbalance Bounds Verified by 3D Non-Paraxial Ray Tracing and Nonlinear Surface Geometry],
  authors: ("Christopher Hamilton, O.D.",),
  affiliations: ("Hamilton Eye, Brandon, Florida, USA",),
  orcid: "0009-0007-5367-8615",
  email: "christopherhamiltonresearch@gmail.com",
  date: "December 17, 2026 (v1.1.0; first released December 9, 2026)",
  doi: "10.5281/zenodo.25332627",
  concept_doi: "10.5281/zenodo.25052803",
  keywords: (
    "spectacle optics",
    "progressive addition lenses",
    "Minkwitz theorem",
    "oblique astigmatism",
    "vertical prism imbalance",
    "dioptric power matrix",
    "FormalGen",
    "Lean 4",
  ),
  abstract: [
    Eyeglasses can match their order on a bench focimeter (lensometer) and still blur or distort vision on the face. One reason is that three powers are easily conflated: the ordered prescription, the untilted focimeter target, and the power delivered by a tilted, wrapped frame. We formalize this separation in Lean 4. Machine-checked proofs cover the dioptric power matrix, a lower bound on tilt-induced cylinder under Martin's formulas, the equivalence of prism and anisometropia limits under Prentice's rule, and a mean-value floor on the corridor slope of progressive lenses. Two numerical solvers then test the approximations. A vector-Snell ray trace reproduces Martin's cylinder for a thin $-4.00$~D lens to #sci(R(data, "martin_thin_errC_D"))~D. For a thick $-8.00$~D wrap lens with an 8~D front surface at #R(data, "wrap8_ang_deg")°, the tangential power differs from Martin's formula by #R(data, "wrap8_err_Ft_D")~D. Compensation with that formula still misses the tangential target by #R(data, "wrap8_post_comp_res_D")~D and leaves $-1.339$~D of induced cylinder. At the same tilt, a flatter $-8.00$~D lens differs by only about 0.124~D, so lens form matters as well as power and tilt. A curvature solver recovers Minkwitz's ratio of 2 to #R(data, "pal_mink_ratio_err_pct")% at the corridor midpoint of one model surface. The ray traces cover centered spherical lenses in primary gaze. This is not clinical validation, which requires focimeter measurements and prospective tracking of adaptation and remakes.
  ],
)

= Introduction

A returned pair of eyeglasses can read correctly on an untilted bench focimeter (lensometer) and still cause blur, swim, or asthenopia on the patient's face. Such non-adapt remakes are a recurring cost for optical laboratories and optometric practices. One source of confusion is that the same order involves three different powers: the _ordered prescription_ from the refraction, the _lensometer target_ that the untilted lens should show, and the _as-worn power_ that the eye receives behind a tilted and wrapped frame.

Classical optics describes each step. Symmetric 2×2 power matrices represent sphere, cylinder, and axis in one object @keating1981, and power vectors give an equivalent description @thibos1997. Martin's formulas approximate the sphere change and the cylinder induced by pantoscopic tilt and faceform wrap. Prentice's rule gives the vertical prism imbalance when the two eyes read through lenses of different power. Minkwitz's theorem links the power gradient along the corridor of a progressive addition lens (PAL) to the astigmatism beside it @minkwitz1963.

These formulas are simple because they neglect lens thickness, surface form, or surface slope. This paper states them as machine-checked theorems and then measures where the approximations fail. We compare the thin-lens formulas with a three-dimensional ray trace through thick lenses, and we compare Minkwitz's relation with the full nonlinear curvature of a smooth model PAL. The main result is that for one high-power lens on a steep wrap, the thin-lens formula misses the traced power by more than 0.25~D, even after the lens has been compensated with that formula.

= Formal Models

== Static Composition

The formal model is a chain of two maps in SI units. The first map starts from the ordered distance sphere $S_0$ and changes the vertex distance, tilts the lens, and computes the prism and corridor terms:

$ S_v = S_0 / (1 - d_v S_0), quad S_p = S_v (1 + s_2 / (2 n)), quad
  P_v = (F_"OD" - F_"OS") y_"read", quad M_"mink" = (2 "Add") / L. $

Here $S_v$ is the lensometer target and $S_p$ is Martin's as-worn sphere for refractive index $n$. The vertex shift is $d_v = d_"ordered" - d_"frame"$, so moving a plus lens closer to the eye raises the required power. The tilt enters through $s_2 = sin^2 theta$ and $t_2 = tan^2 theta$. $F_"OD"$ and $F_"OS"$ are the vertical powers of the two lenses, $y_"read"$ is the reading drop, $"Add"$ is the PAL addition, and $L$ is the corridor length. The second map gives the induced cylinder and the shift in spherical equivalent:

$ C_"ind" = S_p t_2, quad Delta"SE" = (S_p + C_"ind" / 2) - S_0. $

The Prentice output $P_v$ is a dimensionless slope. The imbalance in prism diopters ($Delta$) is $100 P_v$, and $arctan(P_v)$ is the angle of a single equivalent prism with slope $P_v$ (distinct from the eye-by-eye angular difference $arctan(F_"OD" y_"read") - arctan(F_"OS" y_"read")$).

FormalGen @marom2026 compiles such chains into Lean 4 proofs and audits their axioms. Unmodified upstream FormalGen (commit `84c9d2a5`, Apache-2.0) accepts this model under Lean 4.12.0. The emitted artifact contains #R(data, "fg_static_theorems") theorems and audits the axioms of #R(data, "fg_static_axioms_audited") declarations, with no `sorry` and only the standard axioms `propext`, `Classical.choice`, and `Quot.sound`. These theorems cover definedness, domain preservation, nonempty domains, unit consistency, composition, and equality with a frozen reference formula. They do not bound any clinical error.

The encoded domain covers vertex shifts within ±8~mm, indices from 1.45 to 1.76, powers within ±12~D, reading drops from 4 to 15~mm, additions from 0.75 to 3.5~D, and corridors from 8 to 22~mm. It limits $s_2$ to 0.25 and $t_2$ to 0.35, which corresponds to tilts up to 30°. Lean treats $s_2$ and $t_2$ as separate inputs and does not require that they come from the same angle.

== Proved Theorems

Two companion modules add #R(data, "total_custom_theorems") theorems. The library `OptoFormalWave2` supplies #R(data, "wave2_spec_theorems") statements about spectacle optics. The module `Projects.P05` supplies #R(data, "bridge_p05_theorems") bridges that transfer some of them to the objects that FormalGen emits. It imports the emitted artifact through a namespace wrapper whose text transformation is checked by SHA-256. @tbl:theorems lists all #R(data, "total_custom_theorems"). Their axioms are audited in `lean/Projects/P05Audit.lean`, and the result is stored in `evidence/lean_audit.json`.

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
    [If $A(x) = abs(2 (n - 1) f''' x)$ and $x > 0$, then $A(x)\/x = 2 abs((n - 1) f''')$. This is an algebraic identity for the paraxial umbilical model.],
    [`minkwitz_corridor_lower_bound` \ `bridge_p05_minkwitz_mvt_floor`],
    [Let $L > 0$ and $"Add" > 0$, and let the corridor power $P$ be differentiable on $[0, L]$ with $P(L) - P(0) = "Add"$. Then some interior point $c$ satisfies $2 abs(P'(c)) >= 2 "Add"\/L$. The bridge states this for the emitted $M_"mink"$ on the encoded domain.],
    [`prentice_vertical_fusion_iff` \ `bridge_p05_vertical_prism_fusion_iff`],
    [If $y_"read" > 0$, then $abs(F_"OD" - F_"OS") y_"read" <= P_"tol"$ if and only if $abs(F_"OD" - F_"OS") <= P_"tol"\/y_"read"$. Here $P_"tol"$ is a slope, not a value in prism diopters. The bridge states this for the emitted $abs(P_v)$.],
    [`bridge_p05_candidate_matches_wave2`],
    [If $y_"read" >= 0$, the emitted $C_"ind"$, $M_"mink"$, and $abs(P_v)$ equal the library formulas at $S_v$, while emitted $Delta"SE"$ equals $(S_p + C_"ind"\/2) - S_0$ (subtracting the ordered sphere $S_0$ rather than $S_v$).],
    bottomrule,
  ),
  caption: [Machine-checked spectacle-optics theorems (Lean 4.12.0). Names that begin with `bridge` belong to `Projects.P05` and refer to FormalGen's emitted objects. All others belong to the library and have no bridge unless one is listed beside them. Every proof uses standard axioms only and contains no `sorry`.],
) <tbl:theorems>

The corridor floor needs careful reading. It is a mean-value statement about $2 abs(P'(c))$, and it holds at some point of the corridor, not at every point. That quantity equals the lateral astigmatism gradient only under Minkwitz's relation for a paraxially umbilical corridor. Lean does not derive that relation from surface geometry. @sec:corridor tests it numerically on one surface.

= Numerical Solvers

== Ray-Trace Solver

The ray trace tests the thin-lens formulas without using them. It sends bundles of parallel rays through two spherical surfaces and applies the vector form of Snell's law at each surface, in 64-bit JAX arithmetic. Each lens has a front power $F_1$, a center thickness $t_c$, and a refractive index $n$ of 1.50 or 1.67. The back power is chosen so that the untilted back-vertex power equals $F_v$ exactly:

$ F_2 = F_v - F_1 / (1 - (t_c\/n) F_1). $

The chief ray is aimed at the front vertex at tilt $theta$. Two neighboring rays in the tilt plane and two across it give the tangential power $F_t$ and the sagittal power $F_s$, both measured along the chief ray from the point where it leaves the back surface. The induced cylinder is $C = F_t - F_s$. Martin's formulas predict $F_s = S_p$ and $F_t = S_p + C_"ind"$ with $S_v = F_v$. The sweep covers five lenses ($-2$, $-4$, $+4$, and two of $-8$~D) at nine tilts from 0° to #R(data, "wrap8_ang_deg")°.

== Surface Solver

The surface solver tests Minkwitz's relation on a smooth PAL surface with a +2.00~D addition over a 14~mm corridor, a 4.00~D base, and $n = 1.50$. The surface height is

$ z(x, y) = f(y) + 1/2 kappa(y) x^2, quad f''(y) = kappa(y), $

where $kappa$ rises from the distance to the near value along a quintic (minimum-jerk) curve. The surface is twice continuously differentiable. Its two principal curvatures agree along $x = 0$ in the small-slope limit, so the corridor is umbilical only paraxially. Minkwitz's relation is therefore built into the small-slope form of the surface. The test asks whether the full nonlinear geometry recovers it at the midpoint, and by how much the geometry departs from it elsewhere.

Central second-order differences give the first and second fundamental forms, the mean curvature $H$, and the Gaussian curvature $K$. The surface astigmatism is $A = 2 (n - 1) sqrt(H^2 - K)$. Because $A$ has a corner at $x = 0$, the lateral gradient there uses a one-sided second-order difference.

@tbl:checks lists the numerical gates for both solvers. The convergence indices follow #cite(<celik2008>, form: "prose"), with three levels and a refinement ratio of 2.

#figure(
  table(
    columns: (1.55fr, 1.45fr, 1fr),
    align: left + top,
    toprule,
    table.header([*Check*], [*Result*], [*Gate*]),
    midrule,
    [Stored closed-form predictions],
    [Prentice imbalance #R(data, "prentice_exact_PD")~$Delta$\; peak corridor slope #R(data, "pal_peak_grad_D_m")~D/m],
    [Error at most #pow10(limits.frozen_analytical_abs_err_max)],
    [Focusing of a 0.1~mm beam by a +5.00~D lens],
    [RMS radius reduced by a factor of about #sci(R(data, "snell_focus_comp"))],
    [At least #limits.snell_focus_compression_min],
    [Ray-bundle refinement \ (0.20, 0.10, and 0.05~mm)],
    [Monotone, order #R(data, "bundle_p_obs"), fine index #R(data, "bundle_gci_fine_pct")%],
    [Monotone, index at most #pct(limits.snell_bundle_gci_fine_rel_max)%],
    [Thin lens against Martin's cylinder],
    [Error #sci(R(data, "martin_thin_errC_D"))~D],
    [At most #limits.martin_thin_limit_abs_err_D_max~D],
    [Thin lenses against Prentice's rule],
    [Error #R(data, "prentice_thin_err_PD")~$Delta$],
    [At most #limits.prentice_thin_limit_abs_err_PD_max~$Delta$],
    [Thick wrap lens against Martin's formulas],
    [Difference #R(data, "wrap8_err_Ft_D")~D],
    [At _least_ #limits.high_wrap_thick_breakdown_D_min~D],
    [Surface-grid refinement \ (0.4, 0.2, and 0.1~mm)],
    [Monotone, order #R(data, "pal_p_obs"), fine index #R(data, "pal_gci_fine_pct")%],
    [Monotone, index at most #pct(limits.weingarten_gci_fine_rel_max)%],
    [Minkwitz ratio at the midpoint],
    [#R(data, "pal_mink_ratio_fine") (error #R(data, "pal_mink_ratio_err_pct")%)],
    [Error at most #pct(limits.minkwitz_apex_ratio_rel_err_max)%],
    bottomrule,
  ),
  caption: [Numerical gates and results. The bundle study uses the cylinder of the thick wrap lens, and the surface study uses the lateral gradient at the corridor midpoint. The wrap gate is a minimum effect size and not an accuracy test.],
) <tbl:checks>

The stored asymptotic ratios are #R(data, "bundle_asym_ratio") for the bundle and #R(data, "pal_asym_ratio") for the surface. With the observed order, this ratio always equals the fine value divided by the middle value, so it adds no independent evidence of convergence.

= Results

== Thin-Lens Agreement

A symmetric biconcave lens of $-4.00$~D with a thickness of 0.01~mm approaches the thin limit. At 10° of tilt, the trace gives an induced cylinder of #signed(R(data, "martin_thin_Cs_D"))~D, and Martin's formula gives #signed(R(data, "martin_thin_Cm_D"))~D. The largest error in either principal meridian is approximately #R(data, "martin_thin_max_err_D")~D (under 0.001~D).

Vertical prism behaves in the same way. For $-1.00$~D in the right eye and $-4.00$~D in the left, a 10~mm reading drop gives #R(data, "prentice_exact_PD")~$Delta$ of imbalance under Prentice's rule. Traced thin lenses give #R(data, "prentice_thin_snell_PD")~$Delta$. Realistic thick lenses, with front powers of 4.5 and 3.0~D and thicknesses of 2.0 and 1.8~mm, give #R(data, "prentice_thick_snell_PD")~$Delta$, or +#R(data, "prentice_thick_delta_PD")~$Delta$ more than the rule.

== Wrap Disagreement

We next compare two $-8.00$~D lenses of index 1.67. One is nearly flat, with a 1~D front surface and a thickness of 1.5~mm. The other represents a sports wrap, with an 8~D front surface, a thickness of 2.0~mm, and therefore a steep back surface of #signed(R(data, "wrap8_F2_D"))~D. A frame with 20° of wrap and 10° of pantoscopic tilt is represented by one combined angle. The root-sum-square estimate is #R(data, "wrap8_ang_deg")°, and the exact angle for two orthogonal rotations is #R(data, "wrap8_orth_ang_deg")°. @fig:wrap compares the traced lenses with Martin's formulas over the full range of tilts, and @tbl:lenses lists the main cases.

#figure(
  image("figures/fig1_oblique_wrap.pdf", width: 100%),
  caption: [Ray-traced lenses against Martin's thin-lens formulas. Labels give the back-vertex power and the approximate front-surface power (base). (a) Induced cylinder against tilt. Martin's curve is the same for both $-8$~D lenses because the formula ignores lens form. (b) Largest error over the two principal meridians. At #R(data, "wrap8_ang_deg")°, the steep lens reaches #R(data, "wrap8_err_Ft_D")~D, and the flat lens of the same power stays near 0.124~D. Dashed lines mark 0.25~D, an illustrative alert level in (a) and the disagreement gate in (b).],
) <fig:wrap>

If the ordered power is used without compensation, both lenses miss their order by a wide margin. The tangential power differs from $-8.00$~D by #R(data, "flat1_uncomp_Ft_shift_D")~D for the flat lens at 20° and by #R(data, "wrap8_uncomp_Ft_shift_D")~D for the steep lens at #R(data, "wrap8_ang_deg")°. Martin's formulas capture most of this shift. At 20°, they match the flat lens to approximately #R(data, "flat1_max_err_D")~D (under 0.09~D).

#figure(
  table(
    columns: (2.1in, 1fr, 1fr, 1fr, 1fr, 1fr),
    align: (left + top, center, center, center, center, center),
    toprule,
    table.header(
      [*Lens*], [*Traced $F_s$*], [*Traced $F_t$*], [*Traced $C$*], [*Martin $C$*], [*Largest error*],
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
  caption: [Ray-traced oblique powers against Martin's thin-lens formulas, in diopters. The last column is the larger of the sagittal and tangential errors at a fixed untilted power. The two $-8.00$~D rows have different tilts, so they do not isolate the effect of lens form.],
) <tbl:lenses>

The steep lens is different. At #R(data, "wrap8_ang_deg")°, the traced tangential power is #R(data, "wrap8_err_Ft_D")~D stronger than Martin's value. The cylinder differs by #R(data, "wrap8_err_C_D")~D and the spherical equivalent by #R(data, "wrap8_err_SE_D")~D. At the exact orthogonal angle, the tangential difference is still #R(data, "wrap8_orth_err_Ft_D")~D.

Compensation does not remove this error. Inverting Martin's tangential formula for a $-8.00$~D target gives an untilted power of #signed(R(data, "wrap8_comp_Fv_D"))~D. The trace of that lens gives $F_t =$ #signed(R(data, "wrap8_post_comp_Ft_D"))~D, a residual of #R(data, "wrap8_post_comp_res_D")~D. A single spherical correction also targets only one meridian. The sagittal power of the compensated lens is $-6.924$~D, which leaves $-1.339$~D of induced cylinder.

The comparison at equal tilt shows how much lens form matters. At 20°, the error is about 0.247~D for the steep lens (still below 0.25~D) and #R(data, "flat1_max_err_D")~D for the flat lens. At #R(data, "wrap8_ang_deg")°, the values are #R(data, "wrap8_err_Ft_D") and 0.124~D. The steep lens thus has nearly three times the error at both tilts. The two lenses also differ by 0.5~mm in thickness, so the ratio describes the complete lens form and not the front curve alone.

A steep front surface is not sufficient either. The $+4.00$~D lens also has an 8~D front surface, yet its error at #R(data, "wrap8_ang_deg")° is approximately #R(data, "p4_22_max_err_D")~D (under 0.05~D). The $-4.00$ and $-2.00$~D lenses reach about 0.097 and 0.062~D. Small formula errors do not mean small induced cylinder. At 15°, the $-4.00$ and $+4.00$~D lenses already acquire induced cylinder of $−$#R(data, "m4_15_C_snell_D")~D and $+$#R(data, "p4_15_C_snell_D")~D (stored as unsigned magnitudes in the receipts).

== Corridor Astigmatism <sec:corridor>

For a +2.00~D addition over 14~mm, the corridor floor is $2 "Add"\/L =$ #R(data, "pal_mvt_floor_D_m")~D/m, or #R(data, "pal_mvt_floor_D_mm")~D/mm. The quintic corridor concentrates its power change at the midpoint, where the slope is #R(data, "pal_peak_grad_D_m")~D/m. Minkwitz's relation doubles this slope and predicts a lateral gradient of #R(data, "pal_mink_exact_D_m")~D/m there, 1.875 times the floor (@fig:corridor).

#figure(
  image("figures/fig2_minkwitz_map.pdf", width: 100%),
  caption: [Surface astigmatism of the model PAL (+2.00~D over 14~mm). (a) Map on the 0.1~mm grid, with distance at the bottom and near at the top. White lines are 0.5~D contours. (b) Section at the corridor midpoint. The solver follows the Minkwitz tangent (#R(data, "pal_mink_exact_D_m")~D/m). The dotted corridor floor (#R(data, "pal_mvt_floor_D_m")~D/m) is the slope that some corridor point must reach, not a bound at the midpoint in particular. (c) Lateral gradient at the midpoint on three grids. The dashed line is the Richardson extrapolate.],
) <fig:corridor>

The computed gradient rises from #R(data, "pal_gci_f3_D_m") to #R(data, "pal_gci_f2_D_m") to #R(data, "pal_gci_f1_D_m")~D/m as the grid is refined, with an extrapolate of #R(data, "pal_gci_fext_D_m")~D/m. On the finest grid, the lateral gradient is #R(data, "pal_mink_ratio_fine") times the computed corridor slope. At 4~mm beside the midpoint, the surface astigmatism is #R(data, "pal_astig_4mm_D")~D.

The largest value on the finest map is #R(data, "pal_max_astig_D")~D. It lies at the outer edge of the computed grid, 8.1~mm from the corridor, because astigmatism keeps growing outward. The grid margin shrinks with the spacing, so this maximum falls from 4.44~D on the coarsest grid. It describes the mapped area and is not a converged property of the surface.

Away from the midpoint, the surface slope is no longer zero, and the corridor is no longer exactly umbilical. At $y = +4$~mm, the nonlinear geometry gives approximately #R(data, "pal_corridor_y4mm_nonlin_D")~D of astigmatism on the corridor itself (under 0.02~D), because $1 + z_y^2 > 1$. The effect is small here, but small-slope second derivatives miss it entirely. Freeform design should therefore use the full curvature equations.

= Scope and Limits

@tbl:scope separates what is proved, what is checked numerically, and what still needs bench or clinical validation.

#figure(
  table(
    columns: (1.35in, 1fr),
    align: left + top,
    toprule,
    table.header([*Evidence layer*], [*Scope and status in this study*]),
    midrule,
    [Mathematically proved \ (Lean 4.12.0)],
    [In `OptoFormalWave2`: power-matrix invariants, the cylinder bound and 20° witness, the quotient identity, the corridor floor, and the prism equivalence. In `Projects.P05`: #R(data, "bridge_p05_theorems") bridges to FormalGen's emitted objects. In the FormalGen artifact: definedness, domains, units, and reference equality. The proofs take Martin's, Prentice's, and Minkwitz's formulas as definitions. They do not derive them from Snell's law or surface geometry.],
    [Numerically checked \ (JAX and NumPy)],
    [Thin-lens agreement with Martin and Prentice, disagreement of #R(data, "wrap8_err_Ft_D")~D for one steep $-8.00$~D lens, the residual after compensation, and the Minkwitz ratio at the midpoint of one model surface.],
    [Requires bench or clinical validation],
    [Readings on calibrated digital focimeters, off-axis gaze, aspheric and freeform back surfaces, wearer adaptation, and remake rates. The study contains no patient data and no physical lens measurements.],
    bottomrule,
  ),
  caption: [Separation of proved mathematics, numerical checks, and physical or clinical questions that this study does not validate.],
) <tbl:scope>

*Primary gaze only.* The ray trace covers centered spherical lenses along one chief ray. Real progressive and freeform atoric lenses combine eye rotation about a center roughly 27~mm behind the lens with customized aspheric back surfaces.

*Tolerances are inputs.* Tolerances for prescription lenses are set by ANSI Z80.1-2020 @ansiz801. No table from that standard is reproduced here. The thresholds of 0.25~D and 1.50~$Delta$ are illustrative inputs that users must set themselves.

*One model surface.* The surface study covers one addition, corridor length, base power, and index. A comment in the Lean library describes the corridor floor as a limit for every smooth symmetric umbilical PAL. The theorem itself is narrower and concerns only the corridor slope.

*Compensation.* The inversion of Martin's tangential formula is a numerical step and has no Lean proof.

*Demonstration script.* The script `demo/remake_auditor_demo.py` evaluates the closed-form model for one order. It is not formally verified. It accepts tilts $0° <= theta < 45°$ (strictly below 45°), beyond the proved domain. Its recommendation to trace lenses of at least 5~D at tilts of at least 12° is a heuristic that this study did not validate.

*Gate history.* All #receipt.checks.len() recorded checks pass: ten numerical gates, the FormalGen acceptance, and the Lean audit. The receipts store each check as pass or fail without the measured value. The gates were not preregistered. A header comment in the simulation worker still names the flat lens at 20° as the disagreement case, although that lens gives only #R(data, "flat1_max_err_D")~D, so the test case appears to have changed during development. An internal adversarial review first blocked the study on five issues. They concerned the scope of the Minkwitz claim, the combined angle and the missing compensated trace, the units of the prism slope, a clipped color scale, and input checks in the demonstration script. The review approved the corrected study after a full replay.

= Conclusion and Discussion

Ordered, bench, and as-worn powers answer different questions, and a lens that passes one can fail another. The proofs make the thin-lens chain between them exact and auditable. The ray trace shows where that chain stops being accurate. Martin's formulas remain useful for flatter lenses at moderate tilt, but for a steep $-8.00$~D wrap lens their error exceeds 0.25~D just above 20°.

Two practical points follow for the lenses studied here. First, a laboratory cannot judge the thin-lens error from power and tilt alone. The base curve and the thickness are also needed, and a ray trace of the actual lens form is the safer check for high minus powers on wrapped frames. Second, for the steep $-8.00$~D lens studied here, adjusting only the spherical power via Martin's tangential formula leaves $-1.339$~D of induced cylinder (and #R(data, "wrap8_post_comp_res_D")~D of residual tangential error); compensating cylinder and axis was not traced here and requires separate verification alongside distinct ordered and focimeter targets.

For progressive lenses that follow Minkwitz's relation, the floor $2 "Add"\/L$ gives a simple lower limit on the steepest lateral gradient along the corridor. A shorter corridor or a higher addition raises it. The floor does not predict whether a patient will adapt.

The next step is a bench study. We propose measuring lenses of known form on calibrated digital focimeters, both untilted and at fixed tilts, and comparing the readings with the thin-lens and ray-traced predictions. A prospective study could then test whether separating the three powers on the order form reduces remakes.

= Disclosures and Availability

*Commercial disclosures.* The author is developing separate proprietary software for batch laboratory verification and remake triage. The repository also advertises a paid quality-assurance pack for optical laboratories and a commercial chairside reference suite. None of these products is part of this preprint. The materials are not cleared medical devices, prescribing directives, or regulatory opinions.

*Availability.* Proofs, simulation code, the demonstration script, and receipts are distributed under Apache-2.0 at #link("https://github.com/hamiltoneyeinc/p05-spectacle-remake-auditor") (Zenodo DOI #doi_link("10.5281/zenodo.25332627")\; concept DOI #doi_link("10.5281/zenodo.25052803")). FormalGen is at #link("https://github.com/lamm-mit/FormalGen"). Both solvers ran offline in a `bwrap` sandbox without network access.

*Missing build inputs.* The public tree does not contain everything needed to rebuild the proofs or replay the study. Rebuilding the proofs also requires a Lean project with Mathlib and FormalGen's `Static` module. Replaying the study also requires the FormalGen driver and its summary, the replay script, and the sandbox runner. The study driver contains absolute paths from the original workspace, and the raw solver output is not stored.

*Derived values.* Eight values in the text are not in the receipts: 0.247, 0.124, 0.097, 0.062, $-6.924$, $-1.339$, and 4.44~D, and the 8.1~mm position of the map maximum. The figure script repeats the released equations in NumPy, requires agreement with every stored numeric value, and checks these eight as well.

*Reproduction.* The figures (Python 3 with `matplotlib`, `numpy`, and the Liberation Sans font) and this document (Typst 0.15.1) can be regenerated from the repository root:

```bash
python3 paper/make_figures.py
typst compile --root . --creation-timestamp 1797465600 paper/paper.typ paper/paper.pdf
```

#set list(tight: true, spacing: 0.30em)
*Version history.* Version 1.1.0 revises the text and figures and leaves the proofs, study code, and receipts of v1.0.0 (#doi_link("10.5281/zenodo.25052804")) unchanged. It corrects the following points in the v1.0.0 text:

- Only #R(data, "bridge_p05_theorems") of the #R(data, "total_custom_theorems") companion theorems refer to FormalGen's emitted objects. The caption of the v1.0.0 theorem table described all of them as bridged.
- The flat and steep lenses were compared at different tilts. Version 1.0.0 attributed the whole difference to the base curve and did not discuss the $+4.00$~D lens with the same front power.
- The compensated lens keeps $-1.339$~D of cylinder. Version 1.0.0 reported only its tangential residual.
- The model surface satisfies Minkwitz's relation in the small-slope limit by construction. Version 1.0.0 called the surface test free of paraxial circularity.
- The gradient at the midpoint uses one-sided differences, and the map maximum depends on the grid. Version 1.0.0 stated neither.
- Version 1.0.0 called remakes one of the largest recurring costs of laboratories and practices without a source. This version makes no ranking. Martin's formulas, Prentice's rule, and the 27~mm rotation distance are standard, but v1.0.0 gave no source for them and none is added here.
- Version 1.0.0 disclosed the proprietary software but not the paid pack or the reference suite.

The preserved `evidence/receipt.json` lists a PDF digest (`e2a8875a...`) from an earlier build, which differs from the released v1.0.0 PDF (`090155b1...`). References use author-year Harvard style with clickable DOI and arXiv links. Historical PMIDs are retained as structured metadata in `paper/refs.yml`.

#show bibliography: set text(size: 8.8pt)
#show bibliography: set par(leading: 0.48em, spacing: 0.34em)
#bibliography("refs.yml", style: "harvard-cite-them-right", title: [References])
