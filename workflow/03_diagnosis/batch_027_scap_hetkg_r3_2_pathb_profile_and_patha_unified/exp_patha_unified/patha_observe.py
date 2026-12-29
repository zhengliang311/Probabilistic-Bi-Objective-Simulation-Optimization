"""Read-only telemetry on classes local to one R26_PathA.config() call."""
import numpy as np
from scipy.special import ndtr, ndtri


def observe(r):
    """Count priced allocations and first actions without making extra solver calls."""
    Plan = r["Policy"].choose.__globals__["Plan"]
    depth, kg, compare = Plan.depth, Plan.kg, Plan.compare
    stats = dict(decisions=0, paid_first_actions=0, fresh_first_actions=0,
                 depth_calls=0, full_depth_hits=0, zero_bound_fallbacks=0,
                 menu_prices=0, exact_count_ties=0, winning_count_ties=0,
                 switchable=0, switches=0, challenger_switchable=0, challenger_switches=0)
    priced = []

    def measured_depth(self, i, H):
        k = depth(self, i, H)
        stats["depth_calls"] += 1
        if k == H // 2:
            stats["full_depth_hits"] += 1
            # An endpoint maximizer can have positive value. At the returned k,
            # the largest quantile suffices to distinguish an all-zero bound.
            M, L = self.M[i, i], self.L[i, i]
            s = M/(1+2*k*M/self.noise[i]) + self.t[i]**2*L/(1+k*L/2)
            u = ndtr((np.sqrt(max(0., self.K_plan[i, i]-s))*ndtri(63/64)-self.g[i])/np.sqrt(s))
            area = np.prod((1-self.f[i]).clip(0))
            stats["zero_bound_fallbacks"] += int(self.prize-4*area*(1-u) <= 0)
        return k

    def measured_kg(self, actions, normals):
        values = kg(self, actions, normals)
        counts = tuple(np.bincount(actions, minlength=2*self.m))
        priced.append((actions[0], counts))
        return values

    def measured_compare(self, plan, rng, X, H):
        priced.clear()
        h, scores = compare(self, plan, rng, X, H)
        assert len(priced) == len(scores)
        stats["decisions"] += 1
        stats["paid_first_actions" if self.paid[h % self.m] else "fresh_first_actions"] += 1
        stats["switchable"] += int(len({a for a, _ in priced}) > 1)
        stats["switches"] += int(h != plan[0])
        if H >= 2 and self.label is not None and self.m + self.label != plan[0]:
            stats["challenger_switchable"] += 1
            stats["challenger_switches"] += int(h == self.m + self.label)
        # As in R26_ShadowA, count redundant prices separately from decisions
        # where the winning multiset can start with a different action.
        stats["menu_prices"] += len(scores)
        stats["exact_count_ties"] += len(priced) - len({c for _, c in priced})
        best = next(i for i, v in enumerate(scores) if v >= max(scores)-1e-12)
        first, winning = priced[best]
        assert first == h
        stats["winning_count_ties"] += int(any(a != h and c == winning for a, c in priced))
        return h, scores

    Plan.depth, Plan.kg, Plan.compare = measured_depth, measured_kg, measured_compare
    return stats


def smoke(A):
    """Check the registered B=46 Het-RZDT2 history on a disposable configuration."""
    r = A.config(A.P.ARM)
    Policy = r["Policy"]
    aq = Policy.choose.__globals__
    Plan = aq["Plan"]
    choose, proposals = Policy.choose, aq["proposals"]
    init, complete, compare, kg = Plan.__init__, Plan.complete, Plan.compare, Plan.kg
    stats = dict(cell=1, seed=100, budget=46, completions=0, forced=0, decisions=0,
                 anchor_checks=0, max_anchor_error=0., centered_draws=0,
                 min_centered_score=float("inf"), draw_blocks=0)
    child = np.random.default_rng([100, 1]).spawn(1)[0]
    live = expected = None

    def entering(self, *args):
        nonlocal live
        live = self
        assert self.cont is not self.rng
        result = choose(self, *args)
        assert self.cont.bit_generator.state == child.bit_generator.state
        stats["decisions"] += 1
        return result

    def slate(*args):
        assert args[4] is live.rng
        return proposals(*args)

    def anchored(self, *args):
        assert args[7] is live.rng
        init(self, *args)
        p = args[8]
        value = aq["solve"](self.f[self.paid], p[self.paid]).value
        err = float(abs(value - (p-.75) @ self.slope))
        assert err < 1e-12
        stats["max_anchor_error"] = max(stats["max_anchor_error"], err)
        stats["anchor_checks"] += 1

    def funded(self, H, prefix, *args):
        seq = complete(self, H, prefix, *args)
        assert seq[:len(prefix)] == list(prefix)
        assert sum(1+h//self.m for h in seq) == H
        stats["completions"] += 1
        stats["forced"] += int(bool(prefix))
        return seq

    def isolated(self, plan, rng, X, H):
        nonlocal expected
        assert rng is live.cont and rng.bit_generator.state == child.bit_generator.state
        before = live.rng.bit_generator.state
        z = child.standard_normal((32, self.m))
        expected = np.vstack((z, -z))
        result = compare(self, plan, rng, X, H)
        assert rng.bit_generator.state == child.bit_generator.state
        assert live.rng.bit_generator.state == before
        stats["draw_blocks"] += 1
        return result

    def centered(self, actions, normals):
        assert np.array_equal(normals, expected)
        values = kg(self, actions, normals)
        low = float(values.min())
        assert low >= -1e-10
        stats["min_centered_score"] = min(stats["min_centered_score"], low)
        stats["centered_draws"] += len(values)
        return values

    Policy.choose, aq["proposals"] = entering, slate
    Plan.__init__, Plan.complete, Plan.compare, Plan.kg = anchored, funded, isolated, centered
    out = r["optimize"](A.P.ref.D.problem(1), 46, "SCAP-C", 100)
    assert out["total_evals"] == 46
    assert stats["anchor_checks"] == stats["draw_blocks"] == stats["decisions"] > 0
    assert stats["completions"] == stats["decisions"] + stats["forced"]
    assert stats["centered_draws"] == 64*stats["completions"]
    return dict(stats, rng_isolated=True)
