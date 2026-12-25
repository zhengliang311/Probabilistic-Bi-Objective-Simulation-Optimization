/-
  S-HetMOO Machine-Checked Verification of Nine Scalar & Integer Algebraic Cores (Lean 4.36.0)
  Zero external dependencies (pure Lean 4 core Init), zero `sorry`, zero extra axioms.

  Scope statement: This file formalizes nine scalar algebraic and integer-arithmetic cores
  over `Rat` and `Nat`. It does NOT formalize GP matrix positive definiteness, random
  variables, probability measures, real log/exp calculus, eBIC selection, or adaptive
  finite-budget convergence; all probabilistic, matrix, and integral arguments rest on the
  complete paper proofs in Electronic Companion Appendix B.

  Verified cores:
    1. `uk_rank1_sherman_morrison_identity` (scalar step of Proposition 3(ii)):
       Given scalar Sherman-Morrison update `q' = q / (1 + delta*q)` with `1 + delta*q != 0`,
       `V(d, q) - V(d + delta, q') = -delta * (1 - d*q)^2 / (1 + delta*q)`.
    2. `total_sse_scaling_conservation` (scalar list step of Proposition 2(i)):
       Exact multiplicative rescaling `s = sse_obs / sum(nu_i * v_i)` conserves the weighted
       sum identically for any finite list with nonzero denominator.
    3. `cauchy_schwarz_amgm_blend_bound` (algebraic step of Proposition 4(ii)):
       For `0 <= w <= 1` and `2 * cov <= v1 + v2`,
       `(1-w)^2 v1 + w^2 v2 + 2 w (1-w) cov <= (1-w) v1 + w v2`,
       with exact gap `w * (1 - w) * ((v1 + v2) - 2 * cov)`.
    4. `one_sided_hybrid_monotonicity` (pointwise order step of Proposition 4(ii)):
       `max(mu_hat, (1-w)*mu_hat + w*y_bar) >= mu_hat` and scalar margin monotonicity for `q >= 0`.
    5. `chance_margin_error_decomposition` (scalar identity in Proposition 4(i)):
       Exact additive decomposition of scalar margin error into mean, scale, and quantile terms.
    6. `convex_pooling_bounds` (scalar envelope in Section 4.2):
       Convex combination `(1 - rho) * eta_pool + rho * eta_het` lies within
       `[min(eta_pool, eta_het), max(eta_pool, eta_het)]` for `rho in [0, 1]`.
    7. `working_precision_variance_contraction` (scalar step of Proposition 3(iii)):
       For `v_spatial > 0` and `v_pe > 0`, combined working variance `(v_spatial * v_pe) / (v_spatial + v_pe)`
       equals `1 / (1/v_spatial + 1/v_pe)` and strictly contracts below both `v_spatial` and `v_pe`.
    8. `hv_2d_perturbation_bound` (algebraic step of Theorem 2):
       For `0 <= e1 <= W1`, `0 <= e2 <= W2`,
       `W1 * W2 - (W1 - e1) * (W2 - e2) <= W2 * e1 + W1 * e2`.
    9. `stage1_integer_rep_ratio_strict` (exact integer-floor inequality of Proposition 1):
       For every `q >= 1` and `s <= 2`, `(3*q + s) / 2 < 3*q` over `Nat`.
-/

namespace SHetMOO

-- ---------------------------------------------------------------------------
-- 1. Scalar Algebraic Step of UK Rank-One Replication Update (Prop 3(ii))
-- ---------------------------------------------------------------------------

def ukLatentVar (d q : Rat) : Rat := d - d * d * q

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
-- 2. Finite-List Post-Pooling Aggregate Total-SSE Conservation (Prop 2(i))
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

theorem total_sse_scaling_conservation
    (xs : List (Rat × Rat)) (sse_obs : Rat) (hden : weightedSum xs ≠ 0) :
    weightedSum (scaleVariances (sse_obs / weightedSum xs) xs) = sse_obs := by
  rw [weightedSum_scale]
  exact Rat.div_mul_cancel hden

-- ---------------------------------------------------------------------------
-- 3. Algebraic Step of Linear Blend Variance Bound & Exact Gap (Prop 4(ii))
-- ---------------------------------------------------------------------------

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
-- 4. One-Sided Hybrid Safeguard & Scalar Margin Monotonicity (Prop 4(ii))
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
-- 5. Exact Scalar Chance-Margin Error Decomposition (Prop 4(i))
-- ---------------------------------------------------------------------------

theorem chance_margin_error_decomposition
    (mu_hat mu_star sig_hat sig_star q_hat q_star tau : Rat) :
    (mu_hat + q_hat * sig_hat - tau) - (mu_star + q_star * sig_star - tau) =
      (mu_hat - mu_star) + q_hat * (sig_hat - sig_star) + (q_hat - q_star) * sig_star := by
  grind

-- ---------------------------------------------------------------------------
-- 6. Convex Log-Variance Shrinkage Envelope Within [min, max] (Section 4.2)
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

-- ---------------------------------------------------------------------------
-- 7. Working Precision-Combination Contraction (Proposition 3(iii))
-- ---------------------------------------------------------------------------

private theorem rat_div_pos (a b : Rat) (ha : 0 < a) (hb : 0 < b) : 0 < a / b := by
  have hb_ne : b ≠ 0 := by grind
  have hbm : (a / b) * b = a := Rat.div_mul_cancel hb_ne
  by_cases h : 0 < a / b
  · exact h
  · have hle : a / b ≤ 0 := by grind
    have hnn : 0 ≤ -(a / b) := by grind
    have hmp : 0 ≤ (-(a / b)) * b := Rat.mul_nonneg hnn (by grind)
    grind

private theorem rat_div_nonneg (a b : Rat) (ha : 0 ≤ a) (hb : 0 < b) : 0 ≤ a / b := by
  have hb_ne : b ≠ 0 := by grind
  have hbm : (a / b) * b = a := Rat.div_mul_cancel hb_ne
  by_cases h : 0 ≤ a / b
  · exact h
  · have hlt : a / b < 0 := by grind
    have hpos : 0 < -(a / b) := by grind
    have hmp : 0 < (-(a / b)) * b := Rat.mul_pos hpos hb
    grind

theorem working_precision_variance_contraction
    (vp ve : Rat) (hvp : 0 < vp) (hve : 0 < ve) :
    let vpost := (vp * ve) / (vp + ve)
    1 / (1 / vp + 1 / ve) = vpost ∧
    0 < vpost ∧ vpost < vp ∧ vpost < ve := by
  dsimp only
  have hsum : 0 < vp + ve := by grind
  have hvp_ne : vp ≠ 0 := by grind
  have hve_ne : ve ≠ 0 := by grind
  have hsum_ne : vp + ve ≠ 0 := by grind
  have hprod_pos : 0 < vp * ve := Rat.mul_pos hvp hve
  have hprod_ne : vp * ve ≠ 0 := by grind
  have hprec : 1 / vp + 1 / ve = (vp + ve) / (vp * ve) := by
    have h1 : (1 / vp) * vp = 1 := Rat.div_mul_cancel hvp_ne
    have h2 : (1 / ve) * ve = 1 := Rat.div_mul_cancel hve_ne
    have hmul : (1 / vp + 1 / ve) * (vp * ve) = vp + ve := by
      calc
        (1 / vp + 1 / ve) * (vp * ve)
          = ((1 / vp) * vp) * ve + ((1 / ve) * ve) * vp := by grind
        _ = 1 * ve + 1 * vp := by rw [h1, h2]
        _ = vp + ve := by grind
    calc
      1 / vp + 1 / ve = ((1 / vp + 1 / ve) * (vp * ve)) / (vp * ve) := (Rat.mul_div_cancel hprod_ne).symm
      _ = (vp + ve) / (vp * ve) := by rw [hmul]
  have heq : 1 / (1 / vp + 1 / ve) = (vp * ve) / (vp + ve) := by
    rw [hprec]
    have hfrac_pos : 0 < (vp + ve) / (vp * ve) := rat_div_pos (vp + ve) (vp * ve) hsum hprod_pos
    have hfrac_ne : (vp + ve) / (vp * ve) ≠ 0 := by grind
    have h1 : (vp * ve) / (vp + ve) * (vp + ve) = vp * ve := Rat.div_mul_cancel hsum_ne
    have h2 : (vp + ve) / (vp * ve) * (vp * ve) = vp + ve := Rat.div_mul_cancel hprod_ne
    have hmul_scale :
        ((vp * ve) / (vp + ve) * ((vp + ve) / (vp * ve))) * ((vp + ve) * (vp * ve))
          = 1 * ((vp + ve) * (vp * ve)) := by
      calc
        ((vp * ve) / (vp + ve) * ((vp + ve) / (vp * ve))) * ((vp + ve) * (vp * ve))
          = ((vp * ve) / (vp + ve) * (vp + ve)) * ((vp + ve) / (vp * ve) * (vp * ve)) := by grind
        _ = (vp * ve) * (vp + ve) := by rw [h1, h2]
        _ = 1 * ((vp + ve) * (vp * ve)) := by grind
    have hsp_ne : (vp + ve) * (vp * ve) ≠ 0 := by
      have hp := Rat.mul_pos hsum hprod_pos
      grind
    have hmul : (vp * ve) / (vp + ve) * ((vp + ve) / (vp * ve)) = 1 := by
      calc
        (vp * ve) / (vp + ve) * ((vp + ve) / (vp * ve))
          = (((vp * ve) / (vp + ve) * ((vp + ve) / (vp * ve))) * ((vp + ve) * (vp * ve)))
              / ((vp + ve) * (vp * ve)) := (Rat.mul_div_cancel hsp_ne).symm
        _ = (1 * ((vp + ve) * (vp * ve))) / ((vp + ve) * (vp * ve)) := by rw [hmul_scale]
        _ = 1 := Rat.mul_div_cancel hsp_ne
    calc
      1 / ((vp + ve) / (vp * ve))
        = (((vp * ve) / (vp + ve)) * ((vp + ve) / (vp * ve))) / ((vp + ve) / (vp * ve)) := by rw [hmul]
      _ = (vp * ve) / (vp + ve) := Rat.mul_div_cancel hfrac_ne
  have hpos_post : 0 < (vp * ve) / (vp + ve) := rat_div_pos (vp * ve) (vp + ve) hprod_pos hsum
  have hlt_vp : (vp * ve) / (vp + ve) < vp := by
    have h1 : ((vp * ve) / (vp + ve)) * (vp + ve) = vp * ve := Rat.div_mul_cancel hsum_ne
    have hmul : (vp - (vp * ve) / (vp + ve)) * (vp + ve) = vp * vp := by
      calc
        (vp - (vp * ve) / (vp + ve)) * (vp + ve)
          = vp * (vp + ve) - ((vp * ve) / (vp + ve)) * (vp + ve) := by grind
        _ = vp * (vp + ve) - vp * ve := by rw [h1]
        _ = vp * vp := by grind
    have hdiff : vp - (vp * ve) / (vp + ve) = (vp * vp) / (vp + ve) := by
      calc
        vp - (vp * ve) / (vp + ve) = ((vp - (vp * ve) / (vp + ve)) * (vp + ve)) / (vp + ve) := (Rat.mul_div_cancel hsum_ne).symm
        _ = (vp * vp) / (vp + ve) := by rw [hmul]
    have hgt : 0 < (vp * vp) / (vp + ve) := rat_div_pos (vp * vp) (vp + ve) (Rat.mul_pos hvp hvp) hsum
    grind
  have hlt_ve : (vp * ve) / (vp + ve) < ve := by
    have h1 : ((vp * ve) / (vp + ve)) * (vp + ve) = vp * ve := Rat.div_mul_cancel hsum_ne
    have hmul : (ve - (vp * ve) / (vp + ve)) * (vp + ve) = ve * ve := by
      calc
        (ve - (vp * ve) / (vp + ve)) * (vp + ve)
          = ve * (vp + ve) - ((vp * ve) / (vp + ve)) * (vp + ve) := by grind
        _ = ve * (vp + ve) - vp * ve := by rw [h1]
        _ = ve * ve := by grind
    have hdiff : ve - (vp * ve) / (vp + ve) = (ve * ve) / (vp + ve) := by
      calc
        ve - (vp * ve) / (vp + ve) = ((ve - (vp * ve) / (vp + ve)) * (vp + ve)) / (vp + ve) := (Rat.mul_div_cancel hsum_ne).symm
        _ = (ve * ve) / (vp + ve) := by rw [hmul]
    have hgt : 0 < (ve * ve) / (vp + ve) := rat_div_pos (ve * ve) (vp + ve) (Rat.mul_pos hve hve) hsum
    grind
  exact ⟨heq, hpos_post, hlt_vp, hlt_ve⟩

-- ---------------------------------------------------------------------------
-- 8. 2D Hypervolume Perturbation Algebraic Bound (Theorem 2)
-- ---------------------------------------------------------------------------

theorem hv_2d_perturbation_bound
    (W1 W2 e1 e2 : Rat) (he1 : 0 ≤ e1) (he2 : 0 ≤ e2) :
    W1 * W2 - (W1 - e1) * (W2 - e2) = W2 * e1 + W1 * e2 - e1 * e2 ∧
    W1 * W2 - (W1 - e1) * (W2 - e2) ≤ W2 * e1 + W1 * e2 := by
  have hprod : 0 ≤ e1 * e2 := Rat.mul_nonneg he1 he2
  have hid : W1 * W2 - (W1 - e1) * (W2 - e2) = W2 * e1 + W1 * e2 - e1 * e2 := by
    grind
  exact ⟨hid, by grind⟩

-- ---------------------------------------------------------------------------
-- 9. Exact Integer-Floor Inequality for Stage-1 Optimal r0* = 3 (Prop 1)
-- ---------------------------------------------------------------------------

theorem stage1_integer_rep_ratio_strict (q s : Nat) (hq : 1 ≤ q) (hs : s ≤ 2) :
    (3 * q + s) / 2 < 3 * q := by
  omega

-- Verify zero extra axioms beyond standard Lean core
#print axioms uk_rank1_sherman_morrison_identity
#print axioms total_sse_scaling_conservation
#print axioms cauchy_schwarz_amgm_blend_bound
#print axioms one_sided_hybrid_monotonicity
#print axioms chance_margin_error_decomposition
#print axioms convex_pooling_bounds
#print axioms working_precision_variance_contraction
#print axioms hv_2d_perturbation_bound
#print axioms stage1_integer_rep_ratio_strict

end SHetMOO
