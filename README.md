# Formal Separation of Ordered Prescription, Lensometer Target, and As-Worn Spectacle Power

> **Status: Preprint — not yet peer reviewed.** All formal Lean 4 theorems verify mathematical properties of the stated optical/physical models (`[propext, Classical.choice, Quot.sound]` only); numerical solvers and modeled witnesses are not clinical prescribing directives or regulatory clearances.

**Author:** Christopher Hamilton, O.D. (`christopherhamiltonresearch@gmail.com`)  

## Verified Key Findings
- **Unmodified FormalGen Static Proof Artifact (`84c9d2a5`):** 34 Lean 4.12.0 theorems and 60 audited declarations (`accepted = True`, zero `sorry`, standard axioms only).
- **Direct Lean Bridges & `OptoFormalWave2.SpectacleOptics` (11 audited theorems):** Proves Keating 2x2 dioptric power-matrix trace/determinant/transposition invariance, Martin oblique-tilt cylinder lower bound (`> 1.07 D` at `-8 D, 20 deg`), Mean-Value-Theorem **Minkwitz corridor floor** (`>= 2 Add / L`), and Prentice vertical-fusion anisometropia equivalence.
- **Independent 3D Non-Paraxial Vector-Snell Thick-Lens Falsifier (`bwrap` sandbox):**
  - Active Snell refraction focusing compression `1.40e+07x`; 3-level bundle GCI `0.0012%` (`p = 2.000`).
  - Thin-lens Martin convergence at `-4 D / 10 deg`: `2.80e-05 D`; Prentice thin-lens prism (`OD -1 D / OS -4 D`, `10 mm`): `3.0095 PD` (`0.0095 PD` err; `+0.049 PD` on thick meniscus).
  - **Base-Curve Wrap Breakdown:** On a flat 1-base `-8.00 D` lens (`20 deg`), thin-lens Martin stays within `0.089 D` fixed-`F_v` disagreement at optical center (while uncompensated Rx errs by `1.466 D`), whereas on a realistic **8-base sports wrap** (`B = +8.00 D`, `F2 = -16.08 D`, `22.36 deg` single-angle RSS tilt; `22.27 deg` exact orthogonal), steep lens form produces `0.333 D` fixed-`F_v` disagreement (`0.330 D` orthogonal) and leaves a `0.264 D` residual even after tracing a Martin-compensated lens (`F_v = -6.558 D`)!
- **Independent 2D Nonlinear Weingarten PAL Solver (`0.4 -> 0.2 -> 0.1 mm`, `r = 2.0`):** Observed order `p = 2.012`, fine GCI `0.0163%`, exact apex Minkwitz ratio `2.00007` (error `0.0036%`), generating `2.137 D` peripheral astigmatism `4 mm` off the corridor.

## Notice
No copyrighted ANSI Z80.1-2020 tolerance tables are reproduced; all cutoffs are parameterized inputs.

---

## Commercial Lab QA Pack & Licensing Inquiries

- **Optical Laboratory Remake QA Pack (Available for Evaluation):** Fixed-scope synthetic job-ticket validation corpus & expected mismatch outputs separating ordered Rx, compensated lensometer verification targets, and as-worn oblique power ($2,500 30-day evaluation credited toward $7,500/yr organization license; zero patient data uploads, zero custom integrations). Also integrated into the standalone commercial O.D. chairside reference suite ($36/year). See `LICENSE-COMMERCIAL.md`.
- **Inquiries:** `christopherhamiltonresearch@gmail.com`.
