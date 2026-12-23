# Formal Separation of Ordered Prescription, Lensometer Target, and As-Worn Spectacle Power

> **Status: Preprint — not yet peer reviewed.** All formal Lean 4 theorems verify mathematical properties of the stated thin-lens optical models (`[propext, Classical.choice, Quot.sound]` only); numerical solvers and modeled witnesses are not clinical prescribing directives or regulatory clearances.

**Author:** Christopher Hamilton, O.D. (ORCID [0009-0007-5367-8615](https://orcid.org/0009-0007-5367-8615); `christopherhamiltonresearch@gmail.com`)

[Paper (PDF)](paper/paper.pdf) · [Typst source](paper/paper.typ) · [Thick-toric audit](sim/p05_harris_thick_audit.py) · [Pytest suite](sim/test_p05_harris_thick_audit.py) · [Harris receipts](evidence/harris_thick_audit.json) · [Figure script](paper/make_figures.py) · [Baseline results](evidence/results.json) · [Lean proofs](lean/) · [License](LICENSE)

- **Preprint PDF (11 pages, v1.2.0):** [`paper/paper.pdf`](paper/paper.pdf) (SHA-256 `ae1dfadfdfa394e2d11bbdf78bcf08c520f1b6ff3f0cfe76e67f2f4affd1d74f`)
- **Zenodo DOI (`v1.2.0`):** [`10.5281/zenodo.25565159`](https://doi.org/10.5281/zenodo.25565159) (evergreen concept DOI: [`10.5281/zenodo.25052803`](https://doi.org/10.5281/zenodo.25052803); prior versions: `v1.1.0` [`10.5281/zenodo.25332627`](https://doi.org/10.5281/zenodo.25332627), `v1.0.0` [`10.5281/zenodo.25052804`](https://doi.org/10.5281/zenodo.25052804))

## Abstract
Eyeglasses can verify accurately on an untilted bench focimeter (lensometer) and still blur or distort vision on the face when frame tilt is left uncompensated. To separate the clinical refraction from the flat focimeter target and the power delivered behind a tilted frame, we pair machine-checked algebraic proofs of the standard thin-lens chain with 3D non-paraxial vector-Snell ray tracing and nonlinear surface curvature checks. For a spherical lens in air, W. F. Harris's thin-lens tilt matrix reduces identically to the scalar tilted thin-lens equations (often called Martin's tilt formulas in U.S. dispensing) to `1.78 × 10^-15 D`. On a thin `-4.00 D` lens at `10°`, 3D ray tracing matches the thin-lens cylinder to `2.80 × 10^-5 D`. On an uncompensated thick `-8.00 D` sports-wrap lens (`8 D` front curve, `2.0 mm` thickness, `n = 1.67`) tilted at `22.36°`, the traced tangential power is `0.333 D` stronger in minus-power magnitude than the thin-lens prediction (`-10.092 D` vs. `-9.759 D`, signed difference `-0.333 D`: `-0.031 D` from the first-order tilt factor present even at zero thickness, plus `-0.302 D` from finite lens form). Applying full two-meridian Harris thin-lens compensation and tracing the resulting thick toric lens reduces residual cylinder relative to matched sphere-only compensation (`-1.339 D` front vertex, `-1.214 D` rear vertex, `-1.184 D` fixed exiting gaze) to `-0.173 D`, `-0.051 D`, and `-0.022 D` respectively. Chief-ray aim moves the tangential residual from `-0.264 D` (front vertex) to `-0.099 D` (rear vertex) and `-0.061 D` (fixed exiting gaze ray), whereas switching the reference surface between a `27 mm` vertex sphere and the back-vertex plane shifts tangential power by under `0.02 D` (`-0.0119 D` compensated). A curvature solver also recovers Minkwitz's ratio of `2` to `0.0036%` at the corridor midpoint of a model progressive lens. These numerical results are not clinical validation, which requires calibrated focimeter measurements and prospective wearer studies.

## Verified Key Findings
- **Two-Meridian Harris Compensation & Chief-Ray Sensitivity (`sim/p05_harris_thick_audit.py`, `v1.2.0`):**
  - Harris's thin-lens tilt matrix matches the scalar tilted thin-lens equations for spheres in air to `1.78e-15 D`, matches its 2×2 tensor form to `7.11e-15 D`, and reproduces Atchison & Cooke (2024b) Table 1 Example 2 (`+17.94 / -2.64 × 66.3°` under assumed `n_a = 1.336`).
  - Coddington differential-vergence cross-checks along the same traced chief ray match Richardson-extrapolated 3D vector-Snell thick-toric ray tracing to `9.20e-12 D` (24-case core arms), `1.99e-11 D` (18-case base × thickness factorial), `1.28e-11 D` (3 orthogonal-angle comparators), and `1.00e-10 D` (72-case test grid), with `37°` rotational covariance error `4.65e-12 D` and untilted recovery error `1.35e-13 D`.
  - On the `-8.00 D`, 8-base wrap lens (`2.0 mm`, `n = 1.67`, `22.36°`), full two-meridian Harris compensation (`-6.558 / -1.110 × 180°` in local tilt-plane coordinates where `180°` is the local sagittal tilt axis) cuts residual cylinder relative to matched sphere-only compensation (`-1.339 D`, `-1.214 D`, `-1.184 D`) down to `-0.173 D` (front-vertex aim), `-0.051 D` (rear-vertex aim), and `-0.022 D` (fixed exiting gaze ray), while shifting tangential residual from `-0.264 D` to `-0.099 D` and `-0.061 D` (`-0.036 D` with the exact zero-thickness Snell factor).
  - Holding the exiting chief ray fixed, a `27 mm` vertex sphere differs from the tilted back-vertex plane by `-0.0119 D` (compensated) and `-0.0178 D` (uncompensated), and from the gaze-normal tangent plane by `+0.00024 D`. Barrel vs. tire circular toroids agree within `0.000066 D` (front vertex) and `0.000000 D` (rear vertex), whereas approximating a toric lens with two spherical traces biases `F_s` by `-0.00557 D`.
  - At `0.01 mm` thickness, equiconcave (`-4 D`), flat (`+1 D`), and steep (`+8 D`) lenses all collapse within `0.0015 D` (`max 0.0014 D`) of exact zero-thickness Snell (`-9.791 D`), showing finite thickness interacting with steep curvature drives the lens-form error.
- **Unmodified FormalGen Static Proof Artifact & Lean 4 Companion Theorems (preserved unchanged from `v1.0.0`, Appendix A):**
  - 34 FormalGen static theorems (`60` audited declarations, commit `84c9d2a5`) plus `11` companion theorems (`7` in `OptoFormalWave2.SpectacleOptics`, `4` bridges in `Projects.P05`, all audited in `lean/Projects/P05Audit.lean`, zero `sorry`, standard axioms only).
- **Baseline 3D Spherical & 2D Nonlinear Weingarten PAL Solver (`sim/p05_sandbox_worker.py`, `10/10` gates):**
  - Active Snell focusing compression `1.40e+07x`; thin-lens cylinder error `2.80e-05 D` (`-4.00 D, 10°`); Prentice thin-lens prism `3.0095 Δ` (`0.0095 Δ` error; `3.049 Δ` thick); PAL midpoint Minkwitz ratio `2.00007` (`0.0036%` error, GCI `0.0163%`, `p = 2.012`), `2.137 D` at `4 mm`, grid-edge max `4.30 D` at `8.1 mm`, and `0.0113 D` nonlinear on-corridor astigmatism at `y = +4 mm`.

## Verify Released Artifacts & Reproduce Offline
To verify file integrity:

```bash
sha256sum -c --strict SHA256SUMS
```

To regenerate the v1.2.0 thick-toric receipts, run the full 5-test pytest suite, regenerate all three vector PDFs (verifying all 55 baseline numeric values, 8 proof-record values, 8 derived values, and 54 Harris thick-toric summary values), and compile `paper/paper.pdf` completely offline (Python 3.12+ with `numpy`, `matplotlib 3.11.2`, `pytest`, Liberation Sans font, and `typst 0.15.1`):

```bash
python3 sim/p05_harris_thick_audit.py
pytest -v sim/test_p05_harris_thick_audit.py
python3 paper/make_figures.py
typst compile --root . --creation-timestamp 1797465600 paper/paper.typ paper/paper.pdf
```

To run the standalone closed-form demonstration script:

```bash
python3 demo/remake_auditor_demo.py
```

Historical Lean 4 proof rebuild (`lake build OptoFormalWave2.SpectacleOptics Projects.P05 Projects.P05Audit`) and the original JAX sandbox runner (`sim/run_p05_study.py`) require their external Lean 4.12.0 + Mathlib + FormalGen / JAX environments. All v1.0.0 Lean sources, historical receipts, and historical raster PNGs are preserved unchanged.

## Release History
- **v1.2.0 (2026-12-23):** Adds self-contained 3D thick-toric vector-Snell and independent Coddington verification (`sim/p05_harris_thick_audit.py`, `sim/test_p05_harris_thick_audit.py`, `evidence/harris_thick_audit.json`, and vector figure `paper/figures/fig3_harris_chief_ray.pdf`); proves equivalence of Harris's spherical tilt matrix to the scalar tilted thin-lens equations; replaces the sphere-only `-1.339 D` headline with full two-meridian Harris compensation across three chief-ray aims, four reference surfaces, barrel/tire toroids, and a matched base × thickness factorial; decomposes the `-0.333 D` discrepancy into angular approximation and finite lens form; adopts standard academic optics naming and adds primary-verified references (Keating 1993, 1995; Blendowske 2002; Harris 2002, 2006; Atchison 1992; Atchison & Cooke 2024a, 2024b; Alonso et al. 2019); moves Lean 4 / FormalGen technical details to Appendix A; fixes the stale docstring in `sim/p05_sandbox_worker.py` without modifying executable logic or historical receipts (`10.5281/zenodo.25565159`).
- **v1.1.0 (2026-12-17):** Rule 18 manuscript and vector figure upgrade, bridge-scope and equal-tilt corrections (`10.5281/zenodo.25332627`).
- **v1.0.0 (2026-12-09):** First public release (`10.5281/zenodo.25052804`).

## Notice
No copyrighted ANSI Z80.1-2020 tolerance tables are reproduced; all cutoffs are parameterized inputs.

## Citation
```bibtex
@misc{hamilton2026p05spectacle,
  author    = {Hamilton, Christopher},
  title     = {Formal Separation of Ordered Prescription, Lensometer Target, and As-Worn Spectacle Power},
  year      = {2026},
  month     = dec,
  publisher = {Zenodo},
  version   = {1.2.0},
  doi       = {10.5281/zenodo.25565159},
  url       = {https://doi.org/10.5281/zenodo.25565159}
}
```

---

## Commercial Lab QA Pack & Licensing Inquiries

- **Optical Laboratory Remake QA Pack (Available for Evaluation):** Fixed-scope synthetic job-ticket validation corpus & expected mismatch outputs separating ordered Rx, compensated lensometer verification targets, and as-worn oblique power (USD 2,500 30-day evaluation credited toward USD 7,500/yr organization license; zero patient data uploads, zero custom integrations). Also integrated into the standalone commercial O.D. chairside reference suite (USD 36/year). See `LICENSE-COMMERCIAL.md`.
- **Inquiries:** `christopherhamiltonresearch@gmail.com`.
