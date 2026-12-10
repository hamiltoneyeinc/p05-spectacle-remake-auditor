#import "opto_paper.typ": opto_paper, R

#let data = json("../evidence/results.json")

#show: opto_paper.with(
  title: "Formal Separation of Ordered Prescription, Lensometer Target, and As-Worn Spectacle Power",
  header_title: "Ordered Prescription, Lensometer Target & As-Worn Spectacle Power",
  subtitle: "Machine-Checked Oblique Pose, Minkwitz PAL Swim, and Vertical Prism Imbalance Bounds Verified by 3D Non-Paraxial Ray Tracing and Nonlinear Surface Geometry",
  authors: ("Christopher Hamilton, O.D.",),
  affiliations: ("Hamilton Eye, Brandon, Florida, USA", "christopherhamiltonresearch@gmail.com"),
  date: "December 9, 2026",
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
    Avoidable spectacle remakes and progressive addition lens (PAL) non-adapt failures routinely arise when optical laboratories and clinics conflate three distinct physical powers: the refracted ordered prescription, the un-tilted focimeter (lensometer) verification target, and the true as-worn oblique power delivered behind a pantoscopically tilted and wrapped frame. Using unmodified upstream FormalGen (`84c9d2a5`, Lean 4.12.0 + Mathlib, zero `sorry`, standard Lean axioms only), we machine-check a 2-stage `static_maps` composition (#R(data, "fg_static_theorems") theorems, #R(data, "fg_static_axioms_audited") audited declarations) in exact SI units (`1/m`, `m`, `1`, `1/m^2`) chaining vertex compensation, Martin's oblique-tilt sphere and induced-cylinder laws, Prentice vertical prism imbalance, and the Minkwitz PAL lateral astigmatism gradient floor. Companion Lean modules (#R(data, "wave2_spec_theorems") domain theorems and #R(data, "bridge_p05_theorems") bridge theorems) prove Keating's `2×2` symmetric dioptric power-matrix trace, determinant, and plus/minus transposition invariance, Martin's induced-cylinder lower bound (with a rational $20°$-approximation witness exceeding $1.07$ D on $-8.00$ D), Prentice's exact anisometropia vertical-fusion equivalence in dimensionless Prentice prism slope, the algebraic lateral-gradient quotient identity for the paraxial umbilical PAL model, and an existential Mean-Value-Theorem *Minkwitz corridor floor* proving that *any* differentiable corridor delivering addition `"Add"` over length $L$ attains a gradient of at least $2 "Add" / L$ at some interior point $c in (0, L)$. Two independent sandboxed falsifiers verify these laws and map exactly where thin-lens and paraxial approximations fail: (1) an independent 3D float64 JAX non-paraxial vector-Snell thick-lens oblique ray tracer (active Snell focus compression #R(data, "snell_focus_comp")×; 3-level bundle convergence $p =$ #R(data, "bundle_p_obs"), GCI #R(data, "bundle_gci_fine_pct")%) confirms thin-lens Martin's cylinder to #R(data, "martin_thin_errC_D") D at $-4.00$ D / $10°$ and Prentice's $3.00 Delta$ imbalance (`OD -1 D / OS -4 D`, $10$ mm drop) to #R(data, "prentice_thin_err_PD") $Delta$ (shifting by +#R(data, "prentice_thick_delta_PD") $Delta$ on thick meniscus blanks), while revealing a crucial base-curve mechanism—on a flat 1-base $-8.00$ D lens tilted $20°$, fixed-$F_v$ thin-lens Martin's formula remains within #R(data, "flat1_max_err_D") D of 3D Snell at optical center (even while uncompensated ordered power errs by #R(data, "flat1_uncomp_Ft_shift_D") D), whereas on a realistic *8-base sports wrap* ($B = +8.00$ D, $F_2 =$ #R(data, "wrap8_F2_D") D, $t_c = 2.0$ mm, single-angle RSS tilt #R(data, "wrap8_ang_deg")°; exact orthogonal $20°$/$10°$ angle #R(data, "wrap8_orth_ang_deg")°), steep lens form causes #R(data, "wrap8_err_Ft_D") D fixed-$F_v$ forward disagreement (#R(data, "wrap8_orth_err_Ft_D") D at #R(data, "wrap8_orth_ang_deg")°), and even tracing a Martin-compensated lens ($F_v =$ #R(data, "wrap8_comp_Fv_D") D targeting $-8.00$ D tangential) leaves a #R(data, "wrap8_post_comp_res_D") D 3D Snell residual; and (2) an independent 2D nonlinear Weingarten differential-geometry solver (`dh = 0.4, 0.2, 0.1` mm, uniform $r = 2.0$, $p =$ #R(data, "pal_p_obs"), GCI #R(data, "pal_gci_fine_pct")%) on a $C^2$ quintic paraxially umbilical PAL surface (`+2.00 D` over `14 mm`, peak map astigmatism #R(data, "pal_max_astig_D") D) converges to Minkwitz's exact 2.000 gradient ratio (#R(data, "pal_mink_ratio_fine"), error #R(data, "pal_mink_ratio_err_pct")%) at the flat corridor apex while exposing #R(data, "pal_corridor_y4mm_nonlin_D") D nonlinear on-corridor metric astigmatism at $y = +4$ mm.
  ],
  epistemic_note: [
    Lean 4 proves exact algebraic, matrix, differential, and Mean-Value-Theorem bounds under the declared Keating, Martin, Prentice, and paraxial umbilical-corridor models. Sandboxed 3D vector-Snell ray tracing and 2D nonlinear Weingarten curvature solvers verify convergence and reveal exactly where thin-lens pose formulas and paraxial Hessians break down on steep wrapped lenses and finite-slope corridors. Copyrighted ANSI Z80.1-2020 tolerance tables are *never* reproduced: all tolerance cutoffs are parameterized inputs. This work is an optical-physics and bench-verification study; clinical remake reduction requires prospective focimeter bench measurements and wearer adaptation tracking.
  ],
)

= Introduction

Spectacle non-adapt remakes represent one of the largest recurring operating costs for independent optical laboratories and optometric practices. A recurring diagnostic blind spot occurs when a returned pair of eyeglasses reads accurately on an un-tilted bench focimeter (lensometer), yet produces blur, swim, or asthenopia on the patient's face. Three classical optical laws govern this gap: `2×2` symmetric dioptric power matrix algebra (Keating, 1981; Thibos, Wheeler & Horner, 1997), oblique ray astigmatism under pantoscopic tilt and faceform wrap, vertical prism imbalance under reading gaze (Prentice's rule), and Minkwitz's (1963) fundamental peripheral astigmatism gradient theorem for progressive addition lenses (PALs).

Using unmodified upstream FormalGen (Marom & Buehler, 2026) and Lean 4.12.0, we formalize the exact chain separating ordered prescription, vertex-compensated lensometer target, and as-worn oblique power alongside vertical prism and PAL corridor swim bounds, then subject every simplified formula to two non-circular sandboxed falsifiers: exact 3D non-paraxial vector-Snell ray tracing through thick meniscus lenses and exact 2D nonlinear Weingarten differential geometry on a smooth quintic PAL surface.

= Formal Verification: Matrix Invariants, Pose Bounds, and the Minkwitz Floor

== Unmodified FormalGen Static Composition (`static_maps` / `Static.lean`)

We formally verify a 2-stage SI-unit static composition (`1/m`, `m`, `1`, `1/m^2`) with unmodified upstream FormalGen (commit #R(data, "vendor_commit_short"), Apache-2.0, zero `sorry`, standard axioms `{propext, Classical.choice, Quot.sound}` only): Stage 1 maps ordered distance sphere $S_0$, binocular vertical powers $(F_"OD", F_"OS")$, reading drop $y_"read"$, tilt parameters $(s_2 = sin^2 theta, t_2 = tan^2 theta)$, PAL addition $"Add"_p$, and corridor length $L_"corr"$ through vertex compensation $S_v = S_0 / (1 - d_v S_0)$ (with vertex-shift sign $d_v = d_"ordered" - d_"frame"$ so moving a plus lens closer increases required power), Martin's as-worn tilted sphere $S_p = S_v (1 + s_2 / (2 n_"lens"))$, dimensionless Prentice vertical prism slope $P_v = (F_"OD" - F_"OS") y_"read"$ (yielding $100 P_v$ in prism diopters $Delta$; angular deviation is $arctan(P_v)$ in radians), and Minkwitz floor $M_"mink" = 2 "Add"_p / L_"corr"$. Stage 2 computes induced oblique cylinder $C_"ind" = S_p t_2$ and pose spherical-equivalent shift $Delta "SE"_"pose" = (S_p + C_"ind"/2) - S_0$. FormalGen verifies #R(data, "fg_static_theorems") theorems and #R(data, "fg_static_axioms_audited") audited declarations (`accepted = True`, artifact SHA prefix #R(data, "fg_static_sha_short")).

== Direct Lean Bridges & Domain Theorems

Companion Lean modules (#R(data, "wave2_spec_theorems") domain theorems and #R(data, "bridge_p05_theorems") bridge theorems; #R(data, "total_custom_theorems") custom theorems total) import the deterministic SHA-256-verified proof wrapper (audited in `evidence/lean_audit.json`) and prove the following non-trivial spectacle laws:

#figure(
  table(
    columns: (auto, 1fr),
    inset: 6pt,
    stroke: 0.4pt + luma(170),
    fill: (x, y) => if y == 0 { rgb("#e9eff5") } else { none },
    [*Theorem Group*], [*Exact Formal Statement (Standard Axioms Only)*],
    [Keating Matrix & Transposition Invariants], [For any spherocylindrical prescription $(S, C, theta)$, Keating's symmetric $2 times 2$ dioptric power matrix satisfies $"tr"(P) = 2S + C$, $det(P) = S(S+C)$ for all axes $theta$, and exact entrywise equality under plus/minus cylinder transposition $(S+C, -C, theta + pi/2)$.],
    [Martin Induced-Cylinder Bound & Wrap Witness], [Directly on FormalGen's composed map: $|C_"ind"| >= |S_v| t_2$, plus a rational witness at $S = -8.00$ D, $n = 1.67$, $s_2 = 1169/10000$, $t_2 = 1324/10000$ ($approx 20°$) giving $|C_"ind"| > 1.07$ D.],
    [Minkwitz Lateral Gradient & Existential MVT Floor], [Algebraic quotient identity $A_"parax"(x)/x = 2 |(n-1) f'''|$ for the paraxial umbilical model, plus an existential Mean-Value-Theorem bound: *any* differentiable corridor delivering net addition $"Add"_p$ over $L_"corr"$ attains $2 |P'(c)| >= 2 "Add"_p / L_"corr"$ at some interior point $c in (0, L_"corr")$.],
    [Prentice Vertical-Fusion Equivalence], [Directly on FormalGen's composed map: dimensionless vertical Prentice slope $|P_v|$ stays within slope threshold $P_"tol"$ *if and only if* vertical anisometropia satisfies $|F_"OD" - F_"OS"| <= P_"tol" / y_"read"$.],
  ),
  caption: [Machine-checked Lean 4.12.0 spectacle-optics theorems bridged directly to FormalGen's static composition.],
)

= Independent 3D Non-Paraxial Vector-Snell & Nonlinear Weingarten Verification

All numerical falsifiers run offline inside a network-isolated Linux `bwrap` sandbox (`--unshare-net --unshare-pid`) against frozen tolerances in `expected.json`.

== 3D Vector-Snell Thick-Lens Oblique Optics: Why Base Curve Drives Wrap Breakdown

To test Martin's thin-lens oblique equations and Prentice's rule without circularity, we trace exact 3D non-paraxial vector-Snell ray bundles in float64 JAX through finite-thickness spherical lenses with front power $F_1$, exact back-vertex-matched back power $F_2 = F_v - F_1 / (1 - (t_c / n) F_1)$, center thickness $t_c$, and refractive index $n in \{1.50, 1.67\}$. Active Snell refraction is directly gated via on-axis paraxial focusing compression of a 0.1 mm collimated beam through a $+5.00$ D lens (#R(data, "snell_focus_comp")× compression relative to unrefracted rays, gated $>= 1000×$). Three-level differential ray-bundle refinement (`h = 0.20, 0.10, 0.05` mm, uniform $r = 2.0$) confirms exact 2nd-order convergence ($p =$ #R(data, "bundle_p_obs"), fine Celik GCI #R(data, "bundle_gci_fine_pct")%, asymptotic ratio #R(data, "bundle_asym_ratio")).

In the thin equiconcave limit ($-4.00$ D, $n = 1.50$, $t_c = 0.01$ mm, $10°$ tilt), exact 3D Snell reproduces Martin's induced cylinder (#R(data, "martin_thin_Cs_D") D vs. #R(data, "martin_thin_Cm_D") D, error #R(data, "martin_thin_errC_D") D; max meridional error #R(data, "martin_thin_max_err_D") D). Similarly, for reading-level vertical prism (`OD -1.00 D`, `OS -4.00 D`, $y_"read" = 10$ mm; exact Prentice imbalance #R(data, "prentice_exact_PD") $Delta$), thin-lens 3D Snell yields #R(data, "prentice_thin_snell_PD") $Delta$ (error #R(data, "prentice_thin_err_PD") $Delta$), while realistic thick meniscus blanks (`4.5 D` / `3.0 D` base curves, `2.0 / 1.8 mm` thickness) shift imbalance to #R(data, "prentice_thick_snell_PD") $Delta$ (+#R(data, "prentice_thick_delta_PD") $Delta$).

Crucially, sweeping high-power wrapped lenses reveals a sharp lens-form distinction invisible to thin-lens formulas (Figure 1, Table 2):
1. *Flat 1-Base Meniscus (`-8.00 D`, $B = +1.00$ D, $t_c = 1.5$ mm, $20°$ wrap):* While uncompensated ordered power diverges from true as-worn tangential power by #R(data, "flat1_uncomp_Ft_shift_D") D (induced cylinder #R(data, "flat1_C_snell_D") D), thin-lens Martin's rule still tracks exact 3D Snell at optical center within #R(data, "flat1_max_err_D") D.
2. *Steep 8-Base Sports Wrap (`-8.00 D`, $B = +8.00$ D, $F_2 =$ #R(data, "wrap8_F2_D") D, $t_c = 2.0$ mm, single-angle RSS tilt #R(data, "wrap8_ang_deg")°; exact orthogonal $20°$ wrap + $10°$ panto angle #R(data, "wrap8_orth_ang_deg")°):* At fixed un-tilted $F_v = -8.00$ D, steep back curvature drives exact 3D Snell power to $F_s =$ #R(data, "wrap8_Fs_D") D, $F_t =$ #R(data, "wrap8_Ft_D") D ($C =$ #R(data, "wrap8_C_snell_D") D; #R(data, "wrap8_uncomp_Ft_shift_D") D away from ordered Rx), producing a *#R(data, "wrap8_err_Ft_D") D* fixed-$F_v$ tangential disagreement against thin-lens Martin's formula (#R(data, "wrap8_err_C_D") D cylinder difference, #R(data, "wrap8_err_SE_D") D SE difference; #R(data, "wrap8_orth_err_Ft_D") D at the exact orthogonal angle #R(data, "wrap8_orth_ang_deg")°). To test post-compensation accuracy directly, inverting Martin's tangential formula to target $F_t = -8.00$ D yields compensated $F_v =$ #R(data, "wrap8_comp_Fv_D") D, whose 3D Snell trace produces $F_t =$ #R(data, "wrap8_post_comp_Ft_D") D—still leaving a *#R(data, "wrap8_post_comp_res_D") D* post-compensation residual above 0.25 D.

#figure(
  image("fig1_p05_oblique_wrap_breakdown.png", width: 98%),
  caption: [(A) Exact 3D vector-Snell oblique induced cylinder $|C|$ versus tilt/wrap angle compared against thin-lens Martin's rule. (B) Maximum meridional error $|F_"Snell" - F_"Martin"|$: a flat 1-base $-8.00$ D lens stays within #R(data, "flat1_max_err_D") D at $20°$, whereas a realistic 8-base sports wrap exceeds $0.25$ D (#R(data, "wrap8_err_Ft_D") D at #R(data, "wrap8_ang_deg")°).],
)

#figure(
  table(
    columns: (1.8fr, auto, auto, auto, auto),
    inset: 5pt,
    stroke: 0.4pt + luma(170),
    fill: (x, y) => if y == 0 { rgb("#e9eff5") } else { none },
    [*Spectacle Lens Case*], [*3D Snell $F_s / F_t$ (D)*], [*3D Snell $C$ (D)*], [*Martin $C$ (D)*], [*Max $|Delta F|$ vs. Martin*],
    [Thin `-4.00 D` ($10°$, $n=1.50$)], [#R(data, "martin_thin_Fs_D") / #R(data, "martin_thin_Ft_D")], [#R(data, "martin_thin_Cs_D")], [#R(data, "martin_thin_Cm_D")], [#R(data, "martin_thin_max_err_D") D],
    [Flat 1-Base `-8.00 D` ($20°$, $n=1.67$)], [#R(data, "flat1_Fs_D") / #R(data, "flat1_Ft_D")], [#R(data, "flat1_C_snell_D")], [#R(data, "flat1_C_martin_D")], [#R(data, "flat1_max_err_D") D],
    [8-Base Wrap `-8.00 D` (#R(data, "wrap8_ang_deg")°, $n=1.67$)], [#R(data, "wrap8_Fs_D") / #R(data, "wrap8_Ft_D")], [#R(data, "wrap8_C_snell_D")], [#R(data, "wrap8_C_martin_D")], [*#R(data, "wrap8_err_Ft_D") D*],
  ),
  caption: [Exact 3D non-paraxial vector-Snell thick-lens oblique back-vertex powers versus thin-lens Martin's formula.],
)

== Independent 2D Nonlinear Weingarten Curvature Verification of the Minkwitz Floor

To verify Minkwitz's theorem without paraxial circularity, we constructed a $C^2$ quintic minimum-jerk *paraxially umbilical* PAL surface (`Add = +2.00 D`, $L = 14$ mm, base $B = 4.00$ D, $n = 1.50$; existential MVT corridor floor reference #R(data, "pal_mvt_floor_D_m") D/m = #R(data, "pal_mvt_floor_D_mm") D/mm; quintic midpoint power slope #R(data, "pal_peak_grad_D_m") D/m, exact Minkwitz midpoint tangent #R(data, "pal_mink_exact_D_m") D/m) and evaluated its full nonlinear first and second fundamental forms $(E, F, G; L, M, N)$ purely by 2nd-order central finite differences across three uniform $r = 2.0$ grids (`dh = 0.4, 0.2, 0.1` mm).

At the flat midpoint apex ($x = 0, y = 0$), nonlinear Weingarten lateral astigmatism gradient converges monotonically from #R(data, "pal_gci_f3_D_m") to #R(data, "pal_gci_f2_D_m") to #R(data, "pal_gci_f1_D_m") D/m (Richardson extrapolation #R(data, "pal_gci_fext_D_m") D/m; observed order $p =$ #R(data, "pal_p_obs"), fine Celik GCI #R(data, "pal_gci_fine_pct")%, asymptotic ratio #R(data, "pal_asym_ratio")), matching Minkwitz's exact $2.000$ ratio to #R(data, "pal_mink_ratio_err_pct")% (computed ratio #R(data, "pal_mink_ratio_fine")) and generating #R(data, "pal_astig_4mm_D") D of peripheral astigmatism 4 mm lateral to the corridor (peak mapped astigmatism #R(data, "pal_max_astig_D") D; Figure 2). Away from the apex ($y = +4$ mm, where surface slope $z_y != 0$), the paraxial ansatz ceases to be strictly umbilical in exact differential geometry, acquiring #R(data, "pal_corridor_y4mm_nonlin_D") D of on-corridor nonlinear metric astigmatism due to $G = 1 + z_y^2 > 1$—illustrating why freeform PAL surfacing solves the full nonlinear Weingarten tensor rather than small-slope Hessians.

#figure(
  image("fig2_p05_minkwitz_weingarten.png", width: 98%),
  caption: [(A) 2D nonlinear Weingarten surface astigmatism contours on the $C^2$ quintic paraxially umbilical PAL (`+2.00 D` over `14 mm`, `0.1 mm` grid, full color scale covering the #R(data, "pal_max_astig_D") D maximum). (B) Midpoint lateral astigmatism cross-section matching the Minkwitz midpoint tangent (#R(data, "pal_mink_exact_D_m") D/m) alongside the existential MVT floor reference (#R(data, "pal_mvt_floor_D_m") D/m). Inset: 3-grid convergence ($p =$ #R(data, "pal_p_obs"), GCI #R(data, "pal_gci_fine_pct")%).],
)

= Reproducibility, Disclosures & Limitations

This validation manuscript, the unmodified FormalGen proof artifact, all Lean 4.12.0 proofs, the sandboxed 3D Snell and 2D Weingarten solvers, and a single-order reference demo (`demo/remake_auditor_demo.py`) are archived openly under Apache-2.0. *Commercial and financial disclosures:* The author is developing separate proprietary batch laboratory verification and remake-triage software; that proprietary software is not included in this open-research preprint.

*Limitations and Non-Clinical-Validation Statement:* (1) Our 3D ray-tracing tests model centered spherical meniscus lenses along primary gaze through the optical center; real progressive and freeform atoric lenses combine off-axis eye rotation about the ocular center of rotation (~27 mm posterior to the lens) with customized aspheric back surfaces. (2) No copyrighted ANSI Z80.1-2020 table cutoffs are reproduced here; all alert thresholds (`0.25 D`, `1.50 Δ`) are parameterized inputs. (3) Laboratory deployment requires physical validation against calibrated digital focimeters and prospective tracking of clinical remake rates.

= References

#set par(hanging-indent: 1.5em, first-line-indent: 0pt)
- ANSI / The Vision Council. ANSI Z80.1-2020 (*Prescription Ophthalmic Lenses — Recommendations*). Tolerance cutoffs in this study are parameterized strictly as user inputs without reproducing copyrighted tables.
- Celik, I. B., Ghia, U., Roache, P. J., Freitas, C. J., Coleman, H., & Raad, P. E. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. *Journal of Fluids Engineering*, 130(7), 078001. `https://doi.org/10.1115/1.2960953`
- Keating, M. P. (1981). A system matrix for astigmatic optical systems: I. Introduction and dioptric power relations. *American Journal of Optometry and Physiological Optics*, 58(10), 810–819. `https://doi.org/10.1097/00006324-198110000-00006`, PMID: `7304708`.
- Marom, L., & Buehler, M. J. (2026). FormalGen: Agentic formalization and verification of physical mechanisms for compositional design. *arXiv:2611.41809*, `https://github.com/lamm-mit/FormalGen` (Apache-2.0).
- Minkwitz, G. (1963). Über den Flächenastigmatismus bei gewissen symmetrischen Asphären. *Optica Acta*, 10(3), 223–227. `https://doi.org/10.1080/713828755`.
- Thibos, L. N., Wheeler, W., & Horner, D. (1997). Power vectors: an application of Fourier analysis to the description and statistical analysis of refractive error. *Optometry and Vision Science*, 74(6), 367–375. `https://doi.org/10.1097/00006324-199706000-00019`, PMID: `9255814`.
