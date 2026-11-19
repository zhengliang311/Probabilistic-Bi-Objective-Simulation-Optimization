"""Independent exact references for the new public model-structure panel."""
from fractions import Fraction as F
from itertools import combinations


Z_LO, Z_HI = F('1.281551565544'), F('1.281551565545')


def direct_feasibility(features, coefficients, scales, offsets=None):
    """Classify mean + z*s directly for the panel's unit variance multiplier."""
    coefficients = tuple(map(F, coefficients))
    offsets = [F(0)]*len(features) if offsets is None else list(map(F, offsets))
    assert len(features) == len(scales) == len(offsets)
    proven, possible = [], []
    for key, (row, scale, offset) in enumerate(zip(features, scales, offsets)):
        phi, scale = tuple(map(F, row)), F(scale)
        assert len(phi) == len(coefficients) and scale > 0
        mean = offset+sum((x*b for x, b in zip(phi, coefficients)), F(0))
        if mean+Z_HI*scale <= 0:
            proven.append(key)
        if mean+Z_LO*scale <= 0:
            possible.append(key)
    return tuple(proven), tuple(possible)


def reference_hypervolume(objectives, eligible_keys, capacity=3):
    """Exact O(capacity*m^2) suffix DP on the minimization frontier.

    If j is the first selected point and i the next, its disjoint left strip
    contributes (x_i-x_j)*(1-y_j); the remaining area is the suffix starting i.
    This uses neither the production optimizer nor its convex-hull recurrence.
    """
    points = tuple(tuple(map(F, row)) for row in objectives)
    frontier, best_y = [], None
    for key in sorted(eligible_keys, key=lambda k: (*points[k], k)):
        x, y = points[key]
        if best_y is None or y < best_y:
            frontier.append((x, y, key))
            best_y = y
    best = (F(0), ())
    previous = {}
    for size in range(1, min(capacity, len(frontier))+1):
        current = {}
        for j, (x, y, key) in enumerate(frontier):
            choices = [((1-x)*(1-y), (key,))] if size == 1 else [
                ((frontier[i][0]-x)*(1-y)+value, tuple(sorted((key,)+keys)))
                for i, (value, keys) in previous.items() if i > j]
            if choices:
                current[j] = min(choices, key=lambda pair: (-pair[0], pair[1]))
                if (-current[j][0], current[j][1]) < (-best[0], best[1]):
                    best = current[j]
        previous = current
    return best


def portfolio_area(objectives, keys):
    """Direct union area from horizontal strips, only for the small fixtures."""
    pairs = sorted(tuple(map(F, objectives[k])) for k in keys)
    total, previous_x, best_y = F(0), F(0), F(1)
    for x, y in pairs:
        total += (x-previous_x)*(1-best_y)
        previous_x, best_y = x, min(best_y, y)
    return total+(1-previous_x)*(1-best_y)


def check_saved_panel(directory):
    """Read the new panel once and compare its nine truths against this reference."""
    import gzip
    import json
    from pathlib import Path

    directory = Path(directory)
    definitions = json.loads((directory/'model_definitions.json').read_text(encoding='utf8'))
    truths = json.loads((directory/'evaluation_inputs/truths.json').read_text(encoding='utf8'))['worlds']
    gradients = {row['id']: row['coefficients_exact'] for row in definitions['gradients']}
    models = {row['id']: row for row in definitions['models']}
    assert len(models) == len(truths) == 9
    assert definitions['budget_per_method'] == 3125 and definitions['capacity'] == 3
    publics = {}
    for scale in definitions['scales']:
        with gzip.open(directory/'public'/f"{scale['id']}.json.gz", 'rt', encoding='utf8') as stream:
            publics[scale['id']] = json.load(stream)
        assert set(publics[scale['id']]) == {
            'features', 'scales', 'objectives', 'offsets', 'intercept_bounds', 'variance_bounds',
            'capacity', 'regression_rank', 'slope_domain', 'reference', 'public_identity'}
    records = []
    assert {truth['model_id'] for truth in truths} == set(models)
    for truth in truths:
        model = models[truth['model_id']]
        assert (truth['gradient_id'], truth['scale_id']) == (model['gradient_id'], model['scale_id'])
        public = publics[model['scale_id']]
        assert len(public['features']) == 3125
        proven, possible = direct_feasibility(public['features'], gradients[model['gradient_id']],
                                              public['scales'], public['offsets'])
        assert proven == tuple(truth['feasible_keys'])
        assert possible == tuple(truth['possibly_feasible_keys'])
        assert tuple(sorted(set(possible)-set(proven))) == tuple(truth['uncertain_keys'])
        lower, reference_keys = reference_hypervolume(public['objectives'], proven, 3)
        upper = lower if possible == proven else reference_hypervolume(public['objectives'], possible, 3)[0]
        assert (lower, upper) == (F(truth['optimum_lower_exact']), F(truth['optimum_upper_exact']))
        selected = tuple(truth['optimizer_keys'])
        assert len(set(selected)) == len(selected) <= 3 and set(selected) <= set(proven)
        assert portfolio_area(public['objectives'], selected) == lower
        records.append(dict(model_id=model['id'], feasible_count=len(proven),
                            possible_count=len(possible), optimum_lower_exact=str(lower),
                            optimum_upper_exact=str(upper), reference_optimizer_keys=list(reference_keys)))
    return records


def test_reference_dp_matches_exhaustive_small_portfolios():
    objectives = [('1/10', '4/5'), ('1/4', '3/5'), ('1/2', '1/3'),
                  ('4/5', '1/10'), ('1/2', '1/3'), ('3/5', '3/5'), (1, 1)]
    for capacity in range(4):
        expected = max((portfolio_area(objectives, keys)
                        for size in range(capacity+1)
                        for keys in combinations(range(len(objectives)), size)), default=F(0))
        value, keys = reference_hypervolume(objectives, range(len(objectives)), capacity)
        assert value == expected == portfolio_area(objectives, keys)
        assert len(keys) <= capacity
    assert reference_hypervolume(objectives, [], 3) == (F(0), ())


def test_direct_truth_uses_every_coefficient_and_scale():
    features = [(1, 0, 0), (1, 1, 0), (1, 0, 1), (1, 1, 1)]
    proven, possible = direct_feasibility(features, ('-2', '1', '-1'), ('1', '1', '1', '2'))
    assert proven == possible == (0, 2)


def test_direct_truth_preserves_percentile_bracket_ambiguity():
    features = [(1, 0), (1, 1)]
    proven, possible = direct_feasibility(features, (-Z_HI, Z_HI-Z_LO), (1, 1))
    assert proven == (0,) and possible == (0, 1)
