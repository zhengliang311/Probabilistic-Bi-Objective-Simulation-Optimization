"""Counted, outward one-dimensional radial Gaussian calibration primitives.

Only fixed precision and nu=3119 are supported. The engine is shared by public
preparation and all queries. Time/work limits count numerical computation, not
simulation responses. Earlier numerical modules are left unchanged.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction as F
import heapq
import math
import time

from .certified_numeric import Interval, PRECISION, normal_cdf_interval, pi_interval

DEGREES = 3119
RECURRENCE_TERMS = 1559
assert PRECISION == 80


def _exact(value):
    if isinstance(value, bool) or not isinstance(value, (F, int, str)):
        raise TypeError("Require exact rational inputs")
    return F(value)


def _interval(value):
    if isinstance(value, Interval):
        return value
    if isinstance(value, (tuple, list)) and len(value) == 2:
        lo, hi = map(_exact, value)
        if lo > hi:
            raise ValueError("Unordered interval")
        return Interval(Interval.point(lo).lo, Interval.point(hi).hi)
    return Interval.point(_exact(value))


def _record(value):
    return [str(F(value.lo)), str(F(value.hi))]


def _pair_record(value):
    return [str(value[0]), str(value[1])]


def _probability(value):
    lower, upper = max(Decimal(0), value.lo), min(Decimal(1), value.hi)
    if lower > upper:
        error = ArithmeticError("Probability enclosure is disjoint from [0,1]")
        error.partial_record = {"raw_interval": _record(value)}
        raise error
    return Interval(lower, upper)


class BudgetExceeded(RuntimeError):
    def __init__(self, reason, partial_record=None):
        super().__init__(reason)
        self.reason = reason
        self.partial_record = partial_record


class RadialCDFEngine:
    """Shared scalar cache and observable half-integer recurrence accounting.

    A scalar recurrence is an atomic numerical operation: the timer is checked
    before it starts, not between its 1559 terms. Its next caller must check
    again. A partly built interval/node can therefore exhaust its allowance;
    the tree retains its previously committed parent and all paid point work.
    """
    def __init__(self, *, started, clock=time.perf_counter, seconds=600.0, point_limit=8192):
        if isinstance(started, bool) or not isinstance(started, (int,float)) or not math.isfinite(started):
            raise ValueError("Finite shared start time required")
        if isinstance(seconds, bool) or not isinstance(seconds, (int,float)) or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError("Positive finite seconds limit required")
        if type(point_limit) is not int or point_limit < 0:
            raise ValueError("Nonnegative scalar point allowance required")
        self.started, self.clock, self.seconds, self.point_limit = started, clock, seconds, point_limit
        self._last_elapsed = 0.0
        self._counts = Counter({name:0 for name in (
            "cdf_point_requests","cache_hits","cache_misses","point_attempts","point_completed","point_failed",
            "recurrence_terms_completed","recurrence_updates_completed","cdf_interval_requests","sf_interval_requests",
            "normal_cdf_requests","explicit_sqrt_requests","explicit_exp_requests",
            "chi6_sf_requests","chi6_cache_hits","chi6_formula_attempts","chi6_formula_completed","chi6_formula_failed",
            "chi6_cdf_requests","radial_survival_requests","radial_mass_requests",
            "budget_rejections","node_attempts","node_completed","split_attempts","split_completed")})
        self._cache, self._chi6_cache = {}, {}
        self.point_records, self.chi6_records, self.budget_events = [], [], []

    def elapsed_seconds(self):
        elapsed = self.clock()-self.started
        if not math.isfinite(elapsed) or elapsed < 0 or elapsed < self._last_elapsed:
            raise ValueError("Shared clock must remain finite and monotone")
        self._last_elapsed = elapsed
        return elapsed

    def check_budget(self, operation, *, require_point=False):
        elapsed = self.elapsed_seconds()
        reason = ("time_budget_exhausted" if elapsed >= self.seconds else
                  "point_budget_exhausted" if require_point and self._counts["point_attempts"] >= self.point_limit else None)
        if reason is not None:
            self._counts["budget_rejections"] += 1
            event = {"reason":reason,"operation":str(operation),"elapsed_seconds":elapsed,
                     "point_attempts":self._counts["point_attempts"],"point_limit":self.point_limit}
            self.budget_events.append(event)
            raise BudgetExceeded(reason, deepcopy(event))
        return elapsed

    def counts(self):
        return dict(self._counts)

    def cdf_point(self, value):
        q = _exact(value)
        if q < 0:
            raise ValueError("Nonnegative chi-square argument required")
        self._counts["cdf_point_requests"] += 1
        self.check_budget("cdf_point_request")
        key = (q, DEGREES, PRECISION)
        if key in self._cache:
            self._counts["cache_hits"] += 1
            return self._cache[key][0]
        self._counts["cache_misses"] += 1
        try:
            before = self.check_budget("uncached_cdf_point", require_point=True)
        except BudgetExceeded as error:
            error.partial_record = {"requested_q_exact":str(q),"budget":error.partial_record}
            raise
        self._counts["point_attempts"] += 1
        record = {"point_id":len(self.point_records),"q_exact":str(q),"degrees":DEGREES,
                  "precision":PRECISION,"status":"started","before_seconds":before,
                  "after_seconds":None,"recurrence_terms_completed":0,"recurrence_updates_completed":0,
                  "cdf_interval":None,"failure":None}
        self.point_records.append(record)
        correction = term = None
        try:
            if q == 0:
                result = Interval.point(0)
                record.update(normal_base_interval=None,initial_term_interval=None,correction_interval=None,
                              raw_cdf_interval=_record(result),zero_argument_identity=True)
            else:
                argument = Interval.point(q)
                u = argument/2
                self._counts["explicit_sqrt_requests"] += 1
                root = argument.sqrt()
                self._counts["normal_cdf_requests"] += 1
                base = 2*normal_cdf_interval(root)-1
                self._counts["explicit_sqrt_requests"] += 1
                factor = (u/pi_interval()).sqrt()
                self._counts["explicit_exp_requests"] += 1
                exponential = (-u).exp()
                term = 2*factor*exponential
                record.update(normal_base_interval=_record(base),initial_term_interval=_record(term),
                              argument_interval=_record(argument),zero_argument_identity=False)
                correction = Interval.point(0)
                for j in range(RECURRENCE_TERMS):
                    correction = correction+term
                    record["recurrence_terms_completed"] += 1
                    self._counts["recurrence_terms_completed"] += 1
                    if j+1 < RECURRENCE_TERMS:
                        term = term*u/F(2*j+3,2)
                        record["recurrence_updates_completed"] += 1
                        self._counts["recurrence_updates_completed"] += 1
                raw = base-correction
                record.update(correction_interval=_record(correction),raw_cdf_interval=_record(raw))
                result = _probability(raw)
            record.update(status="completed",cdf_interval=_record(result),after_seconds=self.elapsed_seconds())
            record["atomic_seconds"] = record["after_seconds"]-before
            record["finished_after_deadline"] = record["after_seconds"] >= self.seconds
            self._counts["point_completed"] += 1
            self._cache[key] = (result, record["point_id"])
            return result
        except Exception as error:
            self._counts["point_failed"] += 1
            record.update(status="failed",after_seconds=self.elapsed_seconds(),
                          partial_correction_interval=_record(correction) if correction is not None else None,
                          partial_term_interval=_record(term) if term is not None else None,
                          failure={"exception_type":type(error).__name__,"message":str(error),
                                   "nested_partial_record":deepcopy(getattr(error,"partial_record",None))})
            record["atomic_seconds"] = record["after_seconds"]-before
            error.partial_record = {"phase":"scalar_chi_square_recurrence","point_record":deepcopy(record)}
            raise

    def cdf_interval(self, value):
        self._counts["cdf_interval_requests"] += 1
        if isinstance(value, Interval):
            lo, hi = F(value.lo), F(value.hi)
        else:
            lo = hi = _exact(value)
        if lo < 0:
            raise ValueError("Nonnegative chi-square interval required")
        left = self.cdf_point(lo)
        right = left if hi == lo else self.cdf_point(hi)
        return Interval(left.lo,right.hi)

    def sf_record(self, value):
        self._counts["sf_interval_requests"] += 1
        if isinstance(value, Interval):
            lo, hi = F(value.lo), F(value.hi)
        else:
            lo = hi = _exact(value)
        cdf = self.cdf_interval(value)
        result = _probability(1-cdf)
        ids = [self._cache[(q,DEGREES,PRECISION)][1] for q in (lo,hi)]
        return result, {"argument_interval":[str(lo),str(hi)],"cdf_interval":_record(cdf),
                        "sf_interval":_record(result),"point_ids":ids}

    def sf_interval(self, value):
        return self.sf_record(value)[0]

    def _chi6_sf_point(self, q):
        q = _exact(q)
        if q < 0:
            raise ValueError("Nonnegative chi-square-six argument required")
        self._counts["chi6_sf_requests"] += 1
        self.check_budget("chi_square6_sf")
        if q in self._chi6_cache:
            self._counts["chi6_cache_hits"] += 1
            return self._chi6_cache[q][0]
        before = self.check_budget("chi_square6_finite_formula")
        self._counts["chi6_formula_attempts"] += 1
        record = {"chi6_id":len(self.chi6_records),"q_exact":str(q),"precision":PRECISION,
                  "status":"started","before_seconds":before}
        self.chi6_records.append(record)
        try:
            if q == 0:
                result = Interval.point(1)
            else:
                u = Interval.point(q)/2
                self._counts["explicit_exp_requests"] += 1
                result = _probability((-u).exp()*(1+u+u.square()/2))
            self._counts["chi6_formula_completed"] += 1
            record.update(status="completed",sf_interval=_record(result),after_seconds=self.elapsed_seconds())
            self._chi6_cache[q] = (result,record["chi6_id"])
            return result
        except Exception as error:
            self._counts["chi6_formula_failed"] += 1
            record.update(status="failed",after_seconds=self.elapsed_seconds(),
                          exception_type=type(error).__name__,message=str(error))
            error.partial_record = {"phase":"chi_square6_finite_formula","record":deepcopy(record),
                                    "nested_failure":deepcopy(getattr(error,"partial_record",None))}
            raise

    def chi_square6_cdf(self, value):
        self._counts["chi6_cdf_requests"] += 1
        if isinstance(value, Interval):
            lo, hi = F(value.lo), F(value.hi)
        else:
            lo = hi = _exact(value)
        left = self._chi6_sf_point(lo)
        right = left if hi == lo else self._chi6_sf_point(hi)
        return _probability(1-Interval(right.lo,left.hi))

    def radial_survival(self, h):
        h = _exact(h)
        if h < 0:
            raise ValueError("Nonnegative radial endpoint required")
        self._counts["radial_survival_requests"] += 1
        return self._chi6_sf_point(h*h)

    def radial_mass_record(self, left, right):
        left, right = _exact(left), _exact(right)
        if not 0 <= left < right:
            raise ValueError("Require an ordered nonempty nonnegative interval")
        self._counts["radial_mass_requests"] += 1
        a, b = self.radial_survival(left), self.radial_survival(right)
        raw = a-b
        result = _probability(raw)
        return result, {"left_exact":str(left),"right_exact":str(right),
                        "left_survival_interval":_record(a),"right_survival_interval":_record(b),
                        "chi6_point_ids":[self._chi6_cache[left*left][1],self._chi6_cache[right*right][1]],
                        "raw_mass_interval":_record(raw),"mass_interval":_record(result)}

    def radial_mass(self, left, right):
        return self.radial_mass_record(left,right)[0]

    def state(self):
        return {"degrees":DEGREES,"precision":PRECISION,"point_limit":self.point_limit,
                "shared_seconds_limit":self.seconds,"elapsed_seconds":self.elapsed_seconds(),
                "counts":self.counts(),"point_records":deepcopy(self.point_records),
                "chi6_records":deepcopy(self.chi6_records),"budget_events":deepcopy(self.budget_events),
                "cdf_cache_entries":[{"q_exact":str(q),"degrees":df,"precision":precision,"point_id":record_id}
                                     for (q,df,precision),(value,record_id) in self._cache.items()],
                "scope":"Counts describe deterministic numerical work, not simulation evaluations. Explicit exp/sqrt requests exclude opaque internal operations inside the reused normal CDF and pi primitives. Scalar misses include preparation and all queries; failed recurrence progress remains recorded.",
                "simulation_evaluations":0,"statistical_fits":0,"recommendations":0}


def _geometry(record):
    if record.get("rank") != 6 or record.get("degrees") != DEGREES or record.get("sample_count") != 3125:
        raise ValueError("Require the fixed rank-six, N3125, nu3119 geometry")
    low2, high2 = _exact(record["k_min_squared_exact"]), _exact(record["k_max_squared_exact"])
    low, high = _interval(record["k_min_interval"]), _interval(record["k_max_interval"])
    if not 0 < low2 <= high2 or low.lo <= 0 or high.lo <= 0:
        raise ValueError("Positive ordered squared k extrema required")
    if not F(low.lo)**2 <= low2 <= F(low.hi)**2 or not F(high.lo)**2 <= high2 <= F(high.hi)**2:
        raise ValueError("k intervals do not enclose the declared exact squared extrema")
    return {"rank":6,"degrees":DEGREES,"sample_count":3125,
            "k_min_squared_exact":str(low2),"k_max_squared_exact":str(high2),
            "k_min_interval":_record(low),"k_max_interval":_record(high),
            "public_identity":record.get("public_identity"),"prepared_identity":record.get("prepared_identity")}


def rbar_record(h, critical, geometry):
    h, critical = _exact(h), _exact(critical)
    if h < 0 or critical < 0:
        raise ValueError("Nonnegative h and c required")
    geometry = _geometry(geometry)
    if h == critical:
        return Interval.point(1), {"h_exact":str(h),"critical_exact":str(critical),
            "branch":"h_equals_c_identity","k_interval":None,"ratio_interval":["1","1"]}
    branch = "k_max" if h < critical else "k_min"
    k = _interval(geometry[branch+"_interval"])
    endpoints = tuple((h+F(v))/(critical+F(v)) for v in (k.lo,k.hi))
    lo, hi = min(endpoints), max(endpoints)
    ratio = Interval(Interval.point(lo).lo,Interval.point(hi).hi)
    return ratio, {"h_exact":str(h),"critical_exact":str(critical),"branch":branch,
                   "k_interval":_record(k),"exact_endpoint_ratios":[str(v) for v in endpoints],
                   "ratio_interval":_record(ratio)}


def rbar_interval(h, critical, geometry):
    if isinstance(h,Interval):
        left = rbar_record(F(h.lo),critical,geometry)[0]
        right = rbar_record(F(h.hi),critical,geometry)[0]
        return Interval(left.lo,right.hi)
    return rbar_record(h,critical,geometry)[0]


class RadialCDFPartition:
    """One c, one root, and atomic binary updates of a radial interval tree."""
    def __init__(self, geometry, critical, *, engine, radius=F(8)):
        self.geometry = _geometry(geometry)
        self.critical, self.radius = _exact(critical), _exact(radius)
        if self.critical < 0 or self.radius <= 0:
            raise ValueError("Nonnegative c and positive finite radius required")
        self.engine = engine
        self._initial_counts = engine.counts()
        self._nodes, self._heap, self._trace, self._leaf_ids = [], [], [], set()
        self._special_split_pending = 0 < self.critical < self.radius
        engine.check_budget("radial_partition_root")
        try:
            self.tail_mass = engine.radial_survival(self.radius)
            root = self._build_node(F(0),self.radius,None,0)
            self._commit(root)
        except Exception as error:
            error.partial_record = {"phase":"radial_partition_initialization","critical_exact":str(self.critical),
                                    "radius_exact":str(self.radius),"nested_failure":deepcopy(getattr(error,"partial_record",None)),
                                    "engine_counts":engine.counts()}
            raise

    def _build_node(self, left, right, parent, node_id):
        self.engine.check_budget("radial_node")
        self.engine._counts["node_attempts"] += 1
        record = {"id":node_id,"parent_id":parent,"left_exact":str(left),"right_exact":str(right),
                  "box":[str(left),str(right)],"critical_exact":str(self.critical),"children":[]}
        try:
            mass, mass_record = self.engine.radial_mass_record(left,right)
            record.update(mass_interval=_record(mass),radial_mass_record=mass_record,endpoint_records=[])
            values = []
            for h in (left,right):
                ratio, ratio_record = rbar_record(h,self.critical,self.geometry)
                argument = DEGREES*ratio.square()
                sf, sf_record = self.engine.sf_record(argument)
                record["endpoint_records"].append({"ratio":ratio_record,"chi_square_sf":sf_record})
                values.append(sf)
            integrand = Interval(values[1].lo,values[0].hi)
            bound = _probability(integrand*mass)
            intrinsic = (F(bound.lo),F(bound.hi))
            record.update(integrand_interval=_record(integrand),intrinsic_bounds=[_pair_record(intrinsic)],
                          effective_bounds=[_pair_record(intrinsic)],priority_width_exact=str(intrinsic[1]-intrinsic[0]))
            self.engine._counts["node_completed"] += 1
            return record
        except Exception as error:
            error.partial_record = {"phase":"radial_node","partial_node":record,
                                    "nested_failure":deepcopy(getattr(error,"partial_record",None)),
                                    "engine_counts":self.engine.counts()}
            raise

    def _commit(self, node):
        self._nodes.append(node)
        self._leaf_ids.add(node["id"])
        heapq.heappush(self._heap,(-F(node["priority_width_exact"]),node["id"]))

    def step(self):
        self.engine.check_budget("radial_atomic_split")
        self.engine._counts["split_attempts"] += 1
        node_id = 0 if self._special_split_pending else self._heap[0][1]
        node = self._nodes[node_id]
        left,right = F(node["left_exact"]),F(node["right_exact"])
        split_at = self.critical if self._special_split_pending else (left+right)/2
        kind = "critical_branch_split" if self._special_split_pending else "interval_midpoint"
        before = self.summary()
        staged = []
        try:
            staged.append(self._build_node(left,split_at,node_id,len(self._nodes)))
            staged.append(self._build_node(split_at,right,node_id,len(self._nodes)+1))
            updates = {}
            pending = node_id
            child_bounds = [tuple(map(F,child["effective_bounds"][0])) for child in staged]
            while True:
                original = tuple(map(F,self._nodes[pending]["effective_bounds"][0]))
                combined = (sum(value[0] for value in child_bounds),sum(value[1] for value in child_bounds))
                refined = (max(original[0],combined[0]),min(original[1],combined[1]))
                if refined[0] > refined[1]:
                    error = ArithmeticError("Radial parent and child enclosures are disjoint")
                    error.partial_record = {"node_id":pending,"old_bounds":_pair_record(original),
                                            "child_sum":_pair_record(combined),"candidate":_pair_record(refined)}
                    raise error
                updates[pending] = refined
                parent = self._nodes[pending]["parent_id"]
                if parent is None:
                    break
                child_bounds = [updates.get(cid,tuple(map(F,self._nodes[cid]["effective_bounds"][0])))
                                for cid in self._nodes[parent]["children"]]
                pending = parent
        except Exception as error:
            error.partial_record = {"phase":"radial_atomic_split","selected_node_id":node_id,
                                    "split_at_exact":str(split_at),"split_kind":kind,
                                    "completed_uncommitted_children":deepcopy(staged),
                                    "nested_failure":deepcopy(getattr(error,"partial_record",None)),
                                    "preserved_summary":before,"engine_counts":self.engine.counts()}
            raise
        # Both children and every ancestor intersection have succeeded.
        selected = heapq.heappop(self._heap)
        if selected[1] != node_id:
            raise AssertionError("The special split can only be applied to the initial root")
        self._leaf_ids.remove(node_id)
        for child in staged:
            self._commit(child)
        node["children"] = [child["id"] for child in staged]
        for changed,bounds in updates.items():
            self._nodes[changed]["effective_bounds"] = [_pair_record(bounds)]
        self._special_split_pending = False
        self.engine._counts["split_completed"] += 1
        trace = {"step_index":len(self._trace)+1,"selected_node_id":node_id,"split_at_exact":str(split_at),
                 "split_kind":kind,"children":node["children"],"leaf_count_before":before["leaf_count"],
                 "leaf_count_after":len(self._leaf_ids),"root_inside_bounds_before":before["inside_probability_bounds"],
                 "root_inside_bounds_after":deepcopy(self._nodes[0]["effective_bounds"]),
                 "engine_counts_after":self.engine.counts()}
        self._trace.append(trace)
        return deepcopy(trace)

    def summary(self):
        inside = tuple(map(F,self._nodes[0]["effective_bounds"][0]))
        tail = F(self.tail_mass.hi)
        counts = self.engine.counts()
        local = {key:value-self._initial_counts.get(key,0) for key,value in counts.items()}
        return {"leaf_count":len(self._leaf_ids),"step_count":len(self._trace),
                "critical_exact":str(self.critical),"critical_values_exact":[str(self.critical)],
                "inside_probability_bounds":[_pair_record(inside)],
                "probability_bounds":[_pair_record((inside[0],min(F(1),inside[1]+tail)))],
                "tail_mass_upper_exact":str(tail),"tail_mass_interval":_record(self.tail_mass),
                "maximum_inside_width_exact":str(inside[1]-inside[0]),
                "special_split_pending":self._special_split_pending,
                "cost_counts":local,"engine_counts":counts,
                "committed_node_count":len(self._nodes)}

    def state(self):
        return {**self.summary(),"geometry":deepcopy(self.geometry),"radius_exact":str(self.radius),
                "nodes":deepcopy(self._nodes),"leaf_ids":sorted(self._leaf_ids),"split_trace":deepcopy(self._trace),
                "scope":"Radial sufficient-condition CDF, not the exact finite-direction CDF. All interval mass and contribution bounds are retained; a single omitted radial tail is added only to the upper endpoint. Query-local engine deltas must be frozen when this query closes before later shared-engine work.",
                "simulation_evaluations":0}
