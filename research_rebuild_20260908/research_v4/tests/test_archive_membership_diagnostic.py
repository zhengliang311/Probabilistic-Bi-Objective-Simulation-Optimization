import numpy as np

from research_v4.candidates import propose_candidates
from research_v4.diagnose_archive_membership import chronological_pool_from_history
from research_v4.discrete import DiscreteDomain
from research_v4.tests.test_candidates import FixedModel


def test_reconstructed_retention_matches_original_and_preserves_fresh_candidates():
    domain = DiscreteDomain((range(11),) * 2)
    designs = [(1, 1), (5, 5), (9, 9)]
    means = [[0., 1.], [1., 100.], [1., 0.]]
    original = propose_candidates(
        domain, designs, means, np.zeros(3), [FixedModel(), FixedModel()],
        FixedModel(risk=True), np.random.default_rng(43), n_global=12, n_guided=24,
        n_paths=1, archive_cap=2, n_starts=2, origin_rule="sample_min", weight_rule="standard")
    assert original.pool_designs[:2] == ((1, 1), (5, 5))
    assert len(original.new_indices) > 0
    actual = ((1, 1), (9, 9)) + original.pool_designs[2:]
    events = [{"event": "responses", "phase": "initialization" if i == 0 else "learning",
               "design": point, "values": [[*means[i], -1.]] * 2}
              for i, point in enumerate(designs)]
    events.extend([
        {"event": "terminal_candidates", "archive_retained": 2},
        {"event": "responses", "phase": "validation", "design": [1, 1],
         "values": [[1e9, 1e9, 1.]] * 512},
    ])
    restored, calls, retained = chronological_pool_from_history(
        events, domain, actual, alpha=.05, archive_cap=2)
    assert restored == original.pool_designs
    assert restored[retained:] == actual[retained:]
    assert calls == 6
