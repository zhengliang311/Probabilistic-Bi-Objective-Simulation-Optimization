"""Reachable shift-change regressions for the ED service model."""
import numpy as np
from engineering_cases.ed_staffing_24 import fcfs_service_starts


def test_fcfs_queue_does_not_rewind_after_capacity_drop():
    staffing = np.full(24, 2)
    staffing[0] = 3
    arrivals = np.array([.80, .81, .82, .90, .95])
    durations = np.array([.30, .34, .38, .50, .50])
    starts = fcfs_service_starts(staffing, arrivals, durations)
    np.testing.assert_allclose(starts, [.80, .81, .82, 1.15, 1.20])


def test_shift_increase_wakes_waiting_patient_before_completion():
    staffing = np.full(24, 3)
    staffing[0] = 2
    starts = fcfs_service_starts(staffing, np.array([.1, .2, .3, .4]),
                                 np.array([2., 2., .5, .5]))
    np.testing.assert_allclose(starts, [.1, .2, 1., 1.5])


def test_negative_time_warmup_crosses_midnight_without_clock_reset():
    staffing = np.full(24, 2)
    starts = fcfs_service_starts(staffing, np.array([-.2, -.1, .0, .1]),
                                 np.array([.5, .5, .5, .5]))
    np.testing.assert_allclose(starts, [-.2, -.1, .3, .4])
