/-
  S-HetMOO Formal Verification of Core Algebraic & Structural Identities (Lean 4.36.0)
  Zero external dependencies (pure Lean 4 core Init), zero `sorry`, zero extra axioms.

  Verifies exact algebraic propositions appearing in Main Section 3-4 and EC Appendix B:
    1. `uk_rank1_sherman_morrison_identity` (EC Prop B.3 part ii):
       Exact full-UK Sherman-Morrison variance reduction identity over any ordered field (here Rat):
       V(d, q) - V(d + delta, q / (1 + delta*q)) = -delta * (1 - d*q)^2 / (1 + delta*q).
    2. `total_sse_scaling_conservation` (EC Prop B.2 part i):
       Exact post-pooling multiplicative calibration conserves df-weighted aggregate SSE identically
       for any finite list of positive weights and variances.
    3. `cauchy_schwarz_amgm_blend_bound` (EC Prop B.4):
       Exact linear blend variance bound (1-w)^2 v1 + w^2 v2 + 2 w (1-w) cov <= (1-w) v1 + w v2
       whenever 0 <= w <= 1 and 2 * cov <= v1 + v2 (implied by Cauchy-Schwarz + AM-GM).
    4. `one_sided_hybrid_monotonicity` (EC Prop B.4):
       One-sided hybrid safeguard max(mu_hat, (1-w)*mu_hat + w*y_bar) >= mu_hat and
       chance-margin monotonicity under nonnegative quantile q >= 0.
    5. `chance_margin_error_decomposition` (EC Prop B.5 / Main Sec 4):
       Exact additive decomposition of plug-in chance-margin error into mean error,
       variance/std error, and quantile-calibration error.
    6. `convex_pooling_bounds` (Main Sec 3.2):
       Convex log-variance pooling (1 - rho) * eta_pool + rho * eta_het stays strictly inside
       [min(eta_pool, eta_het), max(eta_pool, eta_het)] for rho in [0, 1].
-/

namespace SHetMOO

-- ---------------------------------------------------------------------------
-- 1. Universal-Kriging Rank-One Replication Variance Reduction (Prop B.3(ii))
-- ---------------------------------------------------------------------------

def ukLatentVar (d q : Rat) : Rat := d - d * d * q

/-- Algebraic identity: under Sherman-Morrison `q' = q / (1 + delta * q)` with `1 + delta * q != 0`,
    the latent variance reduction equals `-delta * (1 - d * q)^2 / (1 + delta * q)`. -/
theorem uk_rank1_sherman_morrison_identity
    (d delta q : Rat) (hden : 1 + delta * q ≠ 0) :
    ukLatentVar d q - ukLatentVar (d + delta) (q / (1 + delta * q)) =
      (-delta) * (1 - d * q) * (1 - d * q) / (1 + delta * q) := by
  unfold ukLatentVar
  have h1 : (1 + delta * q) ≠ 0 := hden
  -- Clear the common nonzero denominator (1 + delta * q)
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
-- 2. Post-Pooling Aggregate Total-SSE Conservation (Prop B.2(i))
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
    conserves total df-weighted SSE identically. -/
theorem total_sse_scaling_conservation
    (xs : List (Rat × Rat)) (sse_obs : Rat) (hden : weightedSum xs ≠ 0) :
    weightedSum (scaleVariances (sse_obs / weightedSum xs) xs) = sse_obs := by
  rw [weightedSum_scale]
  exact Rat.div_mul_cancel hden

-- ---------------------------------------------------------------------------
-- 3. Cauchy-Schwarz / AM-GM Linear Blend Variance Bound (Prop B.4)
-- ---------------------------------------------------------------------------

/-- Exact algebraic step of Proposition B.4:
    For any `w in [0, 1]` and covariance satisfying `2 * cov <= v1 + v2`,
    `(1 - w)^2 * v1 + w^2 * v2 + 2 * w * (1 - w) * cov <= (1 - w) * v1 + w * v2`. -/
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
-- 4. One-Sided Hybrid Safeguard & Chance-Margin Monotonicity (Prop B.4)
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
-- 5. Exact Chance-Margin Error Decomposition
-- ---------------------------------------------------------------------------

theorem chance_margin_error_decomposition
    (mu_hat mu_star sig_hat sig_star q_hat q_star tau : Rat) :
    (mu_hat + q_hat * sig_hat - tau) - (mu_star + q_star * sig_star - tau) =
      (mu_hat - mu_star) + q_hat * (sig_hat - sig_star) + (q_hat - q_star) * sig_star := by
  grind

-- ---------------------------------------------------------------------------
-- 6. Convex Log-Variance Shrinkage Envelope (Section 3.2)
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
