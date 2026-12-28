import Init

/-! The integer units of area and of probability are independent.
    Multiplying the identities by common denominators allows rational inputs. -/

namespace StructuralOR

def total {α : Type} (xs : List α) (f : α → Int) : Int :=
  match xs with
  | [] => 0
  | x :: ys => f x + total ys f

section Sums
variable {α γ : Type} (xs : List α) (f g : α → Int)

theorem total_add : total xs (fun x => f x + g x) = total xs f + total xs g := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    rw [total, ih, total, total, Int.add_assoc, Int.add_left_comm (g x), ← Int.add_assoc]

theorem total_sub : total xs (fun x => f x - g x) = total xs f - total xs g := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    rw [total, ih, total, total]
    simp only [Int.sub_eq_add_neg, Int.neg_add, Int.add_assoc, Int.add_left_comm]

theorem total_mul (k : Int) :
    total xs (fun x => k * f x) = k * total xs f := by
  induction xs with
  | nil => exact (Int.mul_zero k).symm
  | cons x xs ih => rw [total, ih, total, Int.mul_add]

theorem total_mul_right (k : Int) :
    total xs (fun x => f x * k) = total xs f * k := by
  induction xs with
  | nil => exact (Int.zero_mul k).symm
  | cons x xs ih => rw [total, ih, total, Int.add_mul]

theorem total_zero : total xs (fun _ => 0) = 0 := by
  induction xs with
  | nil => rfl
  | cons x xs ih => rw [total, ih, Int.zero_add]

theorem total_swap (ys : List γ) (v : α → γ → Int) :
    total xs (fun x => total ys (v x)) = total ys (fun y => total xs (fun x => v x y)) := by
  induction xs with
  | nil => exact (total_zero ys).symm
  | cons x xs ih => simp only [total, ih, total_add]

theorem total_mono {f g : α → Int} (h : ∀ x, f x ≤ g x) : total xs f ≤ total xs g := by
  induction xs with
  | nil => exact Int.le_refl _
  | cons x xs ih => exact Int.add_le_add (h x) ih

theorem total_nonneg {f : α → Int} (h : ∀ x, 0 ≤ f x) : 0 ≤ total xs f := by
  rw [← total_zero xs]
  exact total_mono xs h

end Sums

/-! ### Realized coverage -/

structure Outcome where
  area : Nat
  count : Nat
  success : Bool
  valid : success = true → 1 ≤ count

def covered (z : Outcome) : Int := if z.count = 0 then 0 else z.area
def positive (z : Outcome) : Int := if z.success then z.area else 0
def single (z : Outcome) : Int := if z.success then 0 else if z.count = 1 then z.area else 0
def multiple (z : Outcome) : Int := if z.success then 0 else if 2 ≤ z.count then z.area else 0

theorem partition (z : Outcome) : covered z = positive z + (single z + multiple z) := by
  obtain ⟨a, k, s, h⟩ := z
  cases k with
  | zero =>
    cases s
    · rfl
    · exact False.elim (Nat.not_succ_le_zero 0 (h rfl))
  | succ n =>
    cases s
    · cases n with
      | zero =>
        change (a : Int) = 0 + ((a : Int) + 0)
        rw [Int.zero_add, Int.add_zero]
      | succ m =>
        have hl : 2 ≤ m.succ.succ := Nat.succ_le_succ (Nat.succ_le_succ (Nat.zero_le m))
        have hn : m.succ.succ ≠ 1 := fun he => Nat.succ_ne_zero _ (Nat.succ.inj he)
        simp only [covered, positive, single, multiple, hl, hn, Nat.succ_ne_zero,
          ite_false, ite_true, Bool.false_eq_true, Int.zero_add]
    · simp only [covered, positive, single, multiple, Nat.succ_ne_zero,
        ite_false, ite_true, Int.add_zero]

theorem proposition1_pathwise_identity (b c : Int) (_hb : 0 < b) (_hc : 0 ≤ c)
    (cells : List Outcome) :
    b * total cells positive - c * total cells single =
      ((b + c) * total cells positive - c * total cells covered) + c * total cells multiple := by
  have h : covered = fun z => positive z + (single z + multiple z) := funext partition
  rw [h, total_add, total_add, Int.add_mul, Int.mul_add, Int.mul_add,
      Int.add_comm (b * _), Int.add_sub_add_left, ← Int.sub_sub, Int.sub_add_cancel]

def q (d p : Int) : Int := 4 * p - 3 * d
def jump (d p₂ I : Int) : Int := p₂ * I - q d p₂ * I

theorem jump_eq (d p I : Int) : jump d p I = 3 * (d - p) * I := by
  have h : p - q d p = 3 * (d - p) := by
    rw [q, show (4 : Int) = 1 + 3 by rfl, Int.add_mul, Int.one_mul,
        Int.add_sub_assoc, Int.sub_eq_add_neg, Int.neg_add, ← Int.add_assoc,
        Int.add_right_neg, Int.zero_add, Int.neg_sub, Int.mul_sub]
  rw [jump, ← Int.sub_mul, h]

theorem corollary1_redundancy_premium_and_jump (d p p₂ E I : Int) :
    (q d p * E + p * I - q d p * (E + I) = 3 * (d - p) * I) ∧
    jump d p₂ I = 3 * (d - p₂) * I ∧
    jump 100 90 25 = 750 ∧ 2 * (-375 : Int) = -jump 100 90 25 := by
  refine ⟨?_, jump_eq _ _ _, rfl, rfl⟩
  rw [Int.mul_add, Int.add_sub_add_left]
  exact jump_eq d p I

#print axioms proposition1_pathwise_identity
#print axioms corollary1_redundancy_premium_and_jump

/-! ### Maxima with a zero outside option -/

section Peaks
variable {α : Type}

def peak (xs : List α) (f : α → Int) : Int :=
  match xs with
  | [] => 0
  | x :: ys => max (f x) (peak ys f)

theorem peak_nonneg (xs : List α) (f : α → Int) : 0 ≤ peak xs f := by
  induction xs with
  | nil => exact Int.le_refl _
  | cons x xs ih => exact Int.le_trans ih (Int.le_max_right _ _)

theorem peak_le {xs : List α} {f : α → Int} {b : Int}
    (hb : 0 ≤ b) (h : ∀ x ∈ xs, f x ≤ b) : peak xs f ≤ b := by
  induction xs with
  | nil => exact hb
  | cons x xs ih =>
    obtain ⟨hx,ht⟩ := List.forall_mem_cons.mp h
    exact Int.max_le.mpr ⟨hx, ih ht⟩

theorem le_peak {xs : List α} (f : α → Int) {x : α} (h : x ∈ xs) :
    f x ≤ peak xs f := by
  induction xs with
  | nil => cases h
  | cons y ys ih =>
    rcases List.mem_cons.mp h with rfl | hy
    · exact Int.le_max_left _ _
    · exact Int.le_trans (ih hy) (Int.le_max_right _ _)

theorem scale_peak_le (xs : List α) (f : α → Int) {b t : Int}
    (hb : 0 ≤ b) (h : ∀ x ∈ xs, t * f x ≤ b) : t * peak xs f ≤ b := by
  induction xs with
  | nil => rw [peak, Int.mul_zero]; exact hb
  | cons x xs ih =>
    obtain ⟨hx,ht⟩ := List.forall_mem_cons.mp h
    rw [peak]
    rcases Int.le_total (f x) (peak xs f) with hl | hr
    · rw [Int.max_eq_right hl]; exact ih ht
    · rw [Int.max_eq_left hr]; exact hx

theorem le_total_of_mem {xs : List α} {f : α → Int} (hf : ∀ x, 0 ≤ f x)
    {i : α} (hi : i ∈ xs) : f i ≤ total xs f := by
  induction xs with
  | nil => cases hi
  | cons x xs ih =>
    rcases List.mem_cons.mp hi with rfl | ht
    · exact Int.le_add_of_nonneg_right (total_nonneg xs hf)
    · exact Int.le_trans (ih ht) (Int.le_add_of_nonneg_left (hf x))

end Peaks

/-! ### Coverage continuity and value of information -/

abbrev State := Nat → Int

structure Cell where
  area : Nat
  hit : Nat → Bool

def density (sites : List Nat) (d : Int) (p : State) (z : Cell) : Int :=
  peak sites fun i => if z.hit i then q d (p i) else 0

def W (sites : List Nat) (cs : List Cell) (d : Int) (p : State) : Int :=
  total cs fun z => z.area * density sites d p z

def areaOf (cs : List Cell) (i : Nat) : Int :=
  total cs fun z => if z.hit i then (z.area : Int) else 0

def changeAt (p p' : State) (i : Nat) : Int := (p i - p' i).natAbs

def cellBudget (sites : List Nat) (p p' : State) (z : Cell) : Int :=
  total sites fun i => if z.hit i then changeAt p p' i else 0

theorem density_upper (sites : List Nat) (d : Int) (p p' : State) (z : Cell) :
    density sites d p z - density sites d p' z ≤ 4 * cellBudget sites p p' z := by
  have h0 : ∀ i, 0 ≤ (if z.hit i then changeAt p p' i else 0) := by
    intro i
    cases z.hit i
    · exact Int.le_refl _
    · exact Int.natCast_nonneg _
  have h4 : (0 : Int) ≤ 4 := by decide
  have hb := Int.mul_nonneg h4 (total_nonneg sites h0)
  apply Int.sub_left_le_of_le_add
  apply peak_le (Int.add_nonneg (peak_nonneg _ _) hb)
  intro i hi
  have h := le_total_of_mem h0 hi
  have hm := le_peak (fun j => if z.hit j then q d (p' j) else 0) hi
  cases he : z.hit i with
  | false => exact Int.add_nonneg (peak_nonneg _ _) hb
  | true =>
    rw [ite_eq_left he] at h hm
    apply Int.le_trans _ (Int.add_le_add hm (Int.mul_le_mul_of_nonneg_left h h4))
    apply Int.le_add_of_sub_left_le
    change q d (p i) - q d (p' i) ≤ 4 * changeAt p p' i
    rw [q, q, Int.sub_eq_add_neg (a := 4 * p i), Int.sub_eq_add_neg (a := 4 * p' i),
        Int.add_sub_add_right, ← Int.mul_sub]
    exact Int.mul_le_mul_of_nonneg_left Int.le_natAbs h4

def budget (sites : List Nat) (cs : List Cell) (p p' : State) : Int :=
  total sites fun i => areaOf cs i * changeAt p p' i

theorem budget_by_cells (sites : List Nat) (cs : List Cell) (p p' : State) :
    budget sites cs p p' = total cs (fun z => z.area * cellBudget sites p p' z) := by
  unfold budget areaOf cellBudget
  simp only [← total_mul_right, ← total_mul]
  rw [total_swap]
  apply congrArg (total cs)
  funext z
  apply congrArg (total sites)
  funext i
  cases z.hit i
  · exact (Int.zero_mul _).trans (Int.mul_zero _).symm
  · rfl

theorem W_upper (sites : List Nat) (cs : List Cell) (d : Int) (p p' : State) :
    W sites cs d p - W sites cs d p' ≤ 4 * budget sites cs p p' := by
  rw [W, W, ← total_sub, budget_by_cells, ← total_mul]
  apply total_mono
  intro z
  rw [← Int.mul_sub, Int.mul_left_comm 4]
  exact Int.mul_le_mul_of_nonneg_left (density_upper sites d p p' z) (Int.natCast_nonneg _)

structure Draw where
  weight : Nat
  state : State

def mass (law : List Draw) : Int := total law fun u => u.weight

def weighted (law : List Draw) (f : State → Int) : Int :=
  total law fun u => u.weight * f u.state

def Martingale (law : List Draw) (p : State) : Prop :=
  ∀ i, weighted law (fun s => s i) = mass law * p i

theorem q_mean (law : List Draw) (p : State) (h : Martingale law p) (d : Int) (i : Nat) :
    weighted law (fun s => q d (s i)) = mass law * q d (p i) := by
  have he : (fun u : Draw => (u.weight : Int) * (4 * u.state i)) =
      (fun u : Draw => 4 * (u.weight * u.state i)) := by
    funext u
    exact Int.mul_left_comm _ _ _
  unfold weighted q
  simp only [Int.mul_sub, total_sub, he, total_mul, total_mul_right]
  rw [show total law (fun u => (u.weight : Int) * u.state i) = mass law * p i from h i,
      Int.mul_left_comm 4]
  rfl

theorem density_jensen (law : List Draw) (p : State) (h : Martingale law p)
    (sites : List Nat) (d : Int) (z : Cell) :
    mass law * density sites d p z ≤ weighted law (fun s => density sites d s z) := by
  have h0 : 0 ≤ weighted law (fun s => density sites d s z) :=
    total_nonneg law fun _ => Int.mul_nonneg (Int.natCast_nonneg _) (peak_nonneg _ _)
  apply scale_peak_le _ _ h0
  intro i hi
  by_cases he : z.hit i = true
  · rw [ite_eq_left he, ← q_mean law p h d i]
    apply total_mono
    intro u
    apply Int.mul_le_mul_of_nonneg_left _ (Int.natCast_nonneg _)
    have hm := le_peak (fun j => if z.hit j then q d (u.state j) else 0) hi
    rw [ite_eq_left he] at hm
    exact hm
  · rw [ite_eq_right he, Int.mul_zero]
    exact h0

theorem W_jensen (law : List Draw) (p : State) (h : Martingale law p)
    (sites : List Nat) (cs : List Cell) (d : Int) :
    mass law * W sites cs d p ≤ weighted law (W sites cs d) := by
  unfold weighted W
  simp only [← total_mul]
  rw [total_swap law]
  apply total_mono
  intro z
  rw [Int.mul_left_comm (mass law)]
  have hj := Int.mul_le_mul_of_nonneg_left (density_jensen law p h sites d z)
    (Int.natCast_nonneg z.area)
  apply Int.le_trans hj
  unfold weighted
  rw [← total_mul]
  apply total_mono
  intro u
  rw [Int.mul_left_comm]
  exact Int.le_refl _

theorem proposition3_lipschitz_and_martingale_voi
    (sites : List Nat) (cs : List Cell) (d : Int) (p p' : State)
    (law : List Draw) (h : Martingale law p) :
    (∀ z, -(4 * cellBudget sites p p' z) ≤ density sites d p z - density sites d p' z ∧
      density sites d p z - density sites d p' z ≤ 4 * cellBudget sites p p' z) ∧
    (-(4 * budget sites cs p p') ≤ W sites cs d p - W sites cs d p' ∧
      W sites cs d p - W sites cs d p' ≤ 4 * budget sites cs p p') ∧
    mass law * W sites cs d p ≤ weighted law (W sites cs d) := by
  have symm : changeAt p' p = changeAt p p' := by
    funext i
    rw [changeAt, changeAt, ← Int.neg_sub, Int.natAbs_neg]
  refine ⟨fun z => ⟨?_, density_upper sites d p p' z⟩,
    ⟨?_, W_upper sites cs d p p'⟩, W_jensen law p h sites cs d⟩
  · rw [Int.neg_le_iff, Int.neg_sub, cellBudget, ← symm]
    exact density_upper sites d p' p z
  · rw [Int.neg_le_iff, Int.neg_sub, budget, ← symm]
    exact W_upper sites cs d p' p

#print axioms proposition3_lipschitz_and_martingale_voi

/-! ### Forbidding simultaneous inclusion

The report family in the optimization always permits abstention at value zero.
The optional maximum below also handles signed scores without abstention.
-/

abbrev Report := List Nat

def joinScore : Option Int → Option Int → Option Int
  | none, v => v
  | v, none => v
  | some a, some b => some (max a b)

def below (v : Option Int) (b : Int) : Prop :=
  ∀ a, v = some a → a ≤ b

theorem below_none (b : Int) : below none b := by
  intro a h
  cases h

theorem below_some (a b : Int) : below (some a) b ↔ a ≤ b := by
  constructor
  · exact fun h => h a rfl
  · intro h i hi
    cases hi
    exact h

theorem below_join (v w : Option Int) (b : Int) :
    below (joinScore v w) b ↔ below v b ∧ below w b := by
  cases v <;> cases w <;> simp only [joinScore, below_none, below_some, Int.max_le,
    true_and, and_true]

theorem bounds_unique (v w : Option Int) (h : ∀ b, below v b ↔ below w b) : v = w := by
  have impossible (x : Int) (hx : below (some x) (x - 1)) : False := by
    have hl := (below_some _ _).mp hx
    exact Int.not_le_of_gt (Int.sub_lt_self _ (show (0 : Int) < 1 by decide)) hl
  cases v with
  | none =>
    cases w with
    | none => rfl
    | some x => exact False.elim (impossible x ((h _).mp (below_none _)))
  | some x =>
    cases w with
    | none => exact False.elim (impossible x ((h _).mpr (below_none _)))
    | some y =>
      simp only [below_some] at h
      exact congrArg some (Int.le_antisymm ((h y).mpr (Int.le_refl _)) ((h x).mp (Int.le_refl _)))

def best? (Rs : List Report) (score : Report → Int) (ok : Report → Bool) : Option Int :=
  match Rs with
  | [] => none
  | r :: rest => joinScore (if ok r then some (score r) else none) (best? rest score ok)

theorem best_below (Rs : List Report) (score : Report → Int) (ok : Report → Bool) (b : Int) :
    below (best? Rs score ok) b ↔ ∀ r ∈ Rs, ok r = true → score r ≤ b := by
  induction Rs with
  | nil =>
    refine ⟨?_, fun _ => below_none _⟩
    intro _ r hr
    cases hr
  | cons r rs ih =>
    rw [best?, below_join, ih, List.forall_mem_cons]
    cases ok r <;> simp only [ite_true, ite_false, Bool.false_eq_true, below_none, below_some,
      false_implies, true_implies]

theorem union_best (Rs : List Report) (score : Report → Int) (f g : Report → Bool) :
    best? Rs score (fun r => f r || g r) = joinScore (best? Rs score f) (best? Rs score g) := by
  apply bounds_unique
  intro b
  rw [below_join, best_below, best_below, best_below]
  constructor
  · intro h
    exact ⟨fun r hr hf => h r hr (Bool.or_eq_true_iff.mpr (.inl hf)),
      fun r hr hg => h r hr (Bool.or_eq_true_iff.mpr (.inr hg))⟩
  · intro h r hr he
    exact (Bool.or_eq_true_iff.mp he).elim (h.1 r hr) (h.2 r hr)

def withAbstention : Option Int → Int
  | none => 0
  | some a => max 0 a

theorem abstention_union (v w : Option Int) :
    withAbstention (joinScore v w) = max (withAbstention v) (withAbstention w) := by
  have test (x : Option Int) (b : Int) : withAbstention x ≤ b ↔ 0 ≤ b ∧ below x b := by
    cases x <;> simp only [withAbstention, below_some, below_none, and_true, Int.max_le]
  have h (b : Int) : withAbstention (joinScore v w) ≤ b ↔
      max (withAbstention v) (withAbstention w) ≤ b := by
    rw [Int.max_le, test, test, test, below_join]
    exact ⟨fun t => ⟨⟨t.1, t.2.1⟩, ⟨t.1, t.2.2⟩⟩, fun t => ⟨t.1.1, t.1.2, t.2.2⟩⟩
  exact Int.le_antisymm ((h _).mpr (Int.le_refl _)) ((h _).mp (Int.le_refl _))

def avoids (i : Nat) (r : Report) : Bool := !(r.contains i)

def bestAvoiding (Rs : List Report) (score : Report → Int) (i : Nat) : Int :=
  withAbstention (best? Rs score (avoids i))

def bestAvoidingBoth (Rs : List Report) (score : Report → Int) (i j : Nat) : Int :=
  withAbstention (best? Rs score fun r => avoids i r || avoids j r)

theorem pair_forbidding (Rs : List Report) (score : Report → Int) (i j : Nat) :
    bestAvoidingBoth Rs score i j = max (bestAvoiding Rs score i) (bestAvoiding Rs score j) := by
  rw [bestAvoidingBoth, union_best, abstention_union]
  rfl

/-! ### Geometry of the pivot split

Coordinates are integers after translating and scaling the grid. A unit cell
(x,y) has lower left corner (x,y). The right and upper edges are excluded.
-/

structure Site where
  x : Nat
  y : Nat
  weight : Nat

def Before (a b : Site) : Prop := a.x < b.x ∧ b.y < a.y

def Highest (k : Site) (report : List Site) : Prop :=
  ∀ i ∈ report, i.weight ≤ k.weight

def price (x y : Nat) (i : Site) : Int :=
  if i.x ≤ x then (if i.y ≤ y then (i.weight : Int) else 0) else 0

def field (report : List Site) (x y : Nat) := peak report (price x y)

def splitField (L : List Site) (k : Site) (R : List Site) (x y : Nat) : Int :=
  (if x < k.x then field L x y else 0) + price x y k +
    (if y < k.y then field R x y else 0)

theorem field_cons (L : List Site) (k : Site) (R : List Site) (x y : Nat) :
    field (L ++ k :: R) x y = max (field L x y) (max (price x y k) (field R x y)) := by
  have join (S T : List Site) :
      field (S ++ T) x y = max (field S x y) (field T x y) := by
    apply Int.le_antisymm
    · apply peak_le (Int.le_trans (peak_nonneg S _) (Int.le_max_left _ _))
      intro i hi
      rcases List.mem_append.mp hi with hs | ht
      · exact Int.le_trans (le_peak _ hs) (Int.le_max_left _ _)
      · exact Int.le_trans (le_peak _ ht) (Int.le_max_right _ _)
    · apply Int.max_le.mpr
      exact ⟨peak_le (peak_nonneg _ _) fun _ h => le_peak _ (List.mem_append.mpr (.inl h)),
        peak_le (peak_nonneg _ _) fun _ h => le_peak _ (List.mem_append.mpr (.inr h))⟩
  exact join L (k :: R)

theorem field_zero (S : List Site) (x y : Nat) (h : ∀ i ∈ S, price x y i = 0) :
    field S x y = 0 := by
  apply Int.le_antisymm _ (peak_nonneg _ _)
  apply peak_le (Int.le_refl _)
  intro i hi
  rw [h i hi]
  exact Int.le_refl _

theorem pivot_pointwise (L : List Site) (k : Site) (R : List Site)
    (hl : ∀ i ∈ L, Before i k) (hr : ∀ i ∈ R, Before k i) (x y : Nat) :
    splitField L k R x y ≤ field (L ++ k :: R) x y ∧
    (Highest k (L ++ k :: R) → splitField L k R x y = field (L ++ k :: R) x y) := by
  have west (hx : x < k.x) : field R x y = 0 := by
    apply field_zero
    intro i hi
    rw [price, ite_eq_right (Nat.not_le_of_lt (Nat.lt_trans hx (hr i hi).1))]
  have south (hy : y < k.y) : field L x y = 0 := by
    apply field_zero
    intro i hi
    rw [price, ite_eq_right (Nat.not_le_of_lt (Nat.lt_trans hy (hl i hi).2))]
    cases Nat.decLe i.x x <;> rfl
  unfold splitField
  by_cases hx : x < k.x
  · have e : (if y < k.y then field R x y else 0) = 0 := by
      rw [west hx, ite_self]
    have hn : 0 ≤ field L x y := peak_nonneg _ _
    rw [ite_eq_left hx, e, field_cons, west hx, price, ite_eq_right (Nat.not_le_of_lt hx),
      Int.max_self, Int.max_eq_left hn, Int.add_zero, Int.add_zero]
    exact ⟨Int.le_refl _, fun _ => rfl⟩
  rw [ite_eq_right hx]
  by_cases hy : y < k.y
  · have hn : 0 ≤ field R x y := peak_nonneg _ _
    rw [ite_eq_left hy, field_cons, south hy, price, ite_eq_left (Nat.le_of_not_lt hx),
      ite_eq_right (Nat.not_le_of_lt hy), Int.max_eq_right hn,
      Int.max_eq_right hn, Int.zero_add, Int.zero_add]
    exact ⟨Int.le_refl _, fun _ => rfl⟩
  rw [ite_eq_right hy, Int.zero_add, Int.add_zero]
  have h₁ : price x y k ≤ field (L ++ k :: R) x y :=
    le_peak _ (List.mem_append.mpr (.inr (List.mem_cons.mpr (.inl rfl))))
  refine ⟨h₁, fun hmax => Int.le_antisymm h₁ ?_⟩
  rw [price, ite_eq_left (Nat.le_of_not_lt hx), ite_eq_left (Nat.le_of_not_lt hy)]
  apply peak_le (Int.natCast_nonneg _)
  intro i hi
  unfold price
  by_cases xi : i.x ≤ x
  · rw [ite_eq_left xi]
    by_cases yi : i.y ≤ y
    · rw [ite_eq_left yi]
      exact Int.ofNat_le.mpr (hmax i hi)
    · rw [ite_eq_right yi]; exact Int.natCast_nonneg _
  · rw [ite_eq_right xi]; exact Int.natCast_nonneg _

/-! Counting grid cells makes the area factor an identity for every pivot. -/

theorem total_congr (xs : List Nat) (f g : Nat → Int)
    (h : ∀ i ∈ xs, f i = g i) : total xs f = total xs g := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    obtain ⟨hx,ht⟩ := List.forall_mem_cons.mp h
    rw [total, total, hx, ih ht]

theorem total_succ (n : Nat) (f : Nat → Int) :
    total (List.range n.succ) f = total (List.range n) f + f n := by
  rw [List.range_succ]
  generalize List.range n = xs
  induction xs with
  | nil => simp only [List.nil_append, total, Int.add_zero, Int.zero_add]
  | cons x xs ih => rw [List.cons_append, total, ih, total, Int.add_assoc]

theorem low_strip {k n : Nat} (h : k ≤ n) (f : Nat → Int) :
    total (List.range n) (fun x => if x < k then f x else 0) = total (List.range k) f := by
  induction h with
  | refl =>
    apply total_congr
    intro x hx
    exact ite_eq_left (List.mem_range.mp hx)
  | step h ih => rw [total_succ, ih, ite_eq_right (Nat.not_lt.mpr h), Int.add_zero]

theorem high_strip {k n : Nat} (h : k ≤ n) (v : Int) :
    total (List.range n) (fun x => if k ≤ x then v else 0) = ((n : Int) - k) * v := by
  induction h with
  | refl =>
    rw [Int.sub_self, Int.zero_mul]
    apply Eq.trans _ (total_zero (List.range k))
    apply total_congr
    intro x hx
    exact ite_eq_right (Nat.not_le_of_lt (List.mem_range.mp hx))
  | step h ih =>
    rw [total_succ, ih, ite_eq_left (show k ≤ _ from h), Int.natCast_succ, Int.add_comm _ 1,
      Int.add_sub_assoc, Int.add_mul, Int.one_mul, Int.add_comm v]

def integral (xb ya : Nat) (f : Nat → Nat → Int) : Int :=
  total (List.range xb) fun x => total (List.range ya) (f x)

theorem integral_add (xb ya : Nat) (f g : Nat → Nat → Int) :
    integral xb ya (fun x y => f x y + g x y) = integral xb ya f + integral xb ya g := by
  simp only [integral, total_add]

theorem integral_mono (xb ya : Nat) {f g : Nat → Nat → Int}
    (h : ∀ x y, f x y ≤ g x y) : integral xb ya f ≤ integral xb ya g :=
  total_mono _ fun x => total_mono _ (h x)

def reportValue (report : List Site) (xb ya : Nat) := integral xb ya (field report)

def pivotValue (L : List Site) (k : Site) (R : List Site) (xb ya : Nat) :=
  reportValue L k.x ya + (k.weight : Int) * (xb - (k.x : Int)) * (ya - (k.y : Int)) +
    reportValue R xb k.y

theorem integrate_split (L : List Site) (k : Site) (R : List Site) (xb ya : Nat)
    (hx : k.x ≤ xb) (hy : k.y ≤ ya) :
    integral xb ya (splitField L k R) = pivotValue L k R xb ya := by
  have hl : integral xb ya (fun x y => if x < k.x then field L x y else 0) =
      reportValue L k.x ya := by
    unfold integral reportValue
    rw [integral, ← low_strip hx]
    apply congrArg (total (List.range xb))
    funext x
    by_cases h : x < k.x
    · simp only [ite_eq_left h]
    · simp only [ite_eq_right h, total_zero]
  have hr : integral xb ya (fun x y => if y < k.y then field R x y else 0) =
      reportValue R xb k.y := by
    apply congrArg (total (List.range xb))
    funext x
    exact low_strip hy (field R x)
  have hp : integral xb ya (fun x y => price x y k) =
      (k.weight : Int) * (xb - (k.x : Int)) * (ya - (k.y : Int)) := by
    rw [Int.mul_comm (k.weight : Int), Int.mul_assoc, Int.mul_comm (k.weight : Int),
      ← high_strip hx]
    apply congrArg (total (List.range xb))
    funext x
    by_cases h : k.x ≤ x
    · simp only [price, ite_eq_left h, high_strip hy]
    · simp only [price, ite_eq_right h, total_zero]
  unfold splitField pivotValue
  rw [integral_add, integral_add, hl, hr, hp]

theorem proposition4_pair_forbidding_and_pivot_decomp
    (Rs : List Report) (score : Report → Int) (i j : Nat)
    (L : List Site) (k : Site) (R : List Site) (xb ya : Nat)
    (hl : ∀ u ∈ L, Before u k) (hr : ∀ u ∈ R, Before k u)
    (hx : k.x < xb) (hy : k.y < ya) :
    bestAvoidingBoth Rs score i j = max (bestAvoiding Rs score i) (bestAvoiding Rs score j) ∧
    pivotValue L k R xb ya ≤ reportValue (L ++ k :: R) xb ya ∧
    (Highest k (L ++ k :: R) →
      pivotValue L k R xb ya = reportValue (L ++ k :: R) xb ya) := by
  rw [← integrate_split L k R xb ya (Nat.le_of_lt hx) (Nat.le_of_lt hy)]
  refine ⟨pair_forbidding Rs score i j, integral_mono xb ya ?_, ?_⟩
  · exact fun x y => (pivot_pointwise L k R hl hr x y).1
  · intro h
    apply congrArg (integral xb ya)
    funext x y
    exact (pivot_pointwise L k R hl hr x y).2 h

#print axioms proposition4_pair_forbidding_and_pivot_decomp

end StructuralOR

