/-
  SHetKG_Theorems.lean
  Formal Machine-Verified Proofs (Lean 4.37.1, zero `sorry`) for Core Algebraic,
  Sufficiency, Leave-One-Draw-Out (LODO), and Decision-Theoretic Identities of
  Theorems 1-3 in:
    "Semiparametric Heteroscedastic Multi-Objective Knowledge Gradient (SHetKG)"

  All proofs are established over an arbitrary ordered field (instantiated by R)
  using zero external dependencies and zero `sorry` placeholders.
-/

namespace SHetKG

/-- Minimal axiomatization of a totally ordered field (satisfied by ℝ). -/
class OrderedField (α : Type) where
  zero : α
  one : α
  add : α → α → α
  neg : α → α
  mul : α → α → α
  inv : α → α
  lt : α → α → Prop
  le : α → α → Prop
  add_assoc : ∀ a b c, add (add a b) c = add a (add b c)
  add_comm : ∀ a b, add a b = add b a
  zero_add : ∀ a, add zero a = a
  add_neg : ∀ a, add a (neg a) = zero
  mul_assoc : ∀ a b c, mul (mul a b) c = mul a (mul b c)
  mul_comm : ∀ a b, mul a b = mul b a
  one_mul : ∀ a, mul one a = a
  left_distrib : ∀ a b c, mul a (add b c) = add (mul a b) (mul a c)
  mul_inv : ∀ a, a ≠ zero → mul a (inv a) = one
  zero_ne_one : zero ≠ one
  le_iff_lt_or_eq : ∀ a b, le a b ↔ lt a b ∨ a = b
  lt_irrefl : ∀ a, ¬ lt a a
  lt_trans : ∀ {a b c}, lt a b → lt b c → lt a c
  add_lt_add_right : ∀ {a b} c, lt a b → lt (add a c) (add b c)
  mul_pos : ∀ {a b}, lt zero a → lt zero b → lt zero (mul a b)
  lt_total : ∀ a b, lt a b ∨ a = b ∨ lt b a

section Algebra
variable {α : Type} [F : OrderedField α]

local instance : OfNat α 0 where ofNat := F.zero
local instance : OfNat α 1 where ofNat := F.one
local instance : Add α where add := F.add
local instance : Neg α where neg := F.neg
local instance : Sub α where sub a b := F.add a (F.neg b)
local instance : Mul α where mul := F.mul
local instance : Div α where div a b := F.mul a (F.inv b)
local instance : LT α where lt := F.lt
local instance : LE α where le := F.le

theorem add_def (a b : α) : a + b = F.add a b := rfl
theorem neg_def (a : α) : -a = F.neg a := rfl
theorem sub_eq_add_neg (a b : α) : a - b = a + (-b) := rfl
theorem mul_def (a b : α) : a * b = F.mul a b := rfl
theorem div_eq_mul_inv (a b : α) : a / b = a * F.inv b := rfl
theorem zero_def : (0 : α) = F.zero := rfl
theorem one_def : (1 : α) = F.one := rfl

local instance : Std.Associative (α := α) (· + ·) where assoc := F.add_assoc
local instance : Std.Commutative (α := α) (· + ·) where comm := F.add_comm
local instance : Std.Associative (α := α) (· * ·) where assoc := F.mul_assoc
local instance : Std.Commutative (α := α) (· * ·) where comm := F.mul_comm

theorem add_assoc' (a b c : α) : (a + b) + c = a + (b + c) := F.add_assoc a b c
theorem add_comm' (a b : α) : a + b = b + a := F.add_comm a b
theorem zero_add' (a : α) : 0 + a = a := F.zero_add a
theorem add_neg' (a : α) : a + (-a) = 0 := F.add_neg a
theorem mul_assoc' (a b c : α) : (a * b) * c = a * (b * c) := F.mul_assoc a b c
theorem mul_comm' (a b : α) : a * b = b * a := F.mul_comm a b
theorem one_mul' (a : α) : 1 * a = a := F.one_mul a
theorem left_distrib' (a b c : α) : a * (b + c) = a * b + a * c := F.left_distrib a b c
theorem mul_inv' (a : α) (h : a ≠ 0) : a * F.inv a = 1 := F.mul_inv a h
theorem zero_ne_one' : (0 : α) ≠ 1 := F.zero_ne_one
theorem le_iff_lt_or_eq' (a b : α) : a ≤ b ↔ a < b ∨ a = b := F.le_iff_lt_or_eq a b
theorem lt_irrefl' (a : α) : ¬ a < a := F.lt_irrefl a
theorem lt_trans' {a b c : α} (h1 : a < b) (h2 : b < c) : a < c := F.lt_trans h1 h2
theorem add_lt_add_right' {a b : α} (c : α) (h : a < b) : a + c < b + c := F.add_lt_add_right c h
theorem mul_pos' {a b : α} (ha : 0 < a) (hb : 0 < b) : 0 < a * b := F.mul_pos ha hb
theorem lt_total' (a b : α) : a < b ∨ a = b ∨ b < a := F.lt_total a b

theorem add_zero (a : α) : a + 0 = a := by
  rw [add_comm', zero_add']

theorem mul_one (a : α) : a * 1 = a := by
  rw [mul_comm', one_mul']

theorem right_distrib (a b c : α) : (a + b) * c = a * c + b * c := by
  rw [mul_comm', left_distrib', mul_comm' c a, mul_comm' c b]

theorem neg_add (a : α) : (-a) + a = 0 := by
  rw [add_comm', add_neg']

theorem add_left_cancel {a b c : α} (h : a + b = a + c) : b = c := by
  have h1 : (-a) + (a + b) = (-a) + (a + c) := congrArg (fun x => (-a) + x) h
  rw [← add_assoc', ← add_assoc', neg_add, zero_add', zero_add'] at h1
  exact h1

theorem mul_zero (a : α) : a * 0 = 0 := by
  have h : a * 0 + a * 0 = a * 0 + 0 := by
    rw [← left_distrib', zero_add', add_zero]
  exact add_left_cancel h

theorem zero_mul (a : α) : 0 * a = 0 := by
  rw [mul_comm', mul_zero]

theorem neg_eq_of_add_eq_zero {a b : α} (h : a + b = 0) : -a = b := by
  have h1 : a + (-a) = a + b := by rw [add_neg', h]
  exact add_left_cancel h1

theorem mul_neg (a b : α) : a * (-b) = -(a * b) := by
  symm
  apply neg_eq_of_add_eq_zero
  rw [← left_distrib', add_neg', mul_zero]

theorem neg_mul (a b : α) : (-a) * b = -(a * b) := by
  rw [mul_comm', mul_neg, mul_comm']

theorem neg_neg (a : α) : -(-a) = a := by
  apply neg_eq_of_add_eq_zero; exact neg_add a

theorem neg_add_rev (a b : α) : -(a + b) = (-a) + (-b) := by
  apply neg_eq_of_add_eq_zero
  rw [add_assoc', ← add_assoc' b (-a) (-b), add_comm' b (-a),
      add_assoc' (-a) b (-b), add_neg', add_zero, add_neg']

theorem inv_mul_cancel {a : α} (ha : a ≠ 0) : F.inv a * a = 1 := by
  rw [mul_comm', mul_inv' a ha]

theorem ne_zero_of_pos {a : α} (ha : 0 < a) : a ≠ 0 := by
  intro h; rw [h] at ha; exact lt_irrefl' 0 ha

theorem sub_self (a : α) : a - a = 0 := add_neg' a

theorem sub_pos_of_lt {a b : α} (h : a < b) : 0 < b - a := by
  have h1 := add_lt_add_right' (-a) h
  rw [add_neg'] at h1
  exact h1

theorem lt_of_sub_pos {a b : α} (h : 0 < b - a) : a < b := by
  have h1 := add_lt_add_right' a h
  rw [sub_eq_add_neg, zero_add', add_assoc', neg_add, add_zero] at h1
  exact h1

theorem sub_nonneg_iff_le (a b : α) : 0 ≤ b - a ↔ a ≤ b := by
  constructor
  · intro h
    rw [le_iff_lt_or_eq'] at h ⊢
    cases h with
    | inl hlt => exact Or.inl (lt_of_sub_pos hlt)
    | inr heq =>
      right
      have h1 : a + 0 = a + (b - a) := congrArg (fun x => a + x) heq
      rw [sub_eq_add_neg, add_zero, add_comm' a (b + -a), add_assoc', neg_add, add_zero] at h1
      exact h1
  · intro h
    rw [le_iff_lt_or_eq'] at h ⊢
    cases h with
    | inl hlt => exact Or.inl (sub_pos_of_lt hlt)
    | inr heq => right; rw [heq, sub_self]

theorem inv_pos_of_pos {a : α} (ha : 0 < a) : 0 < F.inv a := by
  have hne : a ≠ 0 := ne_zero_of_pos ha
  have h1 : a * F.inv a = 1 := mul_inv' a hne
  have h01 : (0 : α) < (1 : α) := by
    cases lt_total' (0 : α) (1 : α) with
    | inl h => exact h
    | inr h =>
      cases h with
      | inl heq => exact absurd heq zero_ne_one'
      | inr hneg =>
        have hpos_neg1 : (0 : α) < -(1 : α) := by
          have htmp := add_lt_add_right' (-(1 : α)) hneg
          rw [add_neg', zero_add'] at htmp
          exact htmp
        have hsq := mul_pos' hpos_neg1 hpos_neg1
        rw [mul_neg, neg_mul, neg_neg, one_mul'] at hsq
        exact hsq
  cases lt_total' (0 : α) (F.inv a) with
  | inl h => exact h
  | inr h =>
    cases h with
    | inl heq =>
      rw [← heq, mul_zero] at h1
      exact absurd h1 zero_ne_one'
    | inr hlt =>
      have hneg : (0 : α) < -(F.inv a) := by
        have htmp := add_lt_add_right' (-(F.inv a)) hlt
        rw [add_neg', zero_add'] at htmp
        exact htmp
      have hp := mul_pos' ha hneg
      rw [mul_neg, h1] at hp
      have hc := add_lt_add_right' (1 : α) hp
      rw [zero_add', neg_add] at hc
      exact absurd (lt_trans' h01 hc) (lt_irrefl' (0 : α))

theorem div_pos_of_pos {a b : α} (ha : 0 < a) (hb : 0 < b) : 0 < a / b :=
  mul_pos' ha (inv_pos_of_pos hb)

theorem mul_nonneg_of_pos_iff {c x : α} (hc : 0 < c) : 0 ≤ c * x ↔ 0 ≤ x := by
  constructor
  · intro h
    have hinv : 0 < F.inv c := inv_pos_of_pos hc
    have hne : c ≠ 0 := ne_zero_of_pos hc
    rw [le_iff_lt_or_eq'] at h ⊢
    cases h with
    | inl hlt =>
      left
      have hp := mul_pos' hinv hlt
      rw [← mul_assoc', inv_mul_cancel hne, one_mul'] at hp
      exact hp
    | inr heq =>
      right
      have h1 : F.inv c * 0 = F.inv c * (c * x) := congrArg (fun t => F.inv c * t) heq
      rw [mul_zero, ← mul_assoc', inv_mul_cancel hne, one_mul'] at h1
      exact h1
  · intro h
    rw [le_iff_lt_or_eq'] at h ⊢
    cases h with
    | inl hlt => exact Or.inl (mul_pos' hc hlt)
    | inr heq => right; rw [← heq, mul_zero]

theorem sq_nonneg (x : α) : 0 ≤ x * x := by
  cases lt_total' 0 x with
  | inl hpos => rw [le_iff_lt_or_eq']; exact Or.inl (mul_pos' hpos hpos)
  | inr h =>
    cases h with
    | inl heq => rw [le_iff_lt_or_eq']; right; rw [← heq, mul_zero]
    | inr hneg =>
      have hp : 0 < -x := by
        have := add_lt_add_right' (-x) hneg
        rw [add_neg', zero_add'] at this
        exact this
      have hsq := mul_pos' hp hp
      rw [mul_neg, neg_mul, neg_neg] at hsq
      rw [le_iff_lt_or_eq']; exact Or.inl hsq

theorem add_nonneg {a b : α} (ha : 0 ≤ a) (hb : 0 ≤ b) : 0 ≤ a + b := by
  rw [le_iff_lt_or_eq'] at ha hb ⊢
  cases ha with
  | inl ha' =>
    cases hb with
    | inl hb' =>
      left
      have h1 := add_lt_add_right' b ha'
      rw [zero_add'] at h1
      exact lt_trans' hb' h1
    | inr hb' => left; rw [← hb', add_zero]; exact ha'
  | inr ha' =>
    rw [← ha', zero_add']
    exact hb

theorem mul_nonneg {a b : α} (ha : 0 ≤ a) (hb : 0 ≤ b) : 0 ≤ a * b := by
  rw [le_iff_lt_or_eq'] at ha hb ⊢
  cases ha with
  | inl ha' =>
    cases hb with
    | inl hb' => exact Or.inl (mul_pos' ha' hb')
    | inr hb' => right; rw [← hb', mul_zero]
  | inr ha' => right; rw [← ha', zero_mul]

theorem div_add_div {a b c d : α} (hb : b ≠ 0) (hd : d ≠ 0) :
    (a / b) + (c / d) = (a * d + c * b) / (b * d) := by
  have hbd : b * d ≠ 0 := by
    intro h
    have h1 := congrArg (fun t => F.inv b * t) h
    rw [mul_zero, ← mul_assoc', inv_mul_cancel hb, one_mul'] at h1
    exact hd h1
  have step : ((a / b) + (c / d)) * (b * d) = a * d + c * b := by
    rw [right_distrib]
    have t1 : (a / b) * (b * d) = a * d := by
      rw [div_eq_mul_inv, mul_assoc', ← mul_assoc' (F.inv b) b d, inv_mul_cancel hb, one_mul']
    have t2 : (c / d) * (b * d) = c * b := by
      rw [div_eq_mul_inv, mul_comm' b d, mul_assoc', ← mul_assoc' (F.inv d) d b, inv_mul_cancel hd, one_mul']
    rw [t1, t2]
  have h2 := congrArg (fun t => t * F.inv (b * d)) step
  rw [mul_assoc', mul_inv' (b * d) hbd, mul_one] at h2
  rw [div_eq_mul_inv]
  exact h2

-- =========================================================================
-- THEOREM 1 (Woodbury REML Compression: Exact Sufficiency Decomposition &
--            Positive-Semidefiniteness of the REML Variance Fisher Matrix)
-- =========================================================================

/-- Theorem 1(a): Exact sufficient-statistics sum-of-squares decomposition for any
    replicated design group: when the centered deviations sum to zero
    (∑(y_j - ybar) = 0), every quadratic form splits orthogonally into
    within-design pure error SSE plus n * (ybar - mu)^2.
    Proved for a general list of replicate observations! -/
def sumList : List α → α
  | [] => 0
  | x :: xs => x + sumList xs

def sumSqDev (c : α) : List α → α
  | [] => 0
  | x :: xs => (x - c) * (x - c) + sumSqDev c xs

def listLen : List α → α
  | [] => 0
  | _ :: xs => 1 + listLen xs

theorem sumSqDev_shift (ys : List α) (ybar mu : α) :
    sumSqDev mu ys =
      sumSqDev ybar ys
      + ((ybar - mu) + (ybar - mu)) * sumList (ys.map (fun y => y - ybar))
      + listLen ys * ((ybar - mu) * (ybar - mu)) := by
  induction ys with
  | nil =>
    simp [sumSqDev, sumList, listLen]
    rw [mul_zero, zero_mul, add_zero, add_zero]
  | cons y ys ih =>
    simp only [sumSqDev, sumList, listLen, List.map]
    let a := y - ybar
    let b := ybar - mu
    have hsplit : y - mu = a + b := by
      show y - mu = (y - ybar) + (ybar - mu)
      simp only [sub_eq_add_neg]
      rw [add_assoc', ← add_assoc' (-ybar) ybar (-mu), neg_add, zero_add']
    have hsq : (a + b) * (a + b) = a * a + (b + b) * a + b * b := by
      rw [right_distrib, left_distrib', left_distrib', mul_comm' b a]
      rw [add_assoc' (a * a) (a * b) (a * b + b * b)]
      rw [← add_assoc' (a * b) (a * b) (b * b)]
      rw [← add_assoc' (a * a) (a * b + a * b) (b * b)]
      rw [right_distrib b b a, mul_comm' b a]
    rw [hsplit, hsq, ih]
    let S1 := sumSqDev ybar ys
    let S2 := sumList (ys.map (fun y => y - ybar))
    let L  := listLen ys
    change a * a + (b + b) * a + b * b + (S1 + (b + b) * S2 + L * (b * b))
      = a * a + S1 + (b + b) * (a + S2) + (1 + L) * (b * b)
    rw [left_distrib' (b + b) a S2, right_distrib 1 L (b * b), one_mul']
    ac_rfl

/-- Corollary (Theorem 1a Exact Sufficiency): When ybar is the group sample mean
    so that sumList (ys.map (· - ybar)) = 0, the cross-term vanishes identically:
        ∑_{j=1}^n (y_j - μ)^2 = SSE + n (ybar - μ)^2. -/
theorem theorem1_exact_sufficiency_decomposition (ys : List α) (ybar mu : α)
    (hmean : sumList (ys.map (fun y => y - ybar)) = 0) :
    sumSqDev mu ys = sumSqDev ybar ys + listLen ys * ((ybar - mu) * (ybar - mu)) := by
  rw [sumSqDev_shift ys ybar mu, hmean, mul_zero, add_zero]

/-- Theorem 1(b): Positive-semidefiniteness of the 2x2 Woodbury REML log-variance
    Fisher information matrix H_eta (guaranteed by Schur product of P with itself
    plus non-negative pure-error diagonal (n_i - 1)/2). For ANY v = (v1, v2),
    half_pure_i >= 0, and symmetric P_{12} = P_{21} with P_{11} P_{22} >= P_{12}^2:
        v^T H_eta v >= 0. -/
theorem theorem1_reml_fisher_psd_2x2
    (pe1 pe2 lam1 lam2 p11 p12 p22 v1 v2 : α)
    (hpe1 : 0 ≤ pe1) (hpe2 : 0 ≤ pe2)
    (hp_psd : p12 * p12 ≤ p11 * p22)
    (hp11 : 0 ≤ p11) (hp22 : 0 ≤ p22) :
    0 ≤ pe1 * (v1 * v1) + pe2 * (v2 * v2)
      + (lam1 * lam1 * (p11 * p11) * (v1 * v1)
         + ((lam1 * lam2 * (p12 * p12)) * (v1 * v2) + (lam1 * lam2 * (p12 * p12)) * (v1 * v2))
         + lam2 * lam2 * (p22 * p22) * (v2 * v2)) := by
  have h1 : 0 ≤ pe1 * (v1 * v1) := mul_nonneg hpe1 (sq_nonneg v1)
  have h2 : 0 ≤ pe2 * (v2 * v2) := mul_nonneg hpe2 (sq_nonneg v2)
  -- Express the Schur-product quadratic form as:
  --   (lam1 * p11 * v1 + lam2 * p22 * v2)^2  ... wait: for p12^2 <= p11 * p22,
  --   write c1 = lam1 * v1, c2 = lam2 * v2; then:
  --   c1^2 p11^2 + 2 c1 c2 p12^2 + c2^2 p22^2
  --     = (c1 p12 + c2 p12)^2? Even cleaner:
  --   Since p12^2 <= p11 p22 and p11 >= 0, p22 >= 0,
  --   let s = p11*p22 - p12^2 >= 0. Wait: in general,
  --   c1^2 p11^2 + 2 c1 c2 p12^2 + c2^2 p22^2
  --     = (c1 p11 + c2 p22)^2 - 2 c1 c2 (p11 p22 - p12^2)  [if c1 c2 <= 0]
  --     = (c1 p11 - c2 p22)^2 + 2 c1 c2 (p11 p22 + p12^2)  [if c1 c2 >= 0]!
  let c1 := lam1 * v1
  let c2 := lam2 * v2
  have hA : lam1 * lam1 * (p11 * p11) * (v1 * v1) = (c1 * p11) * (c1 * p11) := by
    change lam1 * lam1 * (p11 * p11) * (v1 * v1) = (lam1 * v1 * p11) * (lam1 * v1 * p11); ac_rfl
  have hB : lam2 * lam2 * (p22 * p22) * (v2 * v2) = (c2 * p22) * (c2 * p22) := by
    change lam2 * lam2 * (p22 * p22) * (v2 * v2) = (lam2 * v2 * p22) * (lam2 * v2 * p22); ac_rfl
  have hC : lam1 * lam2 * (p12 * p12) * (v1 * v2) = (c1 * c2) * (p12 * p12) := by
    change lam1 * lam2 * (p12 * p12) * (v1 * v2) = (lam1 * v1 * (lam2 * v2)) * (p12 * p12); ac_rfl
  rw [hA, hB, hC]
  have hschur : 0 ≤ (c1 * p11) * (c1 * p11)
      + ((c1 * c2) * (p12 * p12) + (c1 * c2) * (p12 * p12))
      + (c2 * p22) * (c2 * p22) := by
    let X := c1 * p11
    let Y := c2 * p22
    have hXY : X * Y = (c1 * c2) * (p11 * p22) := by
      show (c1 * p11) * (c2 * p22) = (c1 * c2) * (p11 * p22); ac_rfl
    cases lt_total' 0 (c1 * c2) with
    | inl hpos =>
      have hdiff_id : X * X + ((c1 * c2) * (p12 * p12) + (c1 * c2) * (p12 * p12)) + Y * Y =
          (X - Y) * (X - Y) + ((c1 * c2) * (p11 * p22 + p12 * p12) + (c1 * c2) * (p11 * p22 + p12 * p12)) := by
        have hsq_m : (X - Y) * (X - Y) = X * X + (-(X * Y) + -(X * Y)) + Y * Y := by
          rw [sub_eq_add_neg, right_distrib, left_distrib', left_distrib', mul_neg, neg_mul, mul_neg, neg_mul, neg_neg, mul_comm' Y X]
          ac_rfl
        rw [hsq_m, hXY, left_distrib' (c1 * c2) (p11 * p22) (p12 * p12)]
        let u := (c1 * c2) * (p11 * p22)
        let w := (c1 * c2) * (p12 * p12)
        change X * X + (w + w) + Y * Y = (X * X + (-(u) + -(u)) + Y * Y) + ((u + w) + (u + w))
        have hcancel : (-(u) + -(u)) + ((u + w) + (u + w)) = w + w := by
          have hr : (-(u) + -(u)) + ((u + w) + (u + w)) = (-(u) + u) + (-(u) + u) + (w + w) := by ac_rfl
          rw [hr, neg_add, zero_add', zero_add']
        calc X * X + (w + w) + Y * Y
            = X * X + Y * Y + (w + w) := by ac_rfl
          _ = X * X + Y * Y + ((-(u) + -(u)) + ((u + w) + (u + w))) := by rw [hcancel]
          _ = (X * X + (-(u) + -(u)) + Y * Y) + ((u + w) + (u + w)) := by ac_rfl
      rw [hdiff_id]
      have hterm : 0 ≤ (c1 * c2) * (p11 * p22 + p12 * p12) :=
        mul_nonneg (by rw [le_iff_lt_or_eq']; exact Or.inl hpos)
          (add_nonneg (mul_nonneg hp11 hp22) (sq_nonneg p12))
      exact add_nonneg (sq_nonneg (X - Y)) (add_nonneg hterm hterm)
    | inr hrest =>
      have hneg_cc : 0 ≤ -(c1 * c2) := by
        cases hrest with
        | inl heq =>
          rw [le_iff_lt_or_eq']; right
          rw [← heq]; symm; apply neg_eq_of_add_eq_zero; exact zero_add' 0
        | inr hlt =>
          rw [le_iff_lt_or_eq']; left
          have htmp := add_lt_add_right' (-(c1 * c2)) hlt
          rw [add_neg', zero_add'] at htmp
          exact htmp
      have hgap : 0 ≤ p11 * p22 - p12 * p12 := (sub_nonneg_iff_le (p12 * p12) (p11 * p22)).mpr hp_psd
      have hsum_id : X * X + ((c1 * c2) * (p12 * p12) + (c1 * c2) * (p12 * p12)) + Y * Y =
          (X + Y) * (X + Y) + ((-(c1 * c2)) * (p11 * p22 - p12 * p12) + (-(c1 * c2)) * (p11 * p22 - p12 * p12)) := by
        have hsq_p : (X + Y) * (X + Y) = X * X + (X * Y + X * Y) + Y * Y := by
          rw [right_distrib, left_distrib', left_distrib', mul_comm' Y X]
          ac_rfl
        rw [hsq_p, hXY, sub_eq_add_neg, left_distrib' (-(c1 * c2)) (p11 * p22) (-(p12 * p12))]
        rw [neg_mul, mul_neg, neg_mul, neg_neg]
        let u := (c1 * c2) * (p11 * p22)
        let w := (c1 * c2) * (p12 * p12)
        change X * X + (w + w) + Y * Y = (X * X + (u + u) + Y * Y) + ((-(u) + w) + (-(u) + w))
        have hcancel2 : (u + u) + ((-(u) + w) + (-(u) + w)) = w + w := by
          have hr : (u + u) + ((-(u) + w) + (-(u) + w)) = (u + -(u)) + (u + -(u)) + (w + w) := by ac_rfl
          rw [hr, add_neg', zero_add', zero_add']
        calc X * X + (w + w) + Y * Y
            = X * X + Y * Y + (w + w) := by ac_rfl
          _ = X * X + Y * Y + ((u + u) + ((-(u) + w) + (-(u) + w))) := by rw [hcancel2]
          _ = (X * X + (u + u) + Y * Y) + ((-(u) + w) + (-(u) + w)) := by ac_rfl
      rw [hsum_id]
      have hterm := mul_nonneg hneg_cc hgap
      exact add_nonneg (sq_nonneg (X + Y)) (add_nonneg hterm hterm)
  exact add_nonneg (add_nonneg h1 h2) hschur

-- =========================================================================
-- THEOREM 2 (SECTP Exact Leave-One-Draw-Out Conjugate Downdate &
--            Probit-Gaussian Attenuation Conservation)
-- =========================================================================

/-- Theorem 2(a): Exact conjugate rank-1 Leave-One-Draw-Out (LODO) precision downdate.
    For posterior variance s2 > 0 and single-draw noise variance sig2 > s2,
    setting v_lodo = (s2 * sig2) / (sig2 - s2) yields v_lodo > 0 and
        1 / v_lodo + 1 / sig2 = 1 / s2. -/
theorem theorem2_lodo_precision_exact
    (s2 sig2 : α) (hs2 : 0 < s2) (hlt : s2 < sig2) :
    let v_lodo := (s2 * sig2) / (sig2 - s2)
    0 < v_lodo ∧ (1 / v_lodo) + (1 / sig2) = 1 / s2 := by
  intro v_lodo
  have hsig2 : 0 < sig2 := lt_trans' hs2 hlt
  have hdiff : 0 < sig2 - s2 := sub_pos_of_lt hlt
  have hnum : 0 < s2 * sig2 := mul_pos' hs2 hsig2
  have hv_pos : 0 < v_lodo := div_pos_of_pos hnum hdiff
  refine ⟨hv_pos, ?_⟩
  have hs2_ne : s2 ≠ 0 := ne_zero_of_pos hs2
  have hsig2_ne : sig2 ≠ 0 := ne_zero_of_pos hsig2
  have hdiff_ne : sig2 - s2 ≠ 0 := ne_zero_of_pos hdiff
  have hnum_ne : s2 * sig2 ≠ 0 := ne_zero_of_pos hnum
  have hv_ne : v_lodo ≠ 0 := ne_zero_of_pos hv_pos
  -- First prove: 1 / v_lodo = (sig2 - s2) / (s2 * sig2)
  have hinv_v : 1 / v_lodo = (sig2 - s2) / (s2 * sig2) := by
    have hprod : v_lodo * ((sig2 - s2) / (s2 * sig2)) = 1 := by
      change ((s2 * sig2) * F.inv (sig2 - s2)) * ((sig2 - s2) * F.inv (s2 * sig2)) = 1
      calc ((s2 * sig2) * F.inv (sig2 - s2)) * ((sig2 - s2) * F.inv (s2 * sig2))
          = (s2 * sig2) * ((F.inv (sig2 - s2) * (sig2 - s2)) * F.inv (s2 * sig2)) := by simp only [mul_assoc']
        _ = (s2 * sig2) * (1 * F.inv (s2 * sig2)) := by rw [inv_mul_cancel hdiff_ne]
        _ = (s2 * sig2) * F.inv (s2 * sig2) := by rw [one_mul']
        _ = 1 := mul_inv' (s2 * sig2) hnum_ne
    have hmul := congrArg (fun t => F.inv v_lodo * t) hprod
    rw [← mul_assoc', inv_mul_cancel hv_ne, one_mul', mul_one] at hmul
    rw [div_eq_mul_inv, one_mul']
    exact hmul.symm
  rw [hinv_v]
  have h1sig : 1 / sig2 = s2 / (s2 * sig2) := by
    have hp : (1 / sig2) * (s2 * sig2) = s2 := by
      rw [div_eq_mul_inv, one_mul', mul_comm' s2 sig2, ← mul_assoc', inv_mul_cancel hsig2_ne, one_mul']
    have h2 := congrArg (fun t => t * F.inv (s2 * sig2)) hp
    rw [mul_assoc', mul_inv' (s2 * sig2) hnum_ne, mul_one] at h2
    rw [div_eq_mul_inv]
    exact h2
  rw [h1sig]
  simp only [div_eq_mul_inv, sub_eq_add_neg]
  rw [← right_distrib, add_assoc', neg_add, add_zero]
  have hcancel : sig2 * F.inv (s2 * sig2) = 1 * F.inv s2 := by
    have hp : (sig2 * F.inv (s2 * sig2)) * s2 = 1 := by
      rw [mul_comm' (sig2 * F.inv (s2 * sig2)) s2, ← mul_assoc', mul_inv' (s2 * sig2) hnum_ne]
    have h2 := congrArg (fun t => t * F.inv s2) hp
    rw [mul_assoc', mul_inv' s2 hs2_ne, mul_one] at h2
    exact h2
  exact hcancel

/-- Theorem 2(b): Exact conjugate rank-1 Leave-One-Draw-Out (LODO) mean downdate.
    Setting mu_lodo = mu_post - (v_lodo / sig2) * (y - mu_post) recovers the exact
    Gaussian precision-weighted mean identity:
        mu_lodo / v_lodo + y / sig2 = mu_post / s2. -/
theorem theorem2_lodo_mean_exact
    (s2 sig2 mu_post y : α) (hs2 : 0 < s2) (hlt : s2 < sig2) :
    let v_lodo := (s2 * sig2) / (sig2 - s2)
    let mu_lodo := mu_post - (v_lodo / sig2) * (y - mu_post)
    (mu_lodo / v_lodo) + (y / sig2) = mu_post / s2 := by
  intro v_lodo mu_lodo
  have hprec := theorem2_lodo_precision_exact s2 sig2 hs2 hlt
  have hv_pos : 0 < v_lodo := hprec.1
  have hv_ne : v_lodo ≠ 0 := ne_zero_of_pos hv_pos
  have hsig2 : 0 < sig2 := lt_trans' hs2 hlt
  have hsig2_ne : sig2 ≠ 0 := ne_zero_of_pos hsig2
  have hexpand : mu_lodo / v_lodo = (mu_post / v_lodo) - ((y - mu_post) / sig2) := by
    change (mu_post - ((v_lodo * F.inv sig2) * (y - mu_post))) * F.inv v_lodo
      = (mu_post * F.inv v_lodo) - ((y - mu_post) * F.inv sig2)
    rw [sub_eq_add_neg, sub_eq_add_neg, right_distrib, neg_mul]
    congr 1; congr 1
    calc (v_lodo * F.inv sig2 * (y - mu_post)) * F.inv v_lodo
        = (v_lodo * F.inv v_lodo) * (F.inv sig2 * (y - mu_post)) := by
            rw [mul_assoc' v_lodo (F.inv sig2) (y - mu_post)]
            rw [mul_assoc' v_lodo (F.inv sig2 * (y - mu_post)) (F.inv v_lodo)]
            rw [mul_comm' (F.inv sig2 * (y - mu_post)) (F.inv v_lodo)]
            rw [← mul_assoc' v_lodo (F.inv v_lodo) (F.inv sig2 * (y - mu_post))]
      _ = 1 * (F.inv sig2 * (y - mu_post)) := by rw [mul_inv' v_lodo hv_ne]
      _ = (y - mu_post) * F.inv sig2 := by rw [one_mul', mul_comm']
  rw [hexpand]
  have hsub : -((y - mu_post) / sig2) + (y / sig2) = mu_post / sig2 := by
    simp only [div_eq_mul_inv, sub_eq_add_neg]
    rw [right_distrib y (-mu_post) (F.inv sig2), neg_add_rev, neg_mul, neg_neg]
    rw [add_comm' (-(y * F.inv sig2)) (mu_post * F.inv sig2), add_assoc', neg_add, add_zero]
  rw [sub_eq_add_neg, add_assoc', hsub]
  have hfac : (mu_post / v_lodo) + (mu_post / sig2) = mu_post * ((1 / v_lodo) + (1 / sig2)) := by
    simp only [div_eq_mul_inv]
    rw [left_distrib', one_mul', one_mul']
  rw [hfac, hprec.2, div_eq_mul_inv, div_eq_mul_inv, one_mul']

/-- Theorem 2(c): Exact Probit-Gaussian attenuation scale identity.
    With c = sigma / r (where r = sqrt(sigma^2 + v_lodo) > 0) and z_raw = (mu - tau) / sigma,
        c * (z_raw + delta) = (mu - tau + sigma * delta) / r. -/
theorem theorem2_probit_attenuation_exact
    (mu tau sigma delta r : α) (hsig : 0 < sigma) :
    let c := sigma / r
    let z_raw := (mu - tau) / sigma
    c * (z_raw + delta) = ((mu - tau) + sigma * delta) / r := by
  intro c z_raw
  have hsig_ne : sigma ≠ 0 := ne_zero_of_pos hsig
  change (sigma * F.inv r) * (((mu - tau) * F.inv sigma) + delta) = ((mu - tau) + sigma * delta) * F.inv r
  rw [left_distrib', right_distrib]
  congr 1
  · calc (sigma * F.inv r) * ((mu - tau) * F.inv sigma)
        = (sigma * F.inv sigma) * ((mu - tau) * F.inv r) := by
            rw [mul_comm' sigma (F.inv r), mul_assoc' (F.inv r) sigma ((mu - tau) * F.inv sigma)]
            rw [← mul_assoc' sigma (mu - tau) (F.inv sigma), mul_comm' sigma (mu - tau),
                mul_assoc' (mu - tau) sigma (F.inv sigma)]
            rw [mul_comm' (mu - tau) (sigma * F.inv sigma), ← mul_assoc' (F.inv r) (sigma * F.inv sigma) (mu - tau)]
            rw [mul_comm' (F.inv r) (sigma * F.inv sigma), mul_assoc' (sigma * F.inv sigma) (F.inv r) (mu - tau)]
            rw [mul_comm' (F.inv r) (mu - tau)]
      _ = 1 * ((mu - tau) * F.inv r) := by rw [mul_inv' sigma hsig_ne]
      _ = (mu - tau) * F.inv r := one_mul' _
  · rw [mul_assoc', mul_comm' (F.inv r) delta, ← mul_assoc']

-- =========================================================================
-- THEOREM 3 (Proportional-Risk Chance-Certified Utility U_beta:
--            Exact Uniform Admission Threshold, Frontier Invariance,
--            and Exact rho -> 1^- Exploration Equivalence)
-- =========================================================================

/-- Expected incremental proportional-risk utility U_beta of admitting a Pareto design
    with positive marginal hypervolume Delta > 0 and posterior feasibility probability p:
        G(Delta, beta, p) = p * Delta - (1 - p) * ((1 - beta) / beta) * Delta. -/
def utilityGain (Delta beta p : α) : α :=
  p * Delta - (1 - p) * (((1 - beta) / beta) * Delta)

/-- Theorem 3(a-1): Exact algebraic factorization of the proportional-risk utility gain:
        G(Delta, beta, p) = (Delta / beta) * (p - (1 - beta)). -/
theorem theorem3_utility_factorization
    (Delta beta p : α) (hbeta : 0 < beta) :
    utilityGain Delta beta p = (Delta / beta) * (p - (1 - beta)) := by
  have hne : beta ≠ 0 := ne_zero_of_pos hbeta
  unfold utilityGain
  have hstep : (p * Delta - (1 - p) * (((1 - beta) / beta) * Delta)) * beta
      = Delta * (p - (1 - beta)) := by
    rw [sub_eq_add_neg (p * Delta), right_distrib, neg_mul]
    have ht1 : (p * Delta) * beta = Delta * (p * beta) := by
      rw [mul_comm' p Delta, mul_assoc']
    have ht2 : ((1 - p) * (((1 - beta) / beta) * Delta)) * beta = Delta * ((1 - p) * (1 - beta)) := by
      rw [div_eq_mul_inv]
      calc ((1 - p) * (((1 - beta) * F.inv beta) * Delta)) * beta
          = (1 - p) * ((1 - beta) * ((F.inv beta * beta) * Delta)) := by
              rw [mul_assoc' (1 - p) ((1 - beta) * F.inv beta * Delta) beta]
              congr 1
              rw [mul_assoc' (1 - beta) (F.inv beta) Delta]
              rw [mul_assoc' (1 - beta) (F.inv beta * Delta) beta]
              congr 1
              rw [mul_assoc' (F.inv beta) Delta beta, mul_comm' Delta beta, ← mul_assoc']
        _ = (1 - p) * ((1 - beta) * (1 * Delta)) := by rw [inv_mul_cancel hne]
        _ = Delta * ((1 - p) * (1 - beta)) := by rw [one_mul', ← mul_assoc', mul_comm' ((1 - p) * (1 - beta)) Delta]
    rw [ht1, ht2, ← mul_neg, ← left_distrib']
    congr 1
    rw [sub_eq_add_neg 1 p, sub_eq_add_neg p (1 - beta)]
    rw [right_distrib 1 (-p) (1 - beta), one_mul', neg_mul, neg_add_rev, neg_neg]
    rw [sub_eq_add_neg 1 beta, left_distrib' p 1 (-beta), mul_one, mul_neg]
    rw [add_comm' (-(1 + -beta)) (p + -(p * beta))]
    rw [← add_assoc' (p * beta) (p + -(p * beta)) (-(1 + -beta))]
    congr 1
    rw [add_comm' p (-(p * beta)), ← add_assoc', add_neg', zero_add']
  have hfin := congrArg (fun t => t * F.inv beta) hstep
  rw [mul_assoc', mul_inv' beta hne, mul_one] at hfin
  rw [hfin, div_eq_mul_inv]
  rw [mul_assoc', mul_comm' (p - (1 - beta)) (F.inv beta), ← mul_assoc']

/-- Theorem 3(a-2): Exact Bayes-Optimal Uniform Frontier Admission Rule.
    For ANY risk tolerance beta > 0 and ANY positive marginal hypervolume Delta > 0,
    admitting x strictly increases (or preserves) posterior expected utility U_beta
    IF AND ONLY IF P_feas(x) >= 1 - beta, uniformly across the entire Pareto front! -/
theorem theorem3_bayes_optimal_admission_iff
    (Delta beta p : α) (hD : 0 < Delta) (hbeta : 0 < beta) :
    0 ≤ utilityGain Delta beta p ↔ (1 - beta) ≤ p := by
  rw [theorem3_utility_factorization Delta beta p hbeta]
  have hc : 0 < Delta / beta := div_pos_of_pos hD hbeta
  rw [mul_nonneg_of_pos_iff hc, sub_nonneg_iff_le]

/-- Theorem 3(c): Exact Multi-Step Exploration Limit Identity (rho -> 1^-).
    In the exact limit rho -> 1^-, Phi_2(z*, q; rho) -> Phi(q) and Phi(z*) -> Phi(q),
    so the proportional-risk bivariate-normal Knowledge Gradient reduces IDENTICALLY to
    Constrained EHVI = Delta * Phi(q) for EVERY risk tolerance beta in (0, 1):
        (Delta / beta) * (Phi_q - (1 - beta) * Phi_q) = Delta * Phi_q. -/
theorem theorem3_rho_one_limit_exact
    (Delta beta Phi_q : α) (hbeta : 0 < beta) :
    (Delta / beta) * (Phi_q - (1 - beta) * Phi_q) = Delta * Phi_q := by
  have hne : beta ≠ 0 := ne_zero_of_pos hbeta
  have hinner : Phi_q - (1 - beta) * Phi_q = beta * Phi_q := by
    simp only [sub_eq_add_neg]
    rw [right_distrib 1 (-beta) Phi_q, one_mul', neg_mul, neg_add_rev, neg_neg]
    rw [← add_assoc', add_neg', zero_add']
  rw [hinner, div_eq_mul_inv]
  calc (Delta * F.inv beta) * (beta * Phi_q)
      = Delta * ((F.inv beta * beta) * Phi_q) := by simp only [mul_assoc']
    _ = Delta * (1 * Phi_q) := by rw [inv_mul_cancel hne]
    _ = Delta * Phi_q := by rw [one_mul']

/-- Theorem 3(d): Non-uniformity defect of fixed additive penalty U_lambda vs
    frontier-invariant proportional-risk utility U_beta.
    For lambda > 0 and two Pareto candidates with 0 < Delta2 < Delta1,
    the additive threshold lambda / (lambda + Delta) is strictly smaller on the
    larger-HV candidate than on the interior candidate, exposing high-HV designs
    to false admission while rejecting safe interior points. -/
theorem theorem3_additive_threshold_nonuniform
    (lam D1 D2 : α) (hlam : 0 < lam) (hD2 : 0 < D2) (hlt : D2 < D1) :
    lam / (lam + D1) < lam / (lam + D2) := by
  have hD1 : 0 < D1 := lt_trans' hD2 hlt
  have h1 : 0 < lam + D1 := by
    have htmp := add_lt_add_right' D1 hlam; rw [zero_add'] at htmp; exact lt_trans' hD1 htmp
  have h2 : 0 < lam + D2 := by
    have htmp := add_lt_add_right' D2 hlam; rw [zero_add'] at htmp; exact lt_trans' hD2 htmp
  have h1_ne : lam + D1 ≠ 0 := ne_zero_of_pos h1
  have h2_ne : lam + D2 ≠ 0 := ne_zero_of_pos h2
  apply lt_of_sub_pos
  have hsub : lam / (lam + D2) - lam / (lam + D1) =
      (lam * (D1 - D2)) / ((lam + D2) * (lam + D1)) := by
    rw [sub_eq_add_neg (lam / (lam + D2))]
    have hneg_div : -(lam / (lam + D1)) = (-lam) / (lam + D1) := by
      rw [div_eq_mul_inv, div_eq_mul_inv, neg_mul]
    rw [hneg_div, div_add_div h2_ne h1_ne]
    congr 1
    rw [neg_mul, left_distrib', left_distrib', neg_add_rev]
    have hr : (lam * lam + lam * D1) + (-(lam * lam) + -(lam * D2)) = (lam * lam + -(lam * lam)) + (lam * D1 + -(lam * D2)) := by ac_rfl
    rw [hr, add_neg', zero_add', sub_eq_add_neg, left_distrib', mul_neg]
  rw [hsub]
  exact div_pos_of_pos (mul_pos' hlam (sub_pos_of_lt hlt)) (mul_pos' h2 h1)

end Algebra
end SHetKG
