import Mathlib.Analysis.Calculus.MeanValue
import Mathlib.Data.Real.Sqrt
import Mathlib.Tactic

namespace OptoFormalWave2

noncomputable section

/-- Symmetric 2x2 Keating dioptric power matrix [[Pxx, Pxy], [Pxy, Pyy]] (in D = 1/m). -/
structure DioptricMatrix where
  Pxx : ℝ
  Pxy : ℝ
  Pyy : ℝ

/-- Construct Keating dioptric power matrix from spherocylindrical Rx (S, C, θ in radians):
    Pxx = S + C sin^2 θ, Pyy = S + C cos^2 θ, Pxy = -C sin θ cos θ. -/
def dioptricMatrixOfRx (S C θ : ℝ) : DioptricMatrix :=
  ⟨S + C * (Real.sin θ) ^ 2, -C * Real.sin θ * Real.cos θ, S + C * (Real.cos θ) ^ 2⟩

def dmatTrace (P : DioptricMatrix) : ℝ := P.Pxx + P.Pyy
def dmatDet (P : DioptricMatrix) : ℝ := P.Pxx * P.Pyy - P.Pxy ^ 2

/-- Keating Trace & Determinant Invariance Theorem:
    For ANY cylinder axis θ, trace(P) = 2S + C (= 2M) and det(P) = S * (S + C) (= F1 * F2),
    strictly independent of axis orientation θ. -/
theorem keating_matrix_invariants (S C θ : ℝ) :
    dmatTrace (dioptricMatrixOfRx S C θ) = 2 * S + C ∧
    dmatDet (dioptricMatrixOfRx S C θ) = S * (S + C) := by
  unfold dmatTrace dmatDet dioptricMatrixOfRx
  have hsc : Real.sin θ ^ 2 + Real.cos θ ^ 2 = 1 := Real.sin_sq_add_cos_sq θ
  constructor
  · linear_combination C * hsc
  · linear_combination (S * C + C ^ 2 * Real.sin θ ^ 2 * Real.cos θ ^ 2 - C ^ 2 * Real.sin θ ^ 2 * Real.cos θ ^ 2) * hsc

/-- Exact Plus/Minus Cylinder Transposition Invariance on Keating Power Matrix:
    Transposing (S, C, θ) to (S + C, -C, θ + π/2) leaves EVERY entry of the 2x2 dioptric power matrix identical. -/
theorem keating_transposition_invariant (S C θ : ℝ) :
    dioptricMatrixOfRx (S + C) (-C) (θ + Real.pi / 2) = dioptricMatrixOfRx S C θ := by
  unfold dioptricMatrixOfRx
  rw [Real.sin_add_pi_div_two, Real.cos_add_pi_div_two]
  have hsc : Real.sin θ ^ 2 + Real.cos θ ^ 2 = 1 := Real.sin_sq_add_cos_sq θ
  congr 1
  · linear_combination -C * hsc
  · ring
  · linear_combination -C * hsc

/-- Martin's Oblique-Tilt Formulas (effective as-worn sphere S' and induced cylinder C_ind
    for a spherical thin lens of power S, index n > 1, tilted by angle θ with s2 = sin^2 θ, t2 = tan^2 θ):
    S' = S * (1 + s2 / (2n)), C_ind = S' * t2. -/
def martinSphere (S n s2 : ℝ) : ℝ := S * (1 + s2 / (2 * n))
def martinCyl (S n s2 t2 : ℝ) : ℝ := martinSphere S n s2 * t2
def martinPowerErrorSE (S n s2 t2 : ℝ) : ℝ :=
  (martinSphere S n s2 + martinCyl S n s2 t2 / 2) - S

/-- Martin's Tilt-Induced Cylinder Lower Bound:
    For index n > 0 and nonnegative tilt parameters (s2, t2), |C_ind| >= |S| * t2. -/
theorem martin_induced_cyl_bound (S n s2 t2 : ℝ)
    (hn : 0 < n) (hs2 : 0 ≤ s2) (ht2 : 0 ≤ t2) :
    |S| * t2 ≤ |martinCyl S n s2 t2| := by
  unfold martinCyl martinSphere
  have h1 : (1 : ℝ) ≤ 1 + s2 / (2 * n) := by
    have : 0 ≤ s2 / (2 * n) := by positivity
    linarith
  have h1p : 0 ≤ 1 + s2 / (2 * n) := by linarith
  rw [abs_mul, abs_mul, abs_of_nonneg h1p, abs_of_nonneg ht2]
  nlinarith [mul_nonneg (abs_nonneg S) ht2]

/-- Concrete Rational High-Wrap Witness:
    At S = -8.0 D, n = 1.67, and rational approximations s2 = 1169/10000 (≈ sin² 20°),
    t2 = 1324/10000 (≈ tan² 20°), Martin's induced cylinder magnitude exceeds 1.07 D. -/
theorem martin_high_wrap_witness :
    (107 / 100 : ℝ) < |martinCyl (-8) (167 / 100) (1169 / 10000) (1324 / 10000)| := by
  unfold martinCyl martinSphere
  rw [abs_of_neg (by norm_num)]
  norm_num

/-- Algebraic Lateral-Astigmatism Quotient Identity for the Paraxial Umbilical PAL Model:
    Under the paraxial umbilical approximation A_parax(x) = |2 * (n - 1) * f''' * x|,
    for every x > 0 the secant/gradient ratio A_parax(x) / x equals 2 * |(n - 1) * f'''|. -/
def palLateralAstig (n_minus_1 f3 x : ℝ) : ℝ := |2 * n_minus_1 * f3 * x|

theorem minkwitz_exact_lateral_gradient (n_minus_1 f3 x : ℝ) (hx : 0 < x) :
    palLateralAstig n_minus_1 f3 x / x = 2 * |n_minus_1 * f3| := by
  unfold palLateralAstig
  have hmul : 2 * n_minus_1 * f3 * x = (2 * (n_minus_1 * f3)) * x := by ring
  rw [hmul, abs_mul, abs_of_pos hx, mul_div_cancel_right₀ _ hx.ne', abs_mul, abs_of_pos (by norm_num : (0 : ℝ) < 2)]

/-- Minkwitz Mean-Value Corridor Lower-Bound Theorem (Fundamental PAL Design Ceiling):
    For ANY differentiable corridor power profile P : ℝ → ℝ delivering net addition
    P(L) - P(0) = Add > 0 over corridor length L > 0, there EXISTS an interior corridor point
    c ∈ (0, L) where the Minkwitz lateral astigmatism gradient 2 * |P'(c)| is at least 2 * Add / L.
    No smooth symmetric umbilical PAL can avoid peripheral astigmatism gradient >= 2 * Add / L. -/
theorem minkwitz_corridor_lower_bound (P P' : ℝ → ℝ) (L Add : ℝ)
    (hL : 0 < L) (hAdd : 0 < Add)
    (hdiff : ∀ y ∈ Set.Icc (0 : ℝ) L, HasDerivAt P (P' y) y)
    (hnet : P L - P 0 = Add) :
    ∃ c ∈ Set.Ioo (0 : ℝ) L, 2 * Add / L ≤ 2 * |P' c| := by
  have hcont : ContinuousOn P (Set.Icc 0 L) := fun y hy => (hdiff y hy).continuousAt.continuousWithinAt
  have hderiv : ∀ y ∈ Set.Ioo (0 : ℝ) L, HasDerivAt P (P' y) y := fun y hy => hdiff y ⟨hy.1.le, hy.2.le⟩
  obtain ⟨c, hc, hslope⟩ := exists_hasDerivAt_eq_slope P P' hL hcont hderiv
  refine ⟨c, hc, ?_⟩
  rw [sub_zero, hnet] at hslope
  have hpos : 0 < Add / L := div_pos hAdd hL
  have habs : |P' c| = Add / L := by rw [hslope, abs_of_pos hpos]
  rw [habs]
  ring_nf
  exact le_rfl

/-- Prentice Vertical Prism Imbalance (dimensionless Prentice prism slope; multiply by 100
    for prism diopters Δ; true angular deviation is atan(slope)):
    For vertical meridian powers F_od, F_os (1/m) and reading-level drop y_read (m),
    ΔP_v = |F_od - F_os| * y_read. -/
def prenticeVerticalImbalance (F_od F_os y_read : ℝ) : ℝ := |F_od - F_os| * y_read

/-- Exact Anisometropia Vertical-Fusion Threshold Equivalence:
    At reading drop y_read > 0, vertical prism imbalance stays within tolerance P_tol
    if and only if vertical anisometropia |F_od - F_os| ≤ P_tol / y_read. -/
theorem prentice_vertical_fusion_iff (F_od F_os y_read P_tol : ℝ) (hy : 0 < y_read) :
    prenticeVerticalImbalance F_od F_os y_read ≤ P_tol ↔ |F_od - F_os| ≤ P_tol / y_read := by
  unfold prenticeVerticalImbalance
  exact (le_div_iff₀ hy).symm

end
end OptoFormalWave2
