# Formal Separation of Ordered Prescription, Lensometer Target, and As-Worn Spectacle Power

> **Status: Preprint — not yet peer reviewed.** All formal Lean 4 theorems verify mathematical properties of the stated optical/physical models (`[propext, Classical.choice, Quot.sound]` only); numerical solvers and modeled witnesses are not clinical prescribing directives or regulatory clearances.

**Author:** Christopher Hamilton, O.D. (ORCID [0009-0007-5367-8615](https://orcid.org/0009-0007-5367-8615); `christopherhamiltonresearch@gmail.com`)

[Paper (PDF)](paper/paper.pdf) · [Typst source](paper/paper.typ) · [Figure script](paper/make_figures.py) · [Results](evidence/results.json) · [Expected gates](evidence/expected.json) · [Historical receipt](evidence/receipt.json) · [Lean audit](evidence/lean_audit.json) · [Demo](demo/remake_auditor_demo.py) · [Lean proofs](lean/) · [License](LICENSE)

- **Preprint PDF (8 pages, v1.1.0):** [`paper/paper.pdf`](paper/paper.pdf) (SHA-256 `ce5b4c16579f4b2a89dc1f9d225ee28c0f8a474165beba34ab39363e8c103260`)
- **Zenodo DOI (`v1.1.0`):** [`10.5281/zenodo.25332627`](https://doi.org/10.5281/zenodo.25332627) (evergreen concept DOI: [`10.5281/zenodo.25052803`](https://doi.org/10.5281/zenodo.25052803); historical `v1.0.0`: [`10.5281/zenodo.25052804`](https://doi.org/10.5281/zenodo.25052804))

## Abstract
Eyeglasses can match their order on a bench focimeter (lensometer) and still blur or distort vision on the face. One reason is that three powers are easily conflated: the ordered prescription, the untilted focimeter target, and the power delivered by a tilted, wrapped frame. We formalize this separation in Lean 4. Machine-checked proofs cover the dioptric power matrix, a lower bound on tilt-induced cylinder under Martin's formulas, the equivalence of prism and anisometropia limits under Prentice's rule, and a mean-value floor on the corridor slope of progressive lenses. Two numerical solvers then test the approximations. A vector-Snell ray trace reproduces Martin's cylinder for a thin `-4.00 D` lens to `2.80 × 10^-5 D`. For a thick `-8.00 D` wrap lens with an `8 D` front surface at `22.36°`, the tangential power differs from Martin's formula by `0.333 D`. Compensation with that formula still misses the tangential target by `0.264 D` and leaves `-1.339 D` of induced cylinder. At the same tilt, a flatter `-8.00 D` lens differs by only about `0.124 D`, so lens form matters as well as power and tilt. A curvature solver recovers Minkwitz's ratio of `2` to `0.0036%` at the corridor midpoint of one model surface. The ray traces cover centered spherical lenses in primary gaze. This is not clinical validation, which requires focimeter measurements and prospective tracking of adaptation and remakes.

## Verified Key Findings
- **Unmodified FormalGen Static Proof Artifact (`84c9d2a5`):** 34 Lean 4.12.0 theorems and 60 audited declarations (`accepted = True`, zero `sorry`, standard axioms only).
- **Library (`OptoFormalWave2.SpectacleOptics`, 7 theorems) & Bridges (`Projects.P05`, 4 bridges; all 11 audited in `lean/Projects/P05Audit.lean`):** Four bridges transfer Martin's induced-cylinder bound, the Mean-Value-Theorem floor on doubled corridor power slope (`2 |P'(c)| >= 2 Add / L`, equivalently `|P'(c)| >= Add / L`), Prentice vertical-fusion anisometropia equivalence, and candidate output equality (with `dSE_pose` subtracting ordered `S_0`) to FormalGen's emitted objects; Keating power-matrix trace/determinant/transposition invariance, the `20°` high-wrap witness (`|C_ind| > 1.07 D`), and the paraxial Minkwitz quotient identity reside in `OptoFormalWave2` without FormalGen bridges.
- **Independent 3D Non-Paraxial Vector-Snell Thick-Lens Falsifier (`bwrap` sandbox):**
  - Active Snell refraction focusing compression approximately `1.40e+07x` (gate `1000`); 3-level bundle GCI `0.0012%` (`p = 2.000`, `AR = 0.99997`).
  - Thin-lens Martin convergence at `-4.00 D, 10°`: cylinder error `2.80e-05 D` (largest meridional error approximately `0.0007 D`); Prentice thin-lens prism (`OD -1.00 D / OS -4.00 D`, `10 mm`): `3.0095 Δ` (`0.0095 Δ` error; `+0.049 Δ` on thick meniscus lenses).
  - **Lens-Form & Tilt Wrap Breakdown:** At equal tilt, a flat 1-base `-8.00 D` lens (`1.5 mm` center thickness) stays near `0.089 D` (`20°`) and `0.124 D` (`22.36°`), whereas an 8-base `-8.00 D` wrap lens (`2.0 mm` thickness, back power `-16.08 D`) reaches `0.247 D` (`20°`) and `0.333 D` (`22.36°` RSS; `0.330 D` exact `22.27°` orthogonal) and retains `0.264 D` tangential error plus `-1.339 D` cylinder even after Martin-compensated spherical power (`-6.558 D`). By contrast, a `+4.00 D` lens with the same `8 D` front power (at index `1.50` and `4.2 mm` thickness) errs by only approximately `0.047 D` at `22.36°`, showing that front power alone does not determine the error.
- **Independent 2D Nonlinear Weingarten PAL Solver (`0.4 -> 0.2 -> 0.1 mm`, `r = 2.0`):** Observed order `p = 2.012`, fine GCI `0.0163%`, midpoint Minkwitz ratio `2.00007` (error `0.0036%`), `2.137 D` surface astigmatism `4 mm` off the corridor, and grid-edge map maximum `4.30 D` at `8.1 mm` (falling from `4.44 D` on the `0.4 mm` grid as the margin narrows).

## Verify Released Artifacts & Reproduce Figures, Paper & Demo (Offline)
To verify the integrity of the downloaded release files without rebuilding:

```bash
sha256sum -c SHA256SUMS
```

To regenerate the two vector figures (which recompute all 55 numeric receipt values, 8 proof-record values, and 8 derived solver values in NumPy) and manuscript PDF from source (requires Python 3.12+ with `numpy`, `matplotlib` — release PDFs were rendered with `matplotlib 3.11.2` and embed its producer string — the `Liberation Sans` system font, and `typst 0.15.1`):

```bash
python3 paper/make_figures.py
typst compile --root . --creation-timestamp 1797465600 paper/paper.typ paper/paper.pdf
```

To run the standalone closed-form remake auditor demonstration script:

```bash
python3 demo/remake_auditor_demo.py
```

*(Note on `demo/remake_auditor_demo.py`: the demo evaluates the closed-form model, accepts tilts `0° <= theta < 45°` (strictly below `45°`, beyond the FormalGen proof domain's `~30°` cap), and outputs an untested heuristic flag `high_wrap_thick_raytrace_recommended`.)*

External-environment proof & numerical-driver replay commands (not self-contained in this public archive; require the unbundled inputs listed below):

```bash
# Inside an external Lean 4.12.0 + Mathlib + FormalGen (Static) project:
lake build OptoFormalWave2.SpectacleOptics Projects.P05 Projects.P05Audit
# Numerical study driver (consumes existing proof summaries inside the external JAX + NumPy + bwrap environment;
# the historical full-replay entry point recorded in evidence/receipt.json is the unbundled verify_p05.sh):
python3 sim/run_p05_study.py
```

*(Note on byte-for-byte regeneration and historical receipts: Using a different `matplotlib` version updates the PDF producer metadata inside `paper/figures/*.pdf` and changes the SHA-256 digests of regenerated PDFs relative to `SHA256SUMS`, even when plotted geometry matches. Historical v1.0.0 raster figures `paper/fig1_p05_oblique_wrap_breakdown.png` and `paper/fig2_p05_minkwitz_weingarten.png` are preserved alongside the new vector `paper/figures/*.pdf` so their SHA-256 digests in `evidence/receipt.json` remain verifiable in the archive. The preserved `evidence/receipt.json` records PDF digest `e2a8875a...`, which differs from the locked v1.0.0 PDF `090155b1...` and the v1.1.0 PDF above.)*

## Release History
- **v1.1.0 (2026-12-17):** Rewrites the manuscript to Rule 18 house style with clickable DOI and arXiv links across references (`paper/refs.yml`, preserving PubMed IDs and exact Celik `p. 078001`), adds pure `Liberation Sans` vector PDFs (`paper/make_figures.py`, verifying 55 numeric receipt values, 8 proof-record values, and 8 derived values in NumPy), corrects v1.0.0 inaccuracies on exact bridge scope (4 of 11 companion theorems), equal-tilt lens-form comparison (`20°` and `22.36°`), `+4.00 D` 8-base control, residual `-1.339 D` cylinder after Martin compensation, paraxial Minkwitz construction and non-converged `4.30 D` grid-edge peak, unsourced remake ranking, commercial disclosures, and missing rebuild inputs. All v1.0.0 Lean files, study scripts, demo, receipts, and historical raster PNGs are preserved unchanged.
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
  version   = {1.1.0},
  doi       = {10.5281/zenodo.25332627},
  url       = {https://doi.org/10.5281/zenodo.25332627}
}
```

---

## Commercial Lab QA Pack & Licensing Inquiries

- **Optical Laboratory Remake QA Pack (Available for Evaluation):** Fixed-scope synthetic job-ticket validation corpus & expected mismatch outputs separating ordered Rx, compensated lensometer verification targets, and as-worn oblique power ($2,500 30-day evaluation credited toward $7,500/yr organization license; zero patient data uploads, zero custom integrations). Also integrated into the standalone commercial O.D. chairside reference suite ($36/year). See `LICENSE-COMMERCIAL.md`.
- **Inquiries:** `christopherhamiltonresearch@gmail.com`.
