import numpy as np
import pytest

from research_v4.run_tan_origin_ablation import experiment_streams


@pytest.mark.parametrize("comparison", ["origin", "weight", "archive"])
def test_matched_initial_designs_have_independent_physical_streams_across_arms(comparison):
    physical_stream_states = []
    initial_samples = []
    for model in ("isotropic", "ard"):
        numerical = []
        rules = {"origin": ("observed", "sample_min"), "weight": ("standard", "extreme"),
                 "archive": ("chronological", "predicted_front")}[comparison]
        for rule in rules:
            origin = rule if comparison == "origin" else "sample_min"
            initial, rngs, metadata = experiment_streams(
                2026092461, model, origin,
                weight_rule=rule if comparison == "weight" else None,
                terminal_archive_rule=rule if comparison == "archive" else None)
            initial_samples.append(initial.integers(101, size=(16, 5)))
            numerical.append([rngs[name].normal(size=16) for name in ("candidate", "utility")])
            for name in ("learning_response", "validation_response"):
                physical_stream_states.append(rngs[name].bit_generator.state["state"]["state"])
            assert metadata["origin_rule"] == origin
            assert metadata["weight_rule"] == (rule if comparison == "weight" else "standard")
            assert metadata["terminal_archive_rule"] == (rule if comparison == "archive" else "chronological")
        np.testing.assert_array_equal(numerical[0], numerical[1])
    for initial in initial_samples[1:]:
        np.testing.assert_array_equal(initial, initial_samples[0])
    assert len(set(physical_stream_states)) == 8
