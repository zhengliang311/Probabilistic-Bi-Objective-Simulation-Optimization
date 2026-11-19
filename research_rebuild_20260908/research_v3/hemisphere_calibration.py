"""Outward probability masses for the rank-six hemisphere projection norm."""
from copy import deepcopy
from fractions import Fraction as F

from .certified_numeric import Interval, PRECISION, normal_cdf_interval, pi_interval
from .radial_quantile_numeric import RadialCDFEngine, _exact, _probability, _record


class HemisphereCDFEngine(RadialCDFEngine):
    """Use T ~ (1/2) chi_5 + (1/2) chi_6 in the existing radial partition.

    The inherited scalar probability budget still counts only df=3119 CDF
    computations; chi_5 and mixture work have separate observable counters.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._chi5_cache, self._hemisphere_cache = {}, {}
        self.chi5_records, self.hemisphere_records = [], []
        self._chi5_normalizer = None
        for prefix in ('chi5', 'hemisphere'):
            for suffix in ('sf_requests', 'cache_hits', 'formula_attempts',
                           'formula_completed', 'formula_failed'):
                self._counts[prefix + '_' + suffix] = 0

    def chi5_survival(self, h):
        h = _exact(h)
        if h < 0:
            raise ValueError('Nonnegative chi-five radius required')
        self._counts['chi5_sf_requests'] += 1
        self.check_budget('chi5_survival')
        if h in self._chi5_cache:
            self._counts['chi5_cache_hits'] += 1
            return self._chi5_cache[h][0]
        before = self.check_budget('chi5_finite_formula')
        self._counts['chi5_formula_attempts'] += 1
        record = dict(chi5_id=len(self.chi5_records), h_exact=str(h),
                      precision=PRECISION, status='started', before_seconds=before)
        self.chi5_records.append(record)
        try:
            if h == 0:
                result = Interval.point(1)
            else:
                x = Interval.point(h)
                if self._chi5_normalizer is None:
                    self._counts['explicit_sqrt_requests'] += 1
                    self._chi5_normalizer = (2 / pi_interval()).sqrt()
                self._counts['normal_cdf_requests'] += 1
                gaussian_tail = 2 * (1 - normal_cdf_interval(x))
                self._counts['explicit_exp_requests'] += 1
                correction = self._chi5_normalizer * (-x.square()/2).exp() * (x+x*x.square()/3)
                result = _probability(gaussian_tail + correction)
                record.update(gaussian_tail_interval=_record(gaussian_tail),
                              correction_interval=_record(correction))
            record.update(status='completed', sf_interval=_record(result),
                          after_seconds=self.elapsed_seconds())
            self._counts['chi5_formula_completed'] += 1
            self._chi5_cache[h] = result, record['chi5_id']
            return result
        except Exception as error:
            self._counts['chi5_formula_failed'] += 1
            record.update(status='failed', exception_type=type(error).__name__,
                          message=str(error), after_seconds=self.elapsed_seconds())
            error.partial_record = dict(phase='chi5_finite_formula', record=deepcopy(record),
                                        nested_failure=deepcopy(getattr(error, 'partial_record', None)))
            raise

    def radial_survival(self, h):
        h = _exact(h)
        if h < 0:
            raise ValueError('Nonnegative hemisphere radius required')
        self._counts['radial_survival_requests'] += 1
        self._counts['hemisphere_sf_requests'] += 1
        self.check_budget('hemisphere_survival')
        if h in self._hemisphere_cache:
            self._counts['hemisphere_cache_hits'] += 1
            return self._hemisphere_cache[h][0]
        before = self.check_budget('hemisphere_mixture_formula')
        self._counts['hemisphere_formula_attempts'] += 1
        record = dict(hemisphere_id=len(self.hemisphere_records), h_exact=str(h),
                      precision=PRECISION, weights_exact=['1/2', '1/2'],
                      status='started', before_seconds=before)
        self.hemisphere_records.append(record)
        try:
            five = self.chi5_survival(h)
            record.update(chi5_id=self._chi5_cache[h][1], chi5_sf_interval=_record(five))
            six = self._chi6_sf_point(h*h)
            record.update(chi6_id=self._chi6_cache[h*h][1], chi6_sf_interval=_record(six))
            result = _probability((five + six) / 2)
            record.update(status='completed', sf_interval=_record(result),
                          after_seconds=self.elapsed_seconds())
            self._counts['hemisphere_formula_completed'] += 1
            self._hemisphere_cache[h] = result, record['hemisphere_id']
            return result
        except Exception as error:
            self._counts['hemisphere_formula_failed'] += 1
            record.update(status='failed', exception_type=type(error).__name__,
                          message=str(error), after_seconds=self.elapsed_seconds())
            error.partial_record = dict(phase='hemisphere_mixture_formula', record=deepcopy(record),
                                        nested_failure=deepcopy(getattr(error, 'partial_record', None)))
            raise

    def radial_mass_record(self, left, right):
        left, right = _exact(left), _exact(right)
        if not 0 <= left < right:
            raise ValueError('Require an ordered nonempty nonnegative interval')
        self._counts['radial_mass_requests'] += 1
        a, b = self.radial_survival(left), self.radial_survival(right)
        raw = a-b
        result = _probability(raw)
        ids = [self._hemisphere_cache[h][1] for h in (left, right)]
        return result, dict(left_exact=str(left), right_exact=str(right),
                            distribution='half_chi5_plus_half_chi6',
                            left_survival_interval=_record(a), right_survival_interval=_record(b),
                            hemisphere_point_ids=ids,
                            endpoint_components=[deepcopy(self.hemisphere_records[i]) for i in ids],
                            raw_mass_interval=_record(raw), mass_interval=_record(result))

    def state(self):
        return super().state() | {
            'radial_distribution': 'half_chi5_plus_half_chi6',
            'chi5_records': deepcopy(self.chi5_records),
            'hemisphere_records': deepcopy(self.hemisphere_records),
            'chi5_normalizer_interval': None if self._chi5_normalizer is None else _record(self._chi5_normalizer),
        }
