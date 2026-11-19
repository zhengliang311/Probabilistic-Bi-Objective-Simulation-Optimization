"""Independent subset-union checks of the fast exact optimizer."""
from fractions import Fraction as F
from itertools import combinations
import random

import pytest

from research_v3.budget_hypervolume import optimal_hypervolume


def inclusion_exclusion(objectives, selected):
    result = F(0)
    for size in range(1, len(selected)+1):
        for part in combinations(selected, size):
            result += (-1)**(size+1)*(1-max(objectives[k][0] for k in part))*(1-max(objectives[k][1] for k in part))
    return result


def exhaustive(objectives, eligible, capacity):
    # Pairwise dominance, independently of the producer's running minimum.
    frontier = [k for k in eligible if not any(
        other != k and all(a <= b for a, b in zip(objectives[other], objectives[k]))
        and (objectives[other] != objectives[k] or other < k)
        for other in eligible)]
    candidates = [(F(0), ())]
    for size in range(1, min(capacity, len(frontier))+1):
        for part in combinations(sorted(frontier), size):
            candidates.append((inclusion_exclusion(objectives, part), part))
    return min(candidates, key=lambda item: (-item[0], item[1]))


@pytest.mark.parametrize("capacity", [0, 1, 2, 3])
def test_random_lattice_against_all_subsets(capacity):
    rng = random.Random(195732)
    for n in (1, 3, 6, 9, 12):
        for _ in range(8):
            objectives = [(F(rng.randrange(13),12), F(rng.randrange(13),12)) for _ in range(n)]
            eligible = list(range(n))
            rng.shuffle(eligible)
            assert optimal_hypervolume(objectives, eligible, capacity) == exhaustive(objectives, eligible, capacity)


@pytest.mark.parametrize("capacity", [1, 2, 3])
def test_full_frontier_and_key_ties(capacity):
    # Arbitrary key order forces tuple ties to differ from frontier order.
    rng = random.Random(894)
    for n in range(2, 13):
        objectives = [(F(i,n-1),1-F(i,n-1)) for i in range(n)]
        rng.shuffle(objectives)
        assert optimal_hypervolume(objectives, range(n), capacity) == exhaustive(objectives, range(n), capacity)


def test_crossing_lines_tie_group_and_reference_edges():
    objectives = [(F(1,2),F(1,2)),(F(3,4),F(1,4)),(F(1,4),F(3,4)),(F(0),F(1)),(F(1),F(0)),(F(1,2),F(1,2))]
    for capacity in (1,2,3):
        assert optimal_hypervolume(objectives, range(6), capacity) == exhaustive(objectives, range(6), capacity)
    assert optimal_hypervolume([(F(0),F(1)),(F(1),F(0))], [0,1]) == (F(0),())


def test_same_x_dominance_and_identical_points():
    objectives = [(F(1,3),F(2,3)),(F(1,3),F(1,3)),(F(1,3),F(1,3)),(F(2,3),F(2,3))]
    assert optimal_hypervolume(objectives,[3,2,0,1]) == (F(4,9),(1,))


def test_fraction_fallback_with_large_unrelated_denominators():
    # Consecutive coprime-ish denominators exceed the bounded integer lattice.
    objectives = [(F(i+1,13), F(10**49+37*i, (i+2)*10**50+19*i+1)) for i in range(9)]
    for capacity in (1,2,3):
        assert optimal_hypervolume(objectives,range(9),capacity) == exhaustive(objectives,range(9),capacity)


def test_subset_eligibility_and_exact_strings():
    assert optimal_hypervolume([("0","0"),("1/2","1/2")],[1]) == (F(1,4),(1,))
    assert optimal_hypervolume([],[]) == (F(0),())
    assert optimal_hypervolume([(0,0)],[],3) == (F(0),())


@pytest.mark.parametrize("capacity", [-1,4,True,1.0,F(2)])
def test_reject_invalid_capacity(capacity):
    with pytest.raises(ValueError):
        optimal_hypervolume([(0,0)],[0],capacity)


@pytest.mark.parametrize("keys", [[0,0],[-1],[1],[True],[0.0],[F(0)]])
def test_reject_invalid_keys(keys):
    with pytest.raises(ValueError):
        optimal_hypervolume([(0,0)],keys)


@pytest.mark.parametrize("objectives,error", [([(0.1,0)],TypeError), ([(True,0)],TypeError),
    ([(0,0,0)],ValueError), ([(-1,0)],ValueError), ([(0,2)],ValueError)])
def test_reject_invalid_objectives(objectives,error):
    with pytest.raises(error):
        optimal_hypervolume(objectives,[])


def test_3125_all_nondominated_exact_capacity_three():
    # Worst-case frontier size, not merely 3125 mostly dominated designs.
    n = 3125
    objectives = [(F(i,n-1),F(n-1-i,n-1)) for i in range(n)]
    value, keys = optimal_hypervolume(objectives,range(n),3)
    # Three equally spaced points maximize the sum of pairwise rectangle
    # strips on x+y=1; n-1=4*781 makes the optimizer exact on this grid.
    assert (value,keys) == (F(3,8),(781,1562,2343))
    assert inclusion_exclusion(objectives,keys) == value
