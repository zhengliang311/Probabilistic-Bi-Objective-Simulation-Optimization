import Init
/- Integer-scaled core of three finite report arguments. All utilities in
   a lemma have a common positive denominator. No normal-integral axioms. -/
namespace Report
def hinge (x : Int) : Int := if x ≥ 0 then x else 0
theorem switch (a b : Int) : (if a ≥ b then a else b) = a + hinge (b-a) := by
  unfold hinge
  split <;> split <;> omega

-- Two observation cells, with predictive masses already multiplied in.
-- The gain is the smaller opportunity loss when the two best actions flip.
theorem crossing (a b c d : Int) (h : a ≥ b) (k : d ≥ c) :
    0 ≤ a + d - (if a + c ≥ b + d then a + c else b + d) ∧
    a + d - (if a + c ≥ b + d then a + c else b + d) =
      (if d - c ≤ a - b then d - c else a - b) := by
  split <;> split <;> omega

-- Arbitrary omitted coverage. A strip beyond its first two covers has
-- no exclusive penalty. x = first-two union mass, y = full union mass.
theorem strip (x y mass : Int) (h : x ≤ y) (k : y ≤ mass) :
    0 ≤ y-x ∧ y-x ≤ mass-x := by omega

-- If chosen and any rival are enclosed, this is a certificate for
-- decision loss, allowing asymmetric numerical or model discrepancy.
theorem decisionGuard (chosen rival lower upper gap : Int)
    (hl : lower ≤ chosen) (hu : rival ≤ upper) (hg : upper-lower ≤ gap) :
    rival-chosen ≤ gap := by omega

-- An upper bound beats the chosen lower bound by at most twice the
-- uniform error when the estimate is maximized exactly.
theorem ranking (x y px py e : Int)
    (h1 : px - e ≤ x) (h2 : y ≤ py + e) (h3 : py ≤ px) :
    y-x ≤ 2*e := by omega
-- Equal-mass down/up outcomes, crossing a hard eligibility boundary.
-- If the up-state reward rises by less than the jump, forced use loses.
theorem mandatory (a jump rise : Int) (h : rise < jump) :
    (a + (a + jump + rise)) - 2*(a + jump) < 0 := by omega
end Report
