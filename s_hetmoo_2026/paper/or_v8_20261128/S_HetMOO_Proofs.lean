/-
  S-HetMOO Machine-Checked Verification of Six Selected Scalar Algebraic Cores (Lean 4.36.0)
  Zero external dependencies (pure Lean 4 core Init), zero `sorry`, zero extra axioms.

  Scope statement: This file formalizes six selected scalar algebraic cores specialized to
  the rational field `Rat`. It does NOT formalize GP matrix positive definiteness, random
  variables, probability measures, real log/exp calculus, eBIC selection, or adaptive
  finite-budget convergence; all probabilistic, matrix, and integral arguments rest on the
  complete paper proofs in Electronic Companion Appendix B.

  Verified scalar algebraic cores over `Rat`:
    1. `uk_rank1_sherman_morrison_identity` (scalar step of EC Prop B.3 part ii):
       Given scalar Sherman-Morrison update `q' = q / (1 + delta*q)` with `1 + delta*q != 0`,
       `V(d, q) - V(d + delta, q') = -delta * (1 - d*q)^2 / (1 + delta*q)`.
    2. `total_sse_scaling_conservation` (scalar list step of EC Prop B.2 part i):
       Exact multiplicative rescaling `s = sse_obs / sum(nu_i * v_i)` conserves the weighted
       sum identically for any finite list with nonzero denominator.
    3. `cauchy_schwarz_amgm_blend_bound` (algebraic step of EC Prop B.4):
       For `0 <= w <= 1` and `2 * cov <= v1 + v2`,
       `(1-w)^2 v1 + w^2 v2 + 2 w (1-w) cov <= (1-w) v1 + w v2`,
       with exact gap `w * (1 - w) * ((v1 + v2) - 2 * cov)`.
    4. `one_sided_hybrid_monotonicity` (pointwise order step of EC Prop B.4):
       `max(mu_hat, (1-w)*mu_hat + w*y_bar) >= mu_hat` and scalar margin monotonicity for `q >= 0`.
    5. `chance_margin_error_decomposition` (scalar identity in EC Prop B.5 / Main Sec 4):
       Exact additive decomposition of scalar margin error into mean, scale, and quantile terms.
    6. `convex_pooling_bounds` (scalar envelope in Main Sec 3.2):
       Convex combination `(1 - rho) * eta_pool + rho * eta_het` lies within
       `[min(eta_pool, eta_het), max(eta_pool, eta_het)]` for `rho in [0, 1]` (endpoints attained).
-/

namespace SHetMOO

-- ---------------------------------------------------------------------------
-- 1. Scalar Algebraic Step of UK Rank-One Replication Update (Prop B.3(ii))
-- ---------------------------------------------------------------------------

def ukLatentVar (d q : Rat) : Rat := d - d * d * q

/-- Scalar algebraic identity over `Rat`: given `q' = q / (1 + delta * q)` with `1 + delta * q != 0`,
    `ukLatentVar d q - ukLatentVar (d + delta) q' = -delta * (1 - d * q)^2 / (1 + delta * q)`. -/
theorem uk_rank1_sherman_morrison_identity
    (d delta q : Rat) (hden : 1 + delta * q ≠ 0) :
    ukLatentVar d q - ukLatentVar (d + delta) (q / (1 + delta * q)) =
      (-delta) * (1 - d * q) * (1 - d * q) / (1 + delta * q) := by
  unfold ukLatentVar
  have h1 : (1 + delta * q) ≠ 0 := hden
  have hmul :
      (d - d * d * q - ((d + delta) - (d + delta) * (d + delta) * (q / (1 + delta * q)))) * (1 + delta * q) =
      (-delta) * (1 - d * q) * (1 - d * q) := by
    have hq : q / (1 + delta * q) * (1 + delta * q) = q := Rat.div_mul_cancel h1
    calc
      (d - d * d * q - ((d + delta) - (d + delta) * (d + delta) * (q / (1 + delta * q)))) * (1 + delta * q)
        = (d - d * d * q) * (1 + delta * q) - (d + delta) * (1 + delta * q)
            + (d + delta) * (d + delta) * (q / (1 + delta * q) * (1 + delta * q)) := by
          grind
      _ = (d - d * d * q) * (1 + delta * q) - (d + delta) * (1 + delta * q)
            + (d + delta) * (d + delta) * q := by
          rw [hq]
      _ = (-delta) * (1 - d * q) * (1 - d * q) := by
          grind
  calc
    d - d * d * q - ((d + delta) - (d + delta) * (d + delta) * (q / (1 + delta * q)))
      = ((d - d * d * q - ((d + delta) - (d + delta) * (d + delta) * (q / (1 + delta * q)))) * (1 + delta * q))
          / (1 + delta * q) := by
        exact (Rat.mul_div_cancel h1).symm
    _ = (-delta) * (1 - d * q) * (1 - d * q) / (1 + delta * q) := by
        rw [hmul]

-- ---------------------------------------------------------------------------
-- 2. Finite-List Post-Pooling Aggregate Total-SSE Conservation (Prop B.2(i))
-- ---------------------------------------------------------------------------

def weightedSum : List (Rat × Rat) → Rat
  | [] => 0
  | (nu, v) :: rest => nu * v + weightedSum rest

def scaleVariances (s : Rat) : List (Rat × Rat) → List (Rat × Rat)
  | [] => []
  | (nu, v) :: rest => (nu, s * v) :: scaleVariances s rest

theorem weightedSum_scale (s : Rat) (xs : List (Rat × Rat)) :
    weightedSum (scaleVariances s xs) = s * weightedSum xs := by
  induction xs with
  | nil => simp [weightedSum, scaleVariances]
  | cons p rest ih =>
    cases p with
    | mk nu v =>
      simp [weightedSum, scaleVariances, ih]
      grind

/-- Multiplying every uncalibrated variance `v_i` by `s = sse_obs / sum(nu_i * v_i)`
    conserves the df-weighted sum identically over `Rat`. -/
theorem total_sse_scaling_conservation
    (xs : List (Rat × Rat)) (sse_obs : Rat) (hden : weightedSum xs ≠ 0) :
    weightedSum (scaleVariances (sse_obs / weightedSum xs) xs) = sse_obs := by
  rw [weightedSum_scale]
  exact Rat.div_mul_cancel hden

-- ---------------------------------------------------------------------------
-- 3. Algebraic Step of Linear Blend Variance Bound & Exact Gap (Prop B.4)
-- ---------------------------------------------------------------------------

/-- Algebraic step of Proposition B.4 over `Rat`:
    For `w in [0, 1]` and `2 * cov <= v1 + v2`,
    `(1 - w)^2 * v1 + w^2 * v2 + 2 * w * (1 - w) * cov <= (1 - w) * v1 + w * v2`,
    with equality whenever `w = 0`, `w = 1`, or `2 * cov = v1 + v2`. -/
theorem cauchy_schwarz_amgm_blend_bound
    (w v1 v2 cov : Rat)
    (hw0 : 0 ≤ w) (hw1 : w ≤ 1)
    (hcov : 2 * cov ≤ v1 + v2) :
    (1 - w) * (1 - w) * v1 + w * w * v2 + 2 * w * (1 - w) * cov ≤ (1 - w) * v1 + w * v2 := by
  have h1w : 0 ≤ 1 - w := by grind
  have hprod : 0 ≤ w * (1 - w) := Rat.mul_nonneg hw0 h1w
  have hdiff : 0 ≤ (v1 + v2) - 2 * cov := by grind
  have hstep : 0 ≤ w * (1 - w) * ((v1 + v2) - 2 * cov) := Rat.mul_nonneg hprod hdiff
  have hid :
      ((1 - w) * v1 + w * v2) - ((1 - w) * (1 - w) * v1 + w * w * v2 + 2 * w * (1 - w) * cov) =
      w * (1 - w) * ((v1 + v2) - 2 * cov) := by
    grind
  grind

-- ---------------------------------------------------------------------------
-- 4. One-Sided Hybrid Safeguard & Scalar Margin Monotonicity (Prop B.4)
-- ---------------------------------------------------------------------------

theorem one_sided_hybrid_monotonicity
    (mu_hat y_bar sig_hat sig_emp q tau w : Rat)
    (hq : 0 ≤ q) :
    let mu_hyb := max mu_hat ((1 - w) * mu_hat + w * y_bar)
    let sig_hyb := max sig_hat ((1 - w) * sig_hat + w * sig_emp)
    mu_hat ≤ mu_hyb ∧ sig_hat ≤ sig_hyb ∧ (mu_hat + q * sig_hat - tau ≤ mu_hyb + q * sig_hyb - tau) := by
  dsimp only
  have hmu : mu_hat ≤ max mu_hat ((1 - w) * mu_hat + w * y_bar) := by grind
  have hsig : sig_hat ≤ max sig_hat ((1 - w) * sig_hat + w * sig_emp) := by grind
  have hqsig : q * sig_hat ≤ q * max sig_hat ((1 - w) * sig_hat + w * sig_emp) := by
    have hdiff : 0 ≤ max sig_hat ((1 - w) * sig_hat + w * sig_emp) - sig_hat := by grind
    have hm : 0 ≤ q * (max sig_hat ((1 - w) * sig_hat + w * sig_emp) - sig_hat) := Rat.mul_nonneg hq hdiff
    grind
  exact ⟨hmu, hsig, by grind⟩

-- ---------------------------------------------------------------------------
-- 5. Exact Scalar Chance-Margin Error Decomposition
-- ---------------------------------------------------------------------------

theorem chance_margin_error_decomposition
    (mu_hat mu_star sig_hat sig_star q_hat q_star tau : Rat) :
    (mu_hat + q_hat * sig_hat - tau) - (mu_star + q_star * sig_star - tau) =
      (mu_hat - mu_star) + q_hat * (sig_hat - sig_star) + (q_hat - q_star) * sig_star := by
  grind

-- ---------------------------------------------------------------------------
-- 6. Convex Log-Variance Shrinkage Envelope Within [min, max] (Section 3.2)
-- ---------------------------------------------------------------------------

theorem convex_pooling_bounds
    (rho eta_pool eta_het : Rat) (hr0 : 0 ≤ rho) (hr1 : rho ≤ 1) :
    min eta_pool eta_het ≤ (1 - rho) * eta_pool + rho * eta_het ∧
    (1 - rho) * eta_pool + rho * eta_het ≤ max eta_pool eta_het := by
  have h1r : 0 ≤ 1 - rho := by grind
  constructor
  · have hmin1 : 0 ≤ (1 - rho) * (eta_pool - min eta_pool eta_het) :=
      Rat.mul_nonneg h1r (by grind)
    have hmin2 : 0 ≤ rho * (eta_het - min eta_pool eta_het) :=
      Rat.mul_nonneg hr0 (by grind)
    grind
  · have hmax1 : 0 ≤ (1 - rho) * (max eta_pool eta_het - eta_pool) :=
      Rat.mul_nonneg h1r (by grind)
    have hmax2 : 0 ≤ rho * (max eta_pool eta_het - eta_het) :=
      Rat.mul_nonneg hr0 (by grind)
    grind

-- Verify zero extra axioms beyond standard Lean core
#print axioms uk_rank1_sherman_morrison_identity
#print axioms total_sse_scaling_conservation
#print axioms cauchy_schwarz_amgm_blend_bound
#print axioms one_sided_hybrid_monotonicity
#print axioms chance_margin_error_decomposition
#print axioms convex_pooling_bounds

end SHetMOO
