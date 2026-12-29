import Init

/-! Finite, denominator-cleared identities for SCAP-HetKG.
Counts are unscaled. The units for observations, area and probability can
be chosen independently. All comparisons are in exact arithmetic. -/

namespace SCAP

variable {ι κ : Type}

def total (xs : List ι) (f : ι → Int) : Int :=
  match xs with
  | [] => 0
  | i :: is => f i + total is f

theorem sumAdd (xs : List ι) (f g : ι → Int) :
    total xs (fun i => f i + g i) = total xs f + total xs g := by
  induction xs with
  | nil => rfl
  | cons i is ih =>
    rw [total, ih, total, total, Int.add_assoc, Int.add_left_comm (g i), ← Int.add_assoc]

theorem sumSub (xs : List ι) (f g : ι → Int) :
    total xs (fun i => f i - g i) = total xs f - total xs g := by
  induction xs with
  | nil => rfl
  | cons i is ih =>
    rw [total, ih, total, total]
    simp only [Int.sub_eq_add_neg, Int.neg_add, Int.add_assoc, Int.add_left_comm]

theorem sumMul (xs : List ι) (f : ι → Int) (a : Int) :
    total xs (fun i => a * f i) = a * total xs f := by
  induction xs with
  | nil => exact (Int.mul_zero a).symm
  | cons i is ih => rw [total, ih, total, Int.mul_add]

theorem sumRight (xs : List ι) (f : ι → Int) (a : Int) :
    total xs (fun i => f i * a) = total xs f * a := by
  induction xs with
  | nil => exact (Int.zero_mul a).symm
  | cons i is ih => rw [total, ih, total, Int.add_mul]

theorem sumConst (xs : List ι) (a : Int) :
    total xs (fun _ => a) = (xs.length : Int) * a := by
  induction xs with
  | nil => exact (Int.zero_mul _).symm
  | cons i is ih =>
    rw [total, ih, List.length_cons, Int.natCast_succ, Int.add_mul, Int.one_mul, Int.add_comm]

theorem sumSwap (xs : List ι) (ys : List κ) (f : ι → κ → Int) :
    total xs (fun i => total ys (f i)) = total ys (fun j => total xs (fun i => f i j)) := by
  induction xs with
  | nil => rw [total]; simp only [total, sumConst, Int.mul_zero]
  | cons i is ih => simp only [total, ih, sumAdd]

theorem sumLe (xs : List ι) {f g : ι → Int} (h : ∀ i ∈ xs, f i ≤ g i) :
    total xs f ≤ total xs g := by
  induction xs with
  | nil => exact Int.le_refl _
  | cons i is ih =>
    obtain ⟨hi, ht⟩ := List.forall_mem_cons.mp h
    exact Int.add_le_add hi (ih ht)

theorem sumNN (xs : List ι) {f : ι → Int} (h : ∀ i ∈ xs, 0 ≤ f i) : 0 ≤ total xs f := by
  have ht := sumLe xs (f := fun _ => 0) h
  rwa [sumConst, Int.mul_zero] at ht

def mag (a : Int) : Int := a.natAbs

theorem magPos {a : Int} (ha : 0 ≤ a) : mag a = a := Int.natAbs_of_nonneg ha

theorem magFlip (a b : Int) : mag (a-b) = mag (b-a) := by
  unfold mag
  rw [← Int.neg_sub, Int.natAbs_neg]

theorem magAdd (a b : Int) : mag (a+b) ≤ mag a + mag b := by
  unfold mag
  rw [← Int.natCast_add]
  exact Int.ofNat_le.mpr (Int.natAbs_add_le _ _)

theorem magMul {k : Int} (hk : 0 ≤ k) (a : Int) : mag (k*a) = k*mag a := by
  unfold mag
  rw [Int.natAbs_mul, Int.natCast_mul, Int.natAbs_of_nonneg hk]

theorem magLe {a b d : Int} (h : a ≤ b+d) (h' : b ≤ a+d) : mag (a-b) ≤ d := by
  rcases Int.le_total b a with ha | hb
  · rw [magPos (Int.sub_nonneg_of_le ha)]
    exact Int.sub_left_le_of_le_add h
  · rw [magFlip, magPos (Int.sub_nonneg_of_le hb)]
    exact Int.sub_left_le_of_le_add h'

theorem move {a b d : Int} (h : mag (a-b) ≤ d) : a ≤ b+d :=
  Int.le_add_of_sub_left_le (Int.le_trans Int.le_natAbs h)

/-! ### 1. Within-site compression and reference projection -/

theorem squareDiff (a b : Int) :
    (a-b)*(a-b) = (a*a+b*b) - (a*b+b*a) := by
  rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
  simp only [Int.sub_eq_add_neg, Int.neg_add, Int.neg_neg,
    Int.add_assoc, Int.add_comm, Int.add_left_comm]

theorem crossEq {a b c d : Int} (h : a+d = c+b) : a-b = c-d := by
  rw [Int.sub_eq_iff_eq_add, Int.add_comm (c-d), ← Int.add_sub_assoc, Int.add_comm b, ← h,
    Int.add_sub_cancel]

/-- n times the centered SSE, without rounding the empirical mean. -/
def centered (n s q : Int) : Int := n*q - s*s

theorem compressed_quadratic_decomposition (ys : List Int) (μ : Int) :
    let n : Int := ys.length
    let s := total ys id
    let q := total ys (fun y => y*y)
    n * total ys (fun y => (y-μ)*(y-μ)) = centered n s q + (s-n*μ)*(s-n*μ) := by
  dsimp only
  have expand : (fun y : Int => (y-μ)*(y-μ)) =
      fun y => y*y+μ*μ-(id y*μ+μ*id y) := funext fun y => squareDiff y μ
  rw [expand, sumSub, sumAdd, sumAdd, sumConst, sumRight, sumMul, squareDiff,
      centered, Int.mul_sub, Int.mul_add, ← Int.add_sub_assoc, ← Int.add_assoc,
      Int.sub_add_cancel]
  simp only [Int.mul_add, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm]

/-- The two input means u,v are represented in a common exact unit.
The raw sums are n*u and m*v, the sums of squares are q and r.
The left side is the pooled SSE times n+m. -/
theorem welford_block_sse_identity (n m : Nat) (u v q r : Int) :
    centered (n+m : Int) (n*u+m*v) (q+r) =
    ((n : Int)+m)*((q-n*(u*u))+(r-m*(v*v))) + (n : Int)*m*((v-u)*(v-u)) := by
  have h : ((n : Int)+m)*(n*(u*u)+m*(v*v)) - (n*u+m*v)*(n*u+m*v) =
      (n : Int)*m*((v-u)*(v-u)) := by
    rw [squareDiff, Int.mul_sub]
    apply crossEq
    simp only [Int.mul_add, Int.add_mul, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm,
      Int.add_assoc, Int.add_comm, Int.add_left_comm]
  have e : (q-n*(u*u))+(r-m*(v*v)) = q+r-(n*(u*u)+m*(v*v)) := by
    simp only [Int.sub_eq_add_neg, Int.neg_add, Int.add_assoc, Int.add_left_comm]
  rw [centered, e, ← h, Int.mul_sub, ← Int.add_sub_assoc, Int.sub_add_cancel]

/-- A column of the cross-covariance after the Gram solve.
Take A = Q B, U = K A. For coefficient numerator b and denominator d,
the regularized normal equation is (AᵀU + γI)b = d Aᵀy. -/
def pairing (rows : List ι) (a y : ι → Int) := total rows fun i => a i * y i

theorem projection_leakage (rows : List ι) (cols : List κ)
    (A U : ι → κ → Int) (y : ι → Int) (b : κ → Int) (d γ : Int) (j : κ)
    (solve : total cols (fun l => pairing rows (fun i => A i j) (fun i => U i l) * b l)
      + γ * b j = d * pairing rows (fun i => A i j) y) :
    pairing rows (fun i => A i j) (fun i => d*y i - total cols (fun l => U i l * b l)) =
      γ * b j := by
  have h : total rows (fun i => A i j * total cols (fun l => U i l * b l)) =
      total cols (fun l => pairing rows (fun i => A i j) (fun i => U i l) * b l) := by
    simp only [pairing, ← sumMul, ← sumRight, Int.mul_assoc]
    rw [sumSwap rows]
  unfold pairing
  simp only [Int.mul_sub, sumSub, h, Int.mul_left_comm (A _ j) d, sumMul]
  unfold pairing at solve
  rw [← solve, Int.add_comm]
  exact Int.add_sub_cancel _ _

theorem orthogonal_projection_zero_leakage (rows : List ι) (cols : List κ)
    (A U : ι → κ → Int) (y : ι → Int) (b : κ → Int) (d : Int) (_hd : 0 < d)
    (solve : ∀ j ∈ cols, total cols (fun l =>
      pairing rows (fun i => A i j) (fun i => U i l) * b l) =
      d * pairing rows (fun i => A i j) y) :
    ∀ j ∈ cols, pairing rows (fun i => A i j)
      (fun i => d*y i - total cols (fun l => U i l * b l)) = 0 := by
  intro j hj
  have h := projection_leakage rows cols A U y b d 0 j (by
    rw [Int.zero_mul, Int.add_zero, solve j hj])
  rwa [Int.zero_mul] at h

/-! ### 2. Fresh contrasts and bounded site blends -/

theorem magTotal (xs : List ι) (f : ι → Int) :
    mag (total xs f) ≤ total xs (fun i => mag (f i)) := by
  induction xs with
  | nil => exact Int.le_refl _
  | cons i is ih => exact Int.le_trans (magAdd _ _) (Int.add_le_add_left ih _)

theorem splitError (a b c d : Int) : (a+b)-(c+d) = (a-c)+(b-d) := by
  simp only [Int.sub_eq_add_neg, Int.neg_add, Int.add_assoc, Int.add_left_comm]

theorem fresh_block_shrinkage_error_bound
    (blocks : List ι) (k T v : ι → Int) (target osc D center M weight : Int)
    (hk : ∀ i ∈ blocks, 0 ≤ k i) (hw : 0 ≤ weight)
    (hv : ∀ i ∈ blocks, mag (v i-target) ≤ osc)
    (hd : mag (total blocks (fun i => T i - k i * v i)) ≤ D)
    (hm : mag (center-target) ≤ M) :
    mag ((total blocks T + weight*center) - (total blocks k + weight)*target) ≤
      total blocks k * osc + D + weight*M := by
  have drift : mag (total blocks (fun i => k i * (v i-target))) ≤ total blocks k * osc := by
    apply Int.le_trans (magTotal _ _)
    rw [← sumRight]
    apply sumLe
    intro i hi
    rw [magMul (hk i hi)]
    exact Int.mul_le_mul_of_nonneg_left (hv i hi) (hk i hi)
  have split : total blocks T - total blocks k * target =
      total blocks (fun i => k i * (v i-target)) + total blocks (fun i => T i-k i*v i) := by
    simp only [Int.mul_sub, sumSub, sumRight]
    rw [Int.add_comm, ← Int.add_sub_assoc, Int.sub_add_cancel]
  rw [Int.add_mul, splitError, split, ← Int.mul_sub]
  apply Int.le_trans (magAdd _ _)
  apply Int.add_le_add (Int.le_trans (magAdd _ _) (Int.add_le_add drift hd))
  rw [magMul hw]
  exact Int.mul_le_mul_of_nonneg_left hm hw

theorem section10a_site_blend_error_bound (k weight direct shared target : Int)
    (hk : 0 ≤ k) (hw : 0 ≤ weight) :
    mag ((k*direct + weight*shared) - (k+weight)*target) ≤
      k*mag (direct-target) + weight*mag (shared-target) := by
  rw [Int.add_mul, splitError, ← Int.mul_sub, ← Int.mul_sub, ← magMul hk, ← magMul hw]
  exact magAdd _ _

theorem section10a_mean_blend_error_bound (n : Nat) (sample gp μ : Int) :
    mag ((n*sample + 16*gp) - ((n : Int)+16)*μ) ≤
      n*mag (sample-μ) + 16*mag (gp-μ) :=
  section10a_site_blend_error_bound _ _ _ _ _ (Int.natCast_nonneg n) (by decide)

/-! ### 3. Physical margin and the two decisions of the guard -/

theorem margin_lipschitz_sqrt_and_floor (a b : Int) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    mag (a-b)*mag (a-b) ≤ mag (a*a-b*b) ∧
    ∀ s : Int, 0 < s → s ≤ a → s ≤ b → 2*s*mag (a-b) ≤ mag (a*a-b*b) := by
  have factor : a*a-b*b = (a+b)*(a-b) := by
    rw [Int.mul_sub, Int.add_mul, Int.add_mul, Int.mul_comm b a,
      Int.add_comm (a*b) (b*b), Int.add_sub_add_right]
  have h : mag (a-b) ≤ a+b := by
    apply magLe
    · exact Int.le_trans (Int.le_add_of_nonneg_right hb) (Int.le_add_of_nonneg_left hb)
    · exact Int.le_trans (Int.le_add_of_nonneg_left ha) (Int.le_add_of_nonneg_left ha)
  rw [factor, magMul (Int.add_nonneg ha hb)]
  refine ⟨Int.mul_le_mul_of_nonneg_right h (Int.natCast_nonneg _), ?_⟩
  intro s _ hsa hsb
  rw [show (2 : Int) = 1+1 by rfl, Int.add_mul, Int.one_mul]
  exact Int.mul_le_mul_of_nonneg_right (Int.add_le_add hsa hsb) (Int.natCast_nonneg _)

theorem section11_site_guard_soundness (rate truth radius alpha : Int)
    (good : mag (rate-truth) ≤ radius) :
    (rate+radius ≤ alpha → truth ≤ alpha) ∧
    (alpha < rate-radius → alpha < truth) := by
  have upper := move good
  rw [magFlip] at good
  exact ⟨fun h => Int.le_trans (move good) h,
    fun h => Int.lt_of_lt_of_le h (Int.sub_right_le_of_le_add upper)⟩

/-! ### Architecture I. Outside option, binary labels and the linear minimum -/

def peak (xs : List ι) (f : ι → Int) : Int :=
  match xs with
  | [] => 0
  | i :: is => max (f i) (peak is f)

theorem peakNN (xs : List ι) (f : ι → Int) : 0 ≤ peak xs f := by
  induction xs with
  | nil => exact Int.le_refl _
  | cons i is ih => exact Int.le_trans ih (Int.le_max_right _ _)

theorem peakLe {xs : List ι} {f : ι → Int} {b : Int}
    (hb : 0 ≤ b) (h : ∀ i ∈ xs, f i ≤ b) : peak xs f ≤ b := by
  induction xs with
  | nil => exact hb
  | cons i is ih =>
    obtain ⟨hi, ht⟩ := List.forall_mem_cons.mp h
    exact Int.max_le.mpr ⟨hi, ih ht⟩

theorem lePeak {xs : List ι} (f : ι → Int) {i : ι} (hi : i ∈ xs) : f i ≤ peak xs f := by
  induction xs with
  | nil => cases hi
  | cons j js ih =>
    rcases List.mem_cons.mp hi with rfl | ht
    · exact Int.le_max_left _ _
    · exact Int.le_trans (ih ht) (Int.le_max_right _ _)

theorem leSum {xs : List ι} {f : ι → Int} (h : ∀ i, 0 ≤ f i)
    {i : ι} (hi : i ∈ xs) : f i ≤ total xs f := by
  induction xs with
  | nil => cases hi
  | cons j js ih =>
    rcases List.mem_cons.mp hi with rfl | ht
    · exact Int.le_add_of_nonneg_right (sumNN js fun l _ => h l)
    · exact Int.le_trans (ih ht) (Int.le_add_of_nonneg_left (h j))

/-- D is the probability denominator, c the admission numerator, D-c the
density denominator. F is an unscaled bit. xs lists the sites covering one cell. -/
theorem architecture1_pointwise_density_change_and_binary_identity
    (xs : List ι) (D c : Int) (_hD : 0 < D) (_hc : 0 ≤ c) (_hb : c < D)
    (F p : ι → Int) (bits : ∀ i ∈ xs, F i = 0 ∨ F i = 1)
    (prob : ∀ i ∈ xs, 0 ≤ p i ∧ p i ≤ D) :
    (∀ i ∈ xs, max 0 (D*F i - p i) = F i * (D-p i)) ∧
    peak xs (fun i => D*F i-c) - peak xs (fun i => p i-c) ≤
      total xs (fun i => max 0 (D*F i-p i)) := by
  constructor
  · intro i hi
    rcases bits i hi with h | h
    · rw [h, Int.mul_zero, Int.zero_mul, Int.zero_sub,
        Int.max_eq_left (Int.neg_nonpos_of_nonneg (prob i hi).1)]
    · rw [h, Int.mul_one, Int.one_mul, Int.max_eq_right (Int.sub_nonneg_of_le (prob i hi).2)]
  · have hn : ∀ i, 0 ≤ max 0 (D*F i-p i) := fun _ => Int.le_max_left _ _
    apply Int.sub_left_le_of_le_add
    apply peakLe (Int.add_nonneg (peakNN _ _) (sumNN xs fun i _ => hn i))
    intro i hi
    apply Int.le_trans _ (Int.add_le_add (lePeak (fun j => p j-c) hi) (leSum hn hi))
    apply Int.le_add_of_sub_left_le
    rw [Int.sub_eq_add_neg (a := D*F i), Int.sub_eq_add_neg (a := p i), Int.add_sub_add_right]
    exact Int.le_max_right _ _

theorem convex_subgradient_optimality_gap (axes : List ι) (g n y : ι → Int)
    (J : (ι → Int) → Int)
    (subgradient : J n + pairing axes g (fun i => y i - n i) ≤ J y) :
    J n - J y ≤ pairing axes g n - pairing axes g y := by
  unfold pairing at *
  simp only [Int.mul_sub, sumSub] at subgradient
  apply Int.sub_left_le_of_le_add
  apply Int.le_trans _ (Int.add_le_add_right subgradient _)
  rw [Int.add_assoc, ← Int.neg_sub, Int.add_left_neg, Int.add_zero]
  exact Int.le_refl _
/-- A unit grid has its origin at the reference corner. -/
def grid (X Y : Nat) (f : Nat → Nat → Int) :=
  total (List.range Y) fun y => total (List.range X) fun x => f x y

theorem gridLe {X Y : Nat} {f g : Nat → Nat → Int} (h : ∀ x y, f x y ≤ g x y) :
    grid X Y f ≤ grid X Y g :=
  sumLe _ fun y _ => sumLe _ fun x _ => h x y

theorem gridConst (X Y : Nat) (a : Int) : grid X Y (fun _ _ => a) = a * (X*Y : Int) := by
  simp only [grid, sumConst, List.length_range, Int.mul_assoc, Int.mul_comm]

def field (xs : List ι) (w h q : ι → Int) (x y : Nat) :=
  peak xs fun i => if (x : Int) < w i ∧ (y : Int) < h i then q i else 0

def area (X Y : Nat) (xs : List ι) (w h : ι → Int) :=
  grid X Y (field xs w h (fun _ => 1))

def row (xs : List ι) (w h : ι → Int) (y : Nat) :=
  peak xs (fun i => if (y : Int) < h i then w i else 0)

theorem inPeak {xs : List ι} {f : ι → Int} {a : Int} (ha : 0 ≤ a)
    (h : a < peak xs f) : ∃ i ∈ xs, a < f i := by
  induction xs with
  | nil => exact False.elim (Int.not_lt_of_ge ha h)
  | cons i is ih =>
    by_cases hi : a < f i
    · exact ⟨i, List.mem_cons_self, hi⟩
    have htail : a < peak is f := by
      apply Int.lt_of_not_ge
      intro ht
      exact Int.not_le_of_gt h (Int.max_le.mpr ⟨Int.not_lt.mp hi, ht⟩)
    obtain ⟨j, hj, hj'⟩ := ih htail
    exact ⟨j, List.mem_cons.mpr (.inr hj), hj'⟩

theorem fieldHit {xs : List ι} {w h q : ι → Int} {x y : Nat} {i : ι}
    (hi : i ∈ xs) (hit : (x : Int) < w i ∧ (y : Int) < h i) :
    q i ≤ field xs w h q x y := by
  have hv := lePeak (fun j => if (x : Int) < w j ∧ (y : Int) < h j then q j else 0) hi
  rwa [ite_eq_left hit] at hv

theorem fieldBound (xs : List ι) (w h : ι → Int) (x y : Nat) :
    field xs w h (fun _ => 1) x y ≤ 1 := by
  apply peakLe (by decide)
  intro i _
  split
  · exact Int.le_refl _
  · decide

theorem rowHit (xs : List ι) (w h : ι → Int) (x y : Nat) :
    field xs w h (fun _ => 1) x y = if (x : Int) < row xs w h y then 1 else 0 := by
  by_cases hx : (x : Int) < row xs w h y
  · rw [ite_eq_left hx]
    apply Int.le_antisymm (fieldBound _ _ _ _ _)
    obtain ⟨i, hi, hx'⟩ := inPeak (Int.natCast_nonneg x) hx
    by_cases hy : (y : Int) < h i
    · rw [ite_eq_left hy] at hx'
      exact fieldHit hi ⟨hx', hy⟩
    · rw [ite_eq_right hy] at hx'
      exact False.elim (Int.not_lt_of_ge (Int.natCast_nonneg x) hx')
  · rw [ite_eq_right hx]
    apply Int.le_antisymm _ (peakNN _ _)
    apply peakLe (Int.le_refl _)
    intro i hi
    have miss : ¬((x : Int) < w i ∧ (y : Int) < h i) := by
      intro hit
      have hrow := lePeak (fun j => if (y : Int) < h j then w j else 0) hi
      rw [ite_eq_left hit.2] at hrow
      exact hx (Int.lt_of_lt_of_le hit.1 hrow)
    rw [ite_eq_right miss]
    exact Int.le_refl _

theorem sumRangeStep (n : Nat) (f : Nat → Int) :
    total (List.range n.succ) f = total (List.range n) f + f n := by
  rw [List.range_succ]
  generalize List.range n = xs
  induction xs with
  | nil => simp only [List.nil_append, total, Int.add_zero, Int.zero_add]
  | cons i is ih => rw [List.cons_append, total, ih, total, Int.add_assoc]

theorem countRow (X : Nat) (a : Int) (ha : 0 ≤ a) (hb : a ≤ X) :
    total (List.range X) (fun x => if (x : Int) < a then 1 else 0) = a := by
  have bound : a.toNat ≤ X := Int.ofNat_le.mp (by rwa [Int.toNat_of_nonneg ha])
  clear hb
  induction bound with
  | refl =>
    have one : total (List.range a.toNat) (fun x => if (x : Int) < a then 1 else 0) =
        total (List.range a.toNat) (fun _ => 1) := by
      apply Int.le_antisymm
      · apply sumLe
        intro i _
        split <;> decide
      · apply sumLe
        intro i hi
        have ht := Int.ofNat_lt.mpr (List.mem_range.mp hi)
        rw [Int.toNat_of_nonneg ha] at ht
        rw [ite_eq_left ht]
        exact Int.le_refl _
    rw [one, sumConst, List.length_range, Int.toNat_of_nonneg ha, Int.mul_one]
  | step hb ih =>
    have full := Int.ofNat_le.mpr hb
    rw [Int.toNat_of_nonneg ha] at full
    rw [sumRangeStep, ih, ite_eq_right (Int.not_lt_of_ge full), Int.add_zero]

theorem areaRows (X Y : Nat) (xs : List ι) (w h : ι → Int)
    (hw : ∀ i ∈ xs, w i ≤ X) :
    area X Y xs w h = total (List.range Y) (row xs w h) := by
  unfold area grid
  apply congrArg (total (List.range Y))
  funext y
  simp only [rowHit]
  apply countRow _ _ (peakNN _ _)
  apply peakLe (Int.natCast_nonneg _)
  intro i hi
  split
  · exact hw i hi
  · exact Int.natCast_nonneg _

theorem areaSwap (X Y : Nat) (xs : List ι) (w h : ι → Int) :
    area X Y xs w h = area Y X xs h w := by
  unfold area grid
  rw [sumSwap]
  simp only [field, and_comm]

theorem widthShift (X Y : Nat) (xs : List ι) (w w' h : ι → Int)
    (hw : ∀ i ∈ xs, w i ≤ X) (hw' : ∀ i ∈ xs, w' i ≤ X)
    {e : Int} (he : 0 ≤ e) (err : ∀ i ∈ xs, w i ≤ w' i+e) :
    area X Y xs w h ≤ area X Y xs w' h + Y*e := by
  have hc := sumConst (List.range Y) e
  rw [List.length_range] at hc
  rw [areaRows X Y xs w h hw, areaRows X Y xs w' h hw', ← hc, ← sumAdd]
  apply sumLe
  intro y _
  have hn : 0 ≤ row xs w' h y + e := Int.add_nonneg (peakNN _ _) he
  apply peakLe hn
  intro i hi
  by_cases active : (y : Int) < h i
  · have r := lePeak (fun j => if (y : Int) < h j then w' j else 0) hi
    rw [ite_eq_left active] at r
    rw [ite_eq_left active]
    exact Int.le_trans (err i hi) (Int.add_le_add_right r _)
  · rw [ite_eq_right active]
    exact hn

/-- Only upper bounds on side lengths are needed. A nonpositive side
automatically gives an empty rectangle. -/
def Fits (X Y : Nat) (xs : List ι) (w h : ι → Int) :=
  (∀ i ∈ xs, w i ≤ X) ∧ (∀ i ∈ xs, h i ≤ Y)

theorem areaShift (X Y : Nat) (xs : List ι) (w h w' h' : ι → Int)
    (box : Fits X Y xs w h) (box' : Fits X Y xs w' h') {e : Int} (he : 0 ≤ e)
    (err : ∀ i ∈ xs, w i ≤ w' i+e ∧ h i ≤ h' i+e) :
    area X Y xs w h ≤ area X Y xs w' h' + ((X : Int)+Y)*e := by
  have step := widthShift Y X xs h h' w' box.2 box'.2 he (fun i hi => (err i hi).2)
  rw [areaSwap, areaSwap Y X xs h' w'] at step
  rw [Int.add_mul, ← Int.add_assoc]
  exact Int.le_trans (widthShift X Y xs w w' h box.1 box'.1 he (fun i hi => (err i hi).1))
    (Int.add_le_add_right step _)

theorem grid_union_sandwich (X Y : Nat) (xs : List ι) (w h w' h' : ι → Int)
    (box : Fits X Y xs w h) (box' : Fits X Y xs w' h') {e : Int} (he : 0 ≤ e)
    (err : ∀ i ∈ xs, mag (w i-w' i) ≤ e ∧ mag (h i-h' i) ≤ e) :
    mag (area X Y xs w h - area X Y xs w' h') ≤ ((X : Int)+Y)*e := by
  apply magLe
  · exact areaShift X Y xs w h w' h' box box' he fun i hi =>
      ⟨move (err i hi).1, move (err i hi).2⟩
  · apply areaShift X Y xs w' h' w h box' box he
    intro i hi
    obtain ⟨hx, hy⟩ := err i hi
    rw [magFlip] at hx hy
    exact ⟨move hx, move hy⟩

/-! ### 4. A legal witness versus an approximately optimal report.
W is in area times probability-numerator units. -/

def Legal (xs : List ι) (w h p : ι → Int) (c : Int) : Prop :=
  (∀ i ∈ xs, 0 < w i ∧ 0 < h i ∧ c ≤ p i) ∧
  xs.Pairwise (fun i j => w j < w i ∧ h i < h j)

def W (X Y : Nat) (xs : List ι) (w h p : ι → Int) (c : Int) :=
  grid X Y (field xs w h (fun i => p i - c))

theorem witnessLower (X Y : Nat) (C R : List ι) (w h p : ι → Int) (c b η : Int)
    (high : ∀ i ∈ R, b-η ≤ p i-c)
    (covers : ∀ i ∈ C, 0 < w i → 0 < h i → ∃ j ∈ R, w i ≤ w j ∧ h i ≤ h j) :
    (b-η)*area X Y C w h ≤ W X Y R w h p c := by
  unfold W area grid
  simp only [← sumMul]
  apply sumLe
  intro y _
  apply sumLe
  intro x _
  rw [rowHit]
  by_cases hx : (x : Int) < row C w h y
  · rw [ite_eq_left hx, Int.mul_one]
    obtain ⟨i, hi, hw⟩ := inPeak (Int.natCast_nonneg x) hx
    by_cases hy : (y : Int) < h i
    · rw [ite_eq_left hy] at hw
      obtain ⟨j, hj, hxj, hyj⟩ := covers i hi (Int.lt_of_le_of_lt (Int.natCast_nonneg x) hw)
        (Int.lt_of_le_of_lt (Int.natCast_nonneg y) hy)
      exact Int.le_trans (high j hj)
        (fieldHit hj ⟨Int.lt_of_lt_of_le hw hxj, Int.lt_of_lt_of_le hy hyj⟩)
    · rw [ite_eq_right hy] at hw
      exact False.elim (Int.not_lt_of_ge (Int.natCast_nonneg x) hw)
  · rw [ite_eq_right hx, Int.mul_zero]
    exact peakNN _ _

theorem reportUpper (X Y : Nat) (S G B : List ι) (w h p : ι → Int) (c b : Int)
    (hb : 0 ≤ b) (legal : Legal S w h p c)
    (cap : ∀ i ∈ S, p i ≤ c+b)
    (parts : ∀ i ∈ S, c ≤ p i → i ∈ G ∨ i ∈ B) :
    W X Y S w h p c ≤ b*(area X Y G w h + area X Y B w h) := by
  unfold W area grid
  simp only [← sumAdd, ← sumMul]
  apply sumLe
  intro y _
  apply sumLe
  intro x _
  have nn : 0 ≤ field G w h (fun _ => 1) x y + field B w h (fun _ => 1) x y :=
    Int.add_nonneg (peakNN _ _) (peakNN _ _)
  apply peakLe (Int.mul_nonneg hb nn)
  intro i hi
  by_cases hit : (x : Int) < w i ∧ (y : Int) < h i
  · rw [ite_eq_left hit]
    apply Int.le_trans (Int.sub_left_le_of_le_add (cap i hi))
    have one : 1 ≤ field G w h (fun _ => 1) x y + field B w h (fun _ => 1) x y := by
      rcases parts i hi (legal.1 i hi).2.2 with hg | hf
      · exact Int.le_trans (fieldHit (q := fun _ => 1) hg hit)
          (Int.le_add_of_nonneg_right (peakNN _ _))
      · exact Int.le_trans (fieldHit (q := fun _ => 1) hf hit)
          (Int.le_add_of_nonneg_left (peakNN _ _))
    have t := Int.mul_le_mul_of_nonneg_left one hb
    rwa [Int.mul_one] at t
  · rw [ite_eq_right hit]
    exact Int.mul_nonneg hb nn

theorem telescope (a b c : Int) : a-c = a-b+(b-c) := by
  rw [← Int.add_sub_assoc, Int.sub_add_cancel]

theorem frontierChain (star paid hc hg hc' hg' bad A E b η ξ score : Int)
    (hb : 0 ≤ b) (hη : 0 ≤ η) (box : hc' ≤ A)
    (lo : (b-η)*hc' ≤ score+b*ξ) (hi : score ≤ b*(hg'+bad))
    (dC : hc ≤ hc'+E) (dG : hg' ≤ hg+E) :
    b*(star-hg) ≤ b*(star-paid) + b*(paid-hc) + b*(2*E) + η*A + b*bad + b*ξ := by
  rw [Int.sub_mul] at lo
  have lift := Int.le_trans (Int.le_add_of_sub_right_le lo)
    (Int.add_le_add (Int.add_le_add_right hi _) (Int.mul_le_mul_of_nonneg_left box hη))
  have up := Int.mul_le_mul_of_nonneg_left (Int.add_le_add_right dG bad) hb
  have hcBound : b*hc ≤ b*hg + (b*(2*E) + η*A + b*bad + b*ξ) := by
    apply Int.le_trans (Int.mul_le_mul_of_nonneg_left dC hb)
    rw [Int.mul_add]
    apply Int.le_trans (Int.add_le_add_right lift _)
    apply Int.le_trans (Int.add_le_add_right (Int.add_le_add_right (Int.add_le_add_right up _) _) _)
    simp only [show (2 : Int) = 1+1 by rfl, Int.add_mul, Int.one_mul, Int.mul_add,
      Int.add_assoc, Int.add_comm, Int.add_left_comm]
    exact Int.le_refl _
  have last := Int.sub_left_le_of_le_add hcBound
  rw [telescope star hc hg, telescope star paid hc, Int.mul_add, Int.mul_add,
    Int.add_assoc (b*(star-paid) + b*(paid-hc)) (b*(2*E)) (η*A),
    Int.add_assoc (b*(star-paid) + b*(paid-hc)) _ (b*bad),
    Int.add_assoc (b*(star-paid) + b*(paid-hc)) _ (b*ξ)]
  rw [Int.mul_sub b hc hg]
  exact Int.add_le_add_left last _

/-- C is the high-confidence feasible set, G the feasible part of S and B
the eligible failures. R is a union-preserving strict representative of C.
star and paid are the oracle and paid feasible areas. -/
theorem theorem4_pathwise_dp_frontier_inequality
    (X Y : Nat) (C R S G B : List ι) (w h w' h' p : ι → Int)
    (star paid c b η ξ e : Int) (hb : 0 < b) (hη : 0 ≤ η) (hηb : η ≤ b) (he : 0 ≤ e)
    (boxes : ∀ T, T = C ∨ T = G → Fits X Y T w h ∧ Fits X Y T w' h')
    (err : ∀ i, i ∈ C ∨ i ∈ G → mag (w i-w' i) ≤ e ∧ mag (h i-h' i) ≤ e)
    (legal : Legal S w' h' p c) (cap : ∀ i ∈ S, p i ≤ c+b)
    (parts : ∀ i ∈ S, c ≤ p i → i ∈ G ∨ i ∈ B)
    (high : ∀ i ∈ C, b-η ≤ p i-c) (sub : ∀ i ∈ R, i ∈ C)
    (strict : R.Pairwise (fun i j => w' j < w' i ∧ h' i < h' j))
    (pos : ∀ i ∈ R, 0 < w' i ∧ 0 < h' i)
    (covers : ∀ i ∈ C, 0 < w' i → 0 < h' i → ∃ j ∈ R, w' i ≤ w' j ∧ h' i ≤ h' j)
    (opt : Legal R w' h' p c → W X Y R w' h' p c ≤ W X Y S w' h' p c + b*ξ) :
    b*(star-area X Y G w h) ≤ b*(star-paid) + b*(paid-area X Y C w h) +
      b*(2*(((X : Int)+Y)*e)) + η*(X*Y : Int) + b*area X Y B w' h' + b*ξ := by
  have ok : Legal R w' h' p c := by
    refine ⟨fun i hi => ⟨(pos i hi).1, (pos i hi).2, ?_⟩, strict⟩
    exact Int.le_of_sub_nonneg (Int.le_trans (Int.sub_nonneg_of_le hηb) (high i (sub i hi)))
  have lower := Int.le_trans (witnessLower X Y C R w' h' p c b η
    (fun i hi => high i (sub i hi)) covers) (opt ok)
  have upper := reportUpper X Y S G B w' h' p c b (Int.le_of_lt hb) legal cap parts
  have size : area X Y C w' h' ≤ (X*Y : Int) := by
    have ht := gridLe (X := X) (Y := Y) (g := fun _ _ => 1) (fieldBound C w' h')
    rwa [gridConst, Int.one_mul] at ht
  obtain ⟨hc, hc'⟩ := boxes C (.inl rfl)
  obtain ⟨hg, hg'⟩ := boxes G (.inr rfl)
  have dc := grid_union_sandwich X Y C w h w' h' hc hc' he (fun i hi => err i (.inl hi))
  have dg := grid_union_sandwich X Y G w h w' h' hg hg' he (fun i hi => err i (.inr hi))
  rw [magFlip] at dg
  exact frontierChain _ _ _ _ _ _ _ _ _ _ _ _ _ (Int.le_of_lt hb) hη size lower upper
    (move dc) (move dg)

/-- The probability unit is b+c, so the bracketed utility numerator is b U. -/
theorem theorem4_utility_shortfall_identity (star good all b c : Int) :
    b*star - ((b+c)*good-c*all) = b*(star-good)+c*(all-good) := by
  simp only [Int.add_mul, Int.mul_add, Int.mul_neg, Int.sub_eq_add_neg, Int.neg_add, Int.neg_neg,
    Int.add_assoc, Int.add_comm, Int.add_left_comm]

/-- Each cell can be charged by at most one missing vector. -/
theorem disjointCharge (zs : List ι) (charge : ι → Int) (capacity : Int)
    (hn : 0 ≤ capacity) (fits : ∀ z ∈ zs, charge z ≤ capacity)
    (disjoint : zs.Pairwise (fun i j => charge i = 0 ∨ charge j = 0)) :
    total zs charge ≤ capacity := by
  induction zs with
  | nil => exact hn
  | cons z zs ih =>
    obtain ⟨hz, ht⟩ := List.forall_mem_cons.mp fits
    obtain ⟨sep, rest⟩ := List.pairwise_cons.mp disjoint
    by_cases empty : charge z = 0
    · rw [total, empty, Int.zero_add]
      exact ih ht rest
    · have noMore : total zs charge ≤ 0 := by
        have h := sumLe zs (f := charge) (g := fun _ => 0) (fun j hj =>
          Int.le_of_eq ((sep j hj).resolve_left empty))
        rwa [sumConst, Int.mul_zero] at h
      rw [total]
      exact Int.le_trans (Int.add_le_add_left noMore _) (by rwa [Int.add_zero])

theorem theorem4_disjoint_square_igd_bound (missing : List ι) (cells : List κ)
    (side : ι → Int) (dmin : Int) (mass : ι → κ → Int) (uncovered : κ → Int)
    (hd : 0 ≤ dmin) (minimum : ∀ z ∈ missing, dmin ≤ side z)
    (sizes : ∀ z ∈ missing, side z*side z ≤ total cells (mass z))
    (nonneg : ∀ u ∈ cells, 0 ≤ uncovered u)
    (inside : ∀ u ∈ cells, ∀ z ∈ missing, mass z u ≤ uncovered u)
    (disjoint : ∀ u ∈ cells, missing.Pairwise (fun i j => mass i u = 0 ∨ mass j u = 0)) :
    (missing.length : Int)*(dmin*dmin) ≤ total missing (fun z => side z*side z) ∧
    total missing (fun z => side z*side z) ≤ total cells uncovered := by
  constructor
  · rw [← sumConst]
    apply sumLe
    intro z hz
    have h := minimum z hz
    exact Int.mul_le_mul h h hd (Int.le_trans hd h)
  · apply Int.le_trans (sumLe missing sizes)
    rw [sumSwap]
    apply sumLe
    exact fun u hu => disjointCharge missing _ _ (nonneg u hu) (inside u hu) (disjoint u hu)

/-! Unit length 1/4. The only Pareto vector is the origin. The second
design lies directly above it, so its Euclidean distance is vertical. -/
def trueX (_ : Bool) : Int := 0
def estX (i : Bool) : Int := if i then 0 else 1
def ordinate (i : Bool) : Int := if i then 2 else 0
def extent (f : Bool → Int) (i : Bool) := 4 - f i
def hv (f : Bool → Int) (s : List Bool) := area 4 4 s (extent f) (extent ordinate)
def distOrigin (i : Bool) := mag (ordinate i)

theorem theorem4_gd_counterexample :
    let returned := [true, false]
    Legal returned (extent estX) (extent ordinate) (fun _ => 4) 3 ∧
    hv estX returned = 14 ∧ hv estX [false] = 12 ∧ hv estX [true] = 8 ∧
    hv trueX [false] = 16 ∧ hv trueX [false] - hv trueX returned = 0 ∧
    (∀ i : Bool, distOrigin i * distOrigin i = trueX i*trueX i + ordinate i*ordinate i) ∧
    total returned distOrigin = (returned.length : Int)*1 ∧ (0 : Int) < 1 := by
  dsimp only
  refine ⟨?_, rfl, rfl, rfl, rfl, rfl, ?_, rfl, by decide⟩
  · constructor
    · intro i _
      cases i <;> decide
    · exact List.pairwise_cons.mpr ⟨by
        intro i hi
        have e := List.mem_singleton.mp hi
        subst i
        decide, List.pairwise_singleton _ _⟩
  · intro i
    cases i <;> rfl

#print axioms welford_block_sse_identity
#print axioms compressed_quadratic_decomposition
#print axioms projection_leakage
#print axioms orthogonal_projection_zero_leakage
#print axioms fresh_block_shrinkage_error_bound
#print axioms section10a_site_blend_error_bound
#print axioms section10a_mean_blend_error_bound
#print axioms margin_lipschitz_sqrt_and_floor
#print axioms section11_site_guard_soundness
#print axioms architecture1_pointwise_density_change_and_binary_identity
#print axioms convex_subgradient_optimality_gap
#print axioms grid_union_sandwich
#print axioms theorem4_pathwise_dp_frontier_inequality
#print axioms theorem4_utility_shortfall_identity
#print axioms theorem4_disjoint_square_igd_bound
#print axioms theorem4_gd_counterexample

end SCAP
