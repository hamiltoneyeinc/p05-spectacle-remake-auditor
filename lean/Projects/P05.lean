import OptoFormalWave2.SpectacleOptics
import Projects.P05StaticCert

namespace Projects.P05

open OptoFormalWave2

/-
Direct bridges to unmodified upstream FormalGen (84c9d2a5) static_maps certificate:
  P05StaticFG:
    O0: c0 = dv (m), c1 = n_lens (1)
    O1: c0 = Add_p (1/m), c1 = F_od (1/m), c2 = F_os (1/m), c3 = L_corr (m),
        c4 = S0 (1/m), c5 = s2 (1), c6 = t2 (1), c7 = y_read (m)
    O3: c0 = C_ind (1/m), c1 = M_mink (1/m^2), c2 = P_v (1, dimensionless Prentice slope), c3 = dSE_pose (1/m)
-/

/-- Bridge 1 (Exact Static Output Identity on FormalGen Candidate):
    For nonnegative reading-level drop y_read >= 0, FormalGen's composed 2-map Candidate outputs
    identically match OptoFormalWave2's Martin cylinder, Minkwitz corridor floor, vertical prism
    imbalance magnitude, and pose spherical-equivalent shift (at S_v = S0 / (1 - dv * S0)). -/
theorem bridge_p05_candidate_matches_wave2
    (p : P05StaticFG.LeanStaticComposition.O0) (x : P05StaticFG.LeanStaticComposition.O1)
    (hy : 0 ≤ x.c7) :
    let Sv := x.c4 / (1 - p.c0 * x.c4)
    (P05StaticFG.LeanStaticComposition.Candidate p x).c0 = martinCyl Sv p.c1 x.c5 x.c6 ∧
    (P05StaticFG.LeanStaticComposition.Candidate p x).c1 = 2 * x.c0 / x.c3 ∧
    |(P05StaticFG.LeanStaticComposition.Candidate p x).c2| =
      prenticeVerticalImbalance x.c1 x.c2 x.c7 ∧
    (P05StaticFG.LeanStaticComposition.Candidate p x).c3 =
      (martinSphere Sv p.c1 x.c5 + martinCyl Sv p.c1 x.c5 x.c6 / 2) - x.c4 := by
  dsimp only [P05StaticFG.LeanStaticComposition.Candidate,
    P05StaticFG.LeanStaticComposition.map_0, P05StaticFG.LeanStaticComposition.map_1,
    martinCyl, martinSphere, prenticeVerticalImbalance]
  refine ⟨rfl, rfl, ?_, rfl⟩
  rw [abs_mul, abs_of_nonneg hy]

/-- Bridge 2 (Oblique-Tilt Induced Cylinder Lower Bound Directly on FormalGen's Candidate):
    For any valid FormalGen parameters and state, FormalGen's emitted induced cylinder magnitude
    satisfies |C_ind| >= |S_v| * t2. -/
theorem bridge_p05_martin_cyl_lower_bound
    (p : P05StaticFG.LeanStaticComposition.O0) (x : P05StaticFG.LeanStaticComposition.O1)
    (hp : P05StaticFG.LeanStaticComposition.ValidParameters p)
    (hx : P05StaticFG.LeanStaticComposition.ValidO1 p x) :
    |x.c4 / (1 - p.c0 * x.c4)| * x.c6 ≤
      |(P05StaticFG.LeanStaticComposition.Candidate p x).c0| := by
  simp only [P05StaticFG.LeanStaticComposition.ValidParameters,
    P05StaticFG.LeanStaticComposition.ValidO1] at hp hx
  norm_num at hp hx
  rcases hp with ⟨_, _, _, _, hn_pos⟩
  rcases hx with ⟨_, _, _, _, _, _, _, _, _, _, _, _, _, _, _, _, hy_pos, hs2_nn, ht2_nn, _, _⟩
  rw [(bridge_p05_candidate_matches_wave2 p x hy_pos.le).1]
  exact martin_induced_cyl_bound (x.c4 / (1 - p.c0 * x.c4)) p.c1 x.c5 x.c6 hn_pos hs2_nn ht2_nn

/-- Bridge 3 (Vertical-Prism Fusion Equivalence Directly on FormalGen's Candidate):
    For any valid FormalGen state, FormalGen's vertical prism imbalance stays within tolerance P_tol
    if and only if vertical anisometropia |F_od - F_os| <= P_tol / y_read. -/
theorem bridge_p05_vertical_prism_fusion_iff
    (p : P05StaticFG.LeanStaticComposition.O0) (x : P05StaticFG.LeanStaticComposition.O1)
    (P_tol : ℝ)
    (hx : P05StaticFG.LeanStaticComposition.ValidO1 p x) :
    |(P05StaticFG.LeanStaticComposition.Candidate p x).c2| ≤ P_tol ↔
      |x.c1 - x.c2| ≤ P_tol / x.c7 := by
  simp only [P05StaticFG.LeanStaticComposition.ValidO1] at hx
  norm_num at hx
  rcases hx with ⟨_, _, _, _, _, _, _, _, _, _, _, _, _, _, _, _, hy_pos, _, _, _, _⟩
  rw [(bridge_p05_candidate_matches_wave2 p x hy_pos.le).2.2.1]
  exact prentice_vertical_fusion_iff x.c1 x.c2 x.c7 P_tol hy_pos

/-- Bridge 4 (Minkwitz Corridor Lower Bound Directly on FormalGen's Candidate):
    For ANY differentiable PAL corridor profile delivering FormalGen's declared net addition
    P(L_corr) - P(0) = Add_p over L_corr, there exists an interior point c ∈ (0, L_corr)
    whose Minkwitz lateral astigmatism gradient 2 * |P'(c)| is at least FormalGen's emitted M_mink. -/
theorem bridge_p05_minkwitz_mvt_floor
    (p : P05StaticFG.LeanStaticComposition.O0) (x : P05StaticFG.LeanStaticComposition.O1)
    (P P' : ℝ → ℝ)
    (hx : P05StaticFG.LeanStaticComposition.ValidO1 p x)
    (hdiff : ∀ y ∈ Set.Icc (0 : ℝ) x.c3, HasDerivAt P (P' y) y)
    (hnet : P x.c3 - P 0 = x.c0) :
    ∃ c ∈ Set.Ioo (0 : ℝ) x.c3,
      (P05StaticFG.LeanStaticComposition.Candidate p x).c1 ≤ 2 * |P' c| := by
  simp only [P05StaticFG.LeanStaticComposition.ValidO1] at hx
  norm_num at hx
  rcases hx with ⟨_, _, _, _, _, _, _, _, _, _, _, _, _, _, _, _, hy_pos, _, _, hA_pos, hL_pos⟩
  rw [(bridge_p05_candidate_matches_wave2 p x hy_pos.le).2.1]
  exact minkwitz_corridor_lower_bound P P' x.c3 x.c0 hL_pos hA_pos hdiff hnet

end Projects.P05
