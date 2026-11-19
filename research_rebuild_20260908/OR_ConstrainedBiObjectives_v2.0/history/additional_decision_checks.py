#!/usr/bin/env python3
"""Independent decision/statistical examples for the 2026-09-08 repository audit.

This file does not import repository code or reproduce any archived experiment.
Examples test mathematical claims and evaluation failure modes, not the observed
frequency or impact of a repository defect. Requires Python 3.10+, NumPy, SciPy.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import numpy as np
from scipy.stats import norm


def bernoulli_kl(p: float, q: float) -> float:
    if not (0.0 < p < 1.0 and 0.0 < q < 1.0):
        raise ValueError('Probabilities must be strictly between zero and one.')
    return p * math.log(p/q) + (1-p) * math.log((1-p)/(1-q))


def atkinson_positive(values: np.ndarray) -> float:
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or len(values) == 0 or np.any(values <= 0):
        raise ValueError('This expression requires a nonempty positive vector.')
    return float(1 - np.exp(np.mean(np.log(values))) / np.mean(values))


def checks() -> dict:
    # Same first two moments, different probability of meeting a threshold.
    threshold = float(norm.ppf(0.95))
    atoms, weights = np.array([-1/3, 3.0]), np.array([0.9, 0.1])
    mean = float(weights @ atoms)
    variance = float(weights @ ((atoms-mean)**2))
    event_p = float(weights @ (atoms <= threshold))
    assert abs(mean) < 1e-14 and abs(variance-1) < 1e-14
    assert event_p < 0.95

    # Exact expected excess Bernoulli log loss equals KL, not an informal proxy.
    p, q = 0.94, 0.97
    cross_entropy = -p*math.log(q)-(1-p)*math.log(1-q)
    entropy = -p*math.log(p)-(1-p)*math.log(1-p)
    kl = bernoulli_kl(p, q)
    assert abs(cross_entropy-entropy-kl) < 1e-14
    assert kl >= 2*(p-q)**2 - 1e-14

    # All other designs have identical laws in these two worlds.
    # With at most one Bernoulli response from the only informative design,
    # TV=.02 and equal-prior minimum testing error=(1-TV)/2=.49.
    p0, p1, delta = 0.94, 0.96, 0.05
    one_call_information = bernoulli_kl(p0, p1)
    necessary_information = bernoulli_kl(1-delta, delta)
    assert one_call_information < necessary_information

    # This is NOT a counterexample to classical nonnegative Bayesian EVSI.
    # The admissible action set changes with posterior predictive safety.
    safe_prior = 0.95
    prior_filtered_value = 1.0
    expected_reclassified_value = safe_prior * 1 + (1-safe_prior) * 0
    filtered_lookahead_change = expected_reclassified_value-prior_filtered_value
    fixed_latent_utility_prior = safe_prior
    fixed_latent_utility_post = safe_prior
    assert filtered_lookahead_change < 0
    assert abs(fixed_latent_utility_post-fixed_latent_utility_prior) < 1e-14

    # Toy selection example, NOT actual traffic data.
    old_complete_cohort = np.array([2.,2.,30.])
    new_completed_only = np.array([2.,2.])
    new_full_cohort = np.array([2.,2.,40.])
    assert new_completed_only.mean() < old_complete_cohort.mean()
    assert new_full_cohort.mean() > old_complete_cohort.mean()

    small_dimension = 3
    directions = np.array([[0.,-0.4307272993,-0.8416212336],
                           [0., 0.4307272993, 0.8416212336]])
    covariance_rank = int(np.linalg.matrix_rank(directions.T @ directions))
    assert covariance_rank == 1 < small_dimension

    return {
        'scope':'Independent mathematical checks only; no repository optimization or traffic run',
        'review_commit':'0dc83b5cb7465c1d17f3813c62040c0d832203bc',
        'same_moments_different_tails':{
            'threshold':threshold,'normal_event_probability':0.95,
            'two_point_mean':mean,'two_point_variance':variance,
            'two_point_event_probability':event_p,
            'conclusion':'Even oracle mean and variance do not determine a general chance constraint.'},
        'bernoulli_score_identity':{
            'true_p':p,'forecast_q':q,'expected_excess_logloss':cross_entropy-entropy,
            'kl':kl,'pinsker_lower_bound':2*(p-q)**2},
        'one_call_information_barrier':{
            'p_world0':p0,'p_world1':p1,'required_reliability':0.95,
            'one_call_kl':one_call_information,
            'kl_necessary_for_uniform_error_at_most_005':necessary_information,
            'equal_prior_minimum_error_after_one_informative_call':(1-abs(p1-p0))/2,
            'assumption':'All other designs are uninformative for distinguishing the two worlds.'},
        'posterior_dependent_admissibility':{
            'filtered_prior_value':prior_filtered_value,
            'expected_filtered_posterior_value':expected_reclassified_value,
            'filtered_value_change':filtered_lookahead_change,
            'fixed_latent_utility_EVSI':fixed_latent_utility_post-fixed_latent_utility_prior,
            'scope':'The negative number concerns a changing admissibility criterion, not classical EVSI.'},
        'completion_selection_toy':{
            'old_full_cohort_mean':float(old_complete_cohort.mean()),
            'new_completed_only_mean':float(new_completed_only.mean()),
            'new_full_cohort_mean':float(new_full_cohort.mean()),
            'old_atkinson':atkinson_positive(old_complete_cohort),
            'new_completed_only_atkinson':atkinson_positive(new_completed_only),
            'new_full_cohort_atkinson':atkinson_positive(new_full_cohort)},
        'atkinson_cost_diagnostic':{
            'scale_invariance_check':[
                atkinson_positive(np.array([1.,2.,4.])),
                atkinson_positive(np.array([10.,20.,40.]))],
            'near_zero_entry_value':atkinson_positive(np.array([1e-15,1.,1.])),
            'scope':'Mathematical behavior of the index; does not assert actual zero-delay observations.'},
        'two_centered_fantasies':{
            'dimension':small_dimension,'empirical_covariance_rank':covariance_rank,
            'conclusion':'Two centered equal-weight vectors cannot match a full-rank 3D covariance.'}
    }


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    text=json.dumps(checks(),ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(text,encoding='utf8')
    print(text)

if __name__=='__main__':
    main()
