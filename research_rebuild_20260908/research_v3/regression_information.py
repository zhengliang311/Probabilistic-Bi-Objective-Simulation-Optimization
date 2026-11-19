"""Fixed-design WLS ellipsoid inference with retained intercept information.

Only public features, known offsets/scales and deterministic objectives enter.
Rank-six offsets must be zero: that arm is not given a hidden mean surface.
The matched rank-one arm may use explicitly public known-shape offsets.
All original binary64 responses are converted to their exact rational values
before outward interval statistics. Ideal Gaussian sampling remains a model
assumption, not a property established for a finite random-number generator.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from fractions import Fraction as F
import hashlib
import json
import math

from .certified_numeric import Interval
from .budget_hypervolume import optimal_hypervolume

Z_PLUS = F(1281551565545, 10**12)
DEFAULT_QUANTUM = F(1, 10**12)


def _exact(value):
    if isinstance(value, F):
        return value
    if type(value) in (int, str):
        return F(value)
    raise TypeError('Use exact Fraction, integer or rational-string public values')


def _digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def _record(value):
    return [str(value.lo),str(value.hi)]


def _minimum(first,second):
    return Interval(min(first.lo,second.lo),min(first.hi,second.hi))


@dataclass(frozen=True)
class RegressionPublicProblem:
    features: tuple
    scales: tuple
    objectives: tuple
    offsets: tuple
    intercept_bounds: tuple = (F(-7,10),F(-1,5))
    variance_bounds: tuple = (F(1,2),F(8,5))
    capacity: int = 3
    public_identity: str = field(init=False)

    def __post_init__(self):
        for name in ('features','objectives'):
            object.__setattr__(self,name,tuple(tuple(_exact(v) for v in row) for row in getattr(self,name)))
        for name in ('scales','offsets','intercept_bounds','variance_bounds'):
            object.__setattr__(self,name,tuple(_exact(v) for v in getattr(self,name)))
        n=len(self.features)
        if not n or len(self.features[0]) not in (1,6):
            raise ValueError('Only the matched rank-one and rank-six feature models are supported')
        if any(len(row)!=self.rank or row[0]!=1 for row in self.features):
            raise ValueError('Every feature row must have constant first feature one and the same rank')
        if len(self.scales)!=n or len(self.offsets)!=n or len(self.objectives)!=n:
            raise ValueError('One public offset, positive scale and objective pair per design is required')
        if any(s<=0 for s in self.scales):
            raise ValueError('Known scales must be strictly positive')
        if self.rank==6 and any(self.offsets):
            raise ValueError('The unknown-slope arm must not receive a known mean offset')
        if any(len(row)!=2 or any(v<0 or v>1 for v in row) for row in self.objectives):
            raise ValueError('Minimization objectives must lie in [0,1]^2')
        if (len(self.intercept_bounds)!=2 or self.intercept_bounds[0]>self.intercept_bounds[1]
                or len(self.variance_bounds)!=2 or not 0<self.variance_bounds[0]<=self.variance_bounds[1]):
            raise ValueError('Use an ordered finite intercept interval and strictly positive variance interval')
        if type(self.capacity) is not int or not 1<=self.capacity<=3:
            raise ValueError('Capacity must be an integer from one through three')
        object.__setattr__(self,'public_identity',_digest(self.as_dict(include_identity=False)))

    @property
    def rank(self):
        return len(self.features[0])

    def as_dict(self,include_identity=True):
        value={name:[[str(v) for v in row] for row in getattr(self,name)] for name in ('features','objectives')}
        value.update({name:[str(v) for v in getattr(self,name)] for name in
                      ('scales','offsets','intercept_bounds','variance_bounds')})
        value.update(capacity=self.capacity,regression_rank=self.rank,
                     slope_domain='R^5' if self.rank==6 else 'no_unknown_slope',reference=['1','1'])
        if include_identity: value['public_identity']=self.public_identity
        return value


def _inverse(matrix):
    """Exact Gauss-Jordan inverse; no pseudoinverse or approximate rank test."""
    n=len(matrix)
    rows=[list(row)+[F(i==j) for j in range(n)] for i,row in enumerate(matrix)]
    for column in range(n):
        pivot=next((i for i in range(column,n) if rows[i][column]),None)
        if pivot is None:
            raise ValueError('The prescribed weighted design is rank deficient')
        rows[column],rows[pivot]=rows[pivot],rows[column]
        scale=rows[column][column]
        rows[column]=[v/scale for v in rows[column]]
        for i in range(n):
            if i!=column and rows[i][column]:
                factor=rows[i][column]
                rows[i]=[a-factor*b for a,b in zip(rows[i],rows[column])]
    return tuple(tuple(row[n:]) for row in rows)


def _validate_inverse(matrix,inverse):
    n=len(matrix)
    if any(matrix[i][j]!=matrix[j][i] or inverse[i][j]!=inverse[j][i] for i in range(n) for j in range(n)):
        raise ValueError('Precision and inverse must be symmetric')
    if any(sum((matrix[i][k]*inverse[k][j] for k in range(n)),F(0))!=int(i==j) for i in range(n) for j in range(n)):
        raise ValueError('Exact precision/inverse product is not identity')
    # Positive pivots of an exact LDL elimination establish positive definiteness.
    work=[list(row) for row in matrix]
    for k in range(n):
        if work[k][k]<=0: raise ValueError('Precision must be positive definite')
        for i in range(k+1,n):
            for j in range(i,n):
                value=work[i][j]-work[i][k]*work[k][j]/work[k][k]
                work[i][j]=work[j][i]=value


def _design_geometry(features,inverse):
    """Exact integer numerator arithmetic avoids repeated rational matrix products."""
    p=len(inverse)
    denominator=math.lcm(*(x.denominator for row in inverse for x in row))
    numerators=[[x.numerator*(denominator//x.denominator) for x in row] for row in inverse]
    output=[]
    for phi in features:
        unit=math.lcm(*(x.denominator for x in phi))
        row=[x.numerator*(unit//x.denominator) for x in phi]
        def quadratic(start):
            return F(sum(numerators[i][i]*row[i]*row[i]+2*sum(numerators[i][j]*row[i]*row[j]
                         for j in range(i+1,p)) for i in range(start,p)),denominator*unit*unit)
        h=quadratic(0)
        w=F(sum(numerators[0][i]*row[i] for i in range(p)),denominator*unit)
        slope_h=quadratic(1)
        conditional=h-w*w/inverse[0][0]
        if h<=0 or slope_h<0 or conditional<0:
            raise ArithmeticError('Invalid exact leverage or Schur complement')
        output.append((h,w,slope_h,conditional))
    return tuple(output)


@dataclass(frozen=True)
class PreparedDesign:
    public: RegressionPublicProblem
    sampling_keys: tuple
    precision_matrix: tuple
    inverse_precision: tuple
    geometry: tuple

    @property
    def sample_size(self): return len(self.sampling_keys)

    @property
    def rank(self): return self.public.rank

    @property
    def degrees(self): return self.sample_size-self.rank

    @property
    def leverages(self): return tuple(row[0] for row in self.geometry)

    def as_dict(self):
        value={'public_identity':self.public.public_identity,'sample_size':self.sample_size,
               'regression_rank':self.rank,'degrees':self.degrees,'sampling_keys':list(self.sampling_keys),
               'precision_matrix_exact':[[str(v) for v in row] for row in self.precision_matrix],
               'inverse_precision_exact':[[str(v) for v in row] for row in self.inverse_precision],
               'geometry_columns':['leverage','intercept_covariance','slope_leverage','conditional_leverage'],
               'design_geometry_exact':[[str(v) for v in row] for row in self.geometry]}
        value['prepared_identity']=_digest(value)
        return value

    @classmethod
    def from_dict(cls,public,record):
        return load_prepared_design(public,record)


def _keys(public,keys):
    keys=tuple(keys)
    if (any(type(k) is not int or not 0<=k<len(public.features) for k in keys)
            or len(set(keys))!=len(keys) or len(keys)<=public.rank):
        raise ValueError('Use distinct exact design keys with sample size greater than rank')
    return keys


def prepare_design(public,sampling_keys):
    keys=_keys(public,sampling_keys)
    p=public.rank
    matrix=tuple(tuple(sum((public.features[k][i]*public.features[k][j]/public.scales[k]**2 for k in keys),F(0))
                       for j in range(p)) for i in range(p))
    inverse=_inverse(matrix)
    _validate_inverse(matrix,inverse)
    return PreparedDesign(public,keys,matrix,inverse,_design_geometry(public.features,inverse))


def load_prepared_design(public,record):
    """Load a source-bound cache, checking identity, dimensions and exact inverse.

    The caller authenticates the frozen input file hash. Full all-design
    leverage reconstruction is an independent preparation audit, not repeated
    for every response path. No historical/current source is silently replaced.
    """
    payload={k:v for k,v in record.items() if k!='prepared_identity'}
    if record.get('prepared_identity')!=_digest(payload) or record.get('public_identity')!=public.public_identity:
        raise ValueError('Prepared design or public model identity does not match')
    keys=_keys(public,record['sampling_keys'])
    p=public.rank
    if record['sample_size']!=len(keys) or record['regression_rank']!=p or record['degrees']!=len(keys)-p:
        raise ValueError('Prepared sample size/rank differs from its key list')
    if record.get('geometry_columns')!=['leverage','intercept_covariance','slope_leverage','conditional_leverage']:
        raise ValueError('Cached geometry column meanings differ from the supported schema')
    matrix=tuple(tuple(_exact(v) for v in row) for row in record['precision_matrix_exact'])
    inverse=tuple(tuple(_exact(v) for v in row) for row in record['inverse_precision_exact'])
    if any(len(m)!=p or any(len(row)!=p for row in m) for m in (matrix,inverse)):
        raise ValueError('Invalid cached matrix dimensions')
    _validate_inverse(matrix,inverse)
    geometry=tuple(tuple(_exact(v) for v in row) for row in record['design_geometry_exact'])
    if len(geometry)!=len(public.features) or any(len(row)!=4 for row in geometry):
        raise ValueError('Missing full-domain geometry')
    if any(h<=0 or sh<0 or ch<0 or ch!=h-w*w/inverse[0][0] for h,w,sh,ch in geometry):
        raise ValueError('Invalid cached leverage/Schur-complement identity')
    return PreparedDesign(public,keys,matrix,inverse,geometry)


class RegressionStatistics:
    def __init__(self,public):
        self.public=public
        self.used=set()
        self.keys=[]
        self.weighted_response=[Interval.point(0) for _ in range(public.rank)]
        self.response_squares=Interval.point(0)

    def observe(self,key,response):
        if type(key) is not int or not 0<=key<len(self.public.features) or key in self.used:
            raise ValueError('Every complete design can be observed at most once per run')
        if type(response) is not float or not math.isfinite(response):
            raise TypeError('Supply the finite original binary64 response without decimal rounding')
        self.used.add(key);self.keys.append(key)
        centered=Interval.point(F.from_float(response))-self.public.offsets[key]
        weight=1/self.public.scales[key]**2
        for j,feature in enumerate(self.public.features[key]):
            self.weighted_response[j]=self.weighted_response[j]+weight*feature*centered
        self.response_squares=self.response_squares+weight*centered.square()

    def snapshot(self,design):
        if design.public is not self.public or tuple(self.keys)!=design.sampling_keys:
            raise ValueError('Statistics must match the same public model and fixed ordered prefix')
        estimates=tuple(sum((coefficient*value for coefficient,value in zip(row,self.weighted_response)),Interval.point(0))
                        for row in design.inverse_precision)
        # B' A^{-1} B equals bhat' A bhat exactly; this avoids a second matrix
        # product but does not presume interval operands are independent.
        fitted_square=sum((value*coefficient for value,coefficient in zip(self.weighted_response,estimates)),Interval.point(0))
        natural=self.response_squares-fitted_square
        if natural.hi<0:
            raise ArithmeticError('SSE enclosure contradicts the exact nonnegative residual identity')
        sse=Interval(max(Decimal(0),natural.lo),natural.hi)
        return {'coefficient_intervals':estimates,'sse':sse,'sse_natural':natural,
                'sse_nonnegative_intersection_applied':natural.lo<0}


def _calibration(record,design):
    if (record['verified'] is not True or record['regression_rank']!=design.rank
            or record['degrees']!=design.degrees or record['sample_size']!=design.sample_size
            or F(record['mean_error'])!=F(1,40) or F(record['variance_error'])!=F(1,40)
            or F(record['total_error'])!=F(1,20) or F(record['z_plus'])!=Z_PLUS):
        raise ValueError('Require the source-bound fixed-look matched .975 ellipsoid/.025 variance calibration')
    for name in ('ellipsoid_coverage_interval','chi_square_cdf_interval','z_plus_cdf_interval'):
        lo,hi=map(F,record[name])
        if not 0<=lo<=hi<=1: raise ValueError('Invalid stored calibration probability interval')
    if (F(record['ellipsoid_coverage_interval'][0])<F(39,40)
            or F(record['chi_square_cdf_interval'][1])>F(1,40)
            or F(record['z_plus_cdf_interval'][0])<F(9,10)):
        raise ValueError('Stored CDF bounds do not verify the specified risk directions')
    k,c=F(record['ellipsoid_coefficient_upper']),F(record['chi_square_lower'])
    if k<=0 or c<=0: raise ValueError('Critical coefficients must be strictly positive')
    return k,c


def _slab_support(phi,geometry,inverse,estimates,radius_squared,bounds):
    """Outward support of an ellipsoid intersected with an intercept slab.

    C=A^{-1}, h=phi'Cphi, w=(Cphi)_0, c=C00. At intercept a,
    support = phi'bhat+(w/c)(a-bhat0)
              +sqrt((h-w^2/c)(R^2-(a-bhat0)^2/c)).
    An exact real maximizing intercept is bhat0+w*sqrt(R^2/h).
    Branches are used only when all enclosed exact statistics justify them.
    Otherwise two globally valid support upper bounds are intersected.
    """
    h,w,slope_h,conditional=geometry
    mean=sum((value*coefficient for value,coefficient in zip(phi,estimates)),Interval.point(0))
    unrestricted=mean+(radius_squared*h).sqrt()
    c=inverse[0][0]
    prior_outer=bounds[1]+sum((value*coefficient for value,coefficient in zip(phi[1:],estimates[1:])),Interval.point(0))+(radius_squared*slope_h).sqrt()
    # The minimum is an enclosure of two support upper bounds, not in
    # general a lower bound on the true slab-constrained support.
    fallback=_minimum(unrestricted,prior_outer)
    if len(phi)==1 or slope_h==0:
        return fallback,'intercept_only_exact'
    optimum_intercept=estimates[0]+w*(radius_squared/h).sqrt()
    if optimum_intercept.lo>=bounds[0] and optimum_intercept.hi<=bounds[1]:
        return unrestricted,'unrestricted_optimum_inside_slab'
    face=(bounds[1] if optimum_intercept.lo>=bounds[1]
          else bounds[0] if optimum_intercept.hi<=bounds[0] else None)
    if face is not None:
        displacement=face-estimates[0]
        remaining=radius_squared-displacement.square()/c
        if remaining.lo>=0:
            exact_face=mean+(w/c)*displacement+(conditional*remaining).sqrt()
            return exact_face,'upper_slab_face' if face==bounds[1] else 'lower_slab_face'
    return fallback,'conservative_prior_cauchy_outer'


def recommend(public,stats,design,calibration,*,quantum=DEFAULT_QUANTUM):
    """Return a full-design upper-risk integer grid and exact capacity-3 choice.

    This function does not accept a true coefficient vector or an evaluator.
    It is a one-prespecified-look assertion under the correct ideal Gaussian
    fixed-design model; repetitions/looks are not simultaneous guarantees.
    """
    quantum=_exact(quantum)
    if quantum<=0: raise ValueError('The predeclared upward quantization step must be positive')
    if public is not stats.public or public is not design.public:
        raise ValueError('Public model, statistics and prepared design must be the same object')
    k,c=_calibration(calibration,design)
    snapshot=stats.snapshot(design)
    estimates,sse=snapshot['coefficient_intervals'],snapshot['sse']
    variance_estimate=sse/design.degrees
    radius_squared=k*variance_estimate
    intercept_radius=(radius_squared*design.inverse_precision[0][0]).sqrt()
    projection=estimates[0]+Interval(intercept_radius.hi.copy_negate(),intercept_radius.hi)
    intercept_empty=projection.hi<public.intercept_bounds[0] or projection.lo>public.intercept_bounds[1]
    variance_raw=sse/c
    variance_upper=_minimum(variance_raw,Interval.point(public.variance_bounds[1]))
    variance_empty=variance_upper.hi<public.variance_bounds[0]
    empty=intercept_empty or variance_empty
    standard_deviation_upper=variance_upper.sqrt()
    grid=[];accepted=[];branches={};max_width=F(0);ambiguous=0
    if not empty:
        for key,(phi,geometry,offset,scale) in enumerate(zip(public.features,design.geometry,public.offsets,public.scales)):
            support,branch=_slab_support(phi,geometry,design.inverse_precision,estimates,radius_squared,public.intercept_bounds)
            branches[branch]=branches.get(branch,0)+1
            risk=offset+support+Z_PLUS*scale*standard_deviation_upper
            integer=math.ceil(F(risk.hi)/quantum)
            grid.append(integer)
            max_width=max(max_width,F(risk.hi)-F(risk.lo))
            if integer<=0: accepted.append(key)
            elif risk.lo<=0: ambiguous+=1
    hv,keys=optimal_hypervolume(public.objectives,tuple(accepted),public.capacity)
    if accepted and not keys: keys=(accepted[0],)
    return {'regression_rank':design.rank,'budget':design.sample_size,'degrees':design.degrees,
            'public_identity':public.public_identity,
            'recommended_keys':list(keys),'accepted_keys':accepted,'hypervolume_exact':str(hv),
            'coefficient_estimate_intervals':[_record(x) for x in estimates],
            'sse_interval':_record(sse),'sse_natural_interval':_record(snapshot['sse_natural']),
            'sse_nonnegative_intersection_applied':snapshot['sse_nonnegative_intersection_applied'],
            'variance_estimate_interval':_record(variance_estimate),'ellipsoid_radius_squared_interval':_record(radius_squared),
            'intercept_projection_interval':_record(projection),'public_intercept_bounds':[str(x) for x in public.intercept_bounds],
            'variance_upper_uncapped_interval':_record(variance_raw),'variance_upper_used_interval':_record(variance_upper),
            'empty_parameter_intersection':empty,'intercept_intersection_empty':intercept_empty,'variance_intersection_empty':variance_empty,
            'upper_risk_grid':grid,'upper_risk_grid_status':'empty_parameter_intersection_no_numeric_grid' if empty else 'full_domain',
            'risk_quantum_exact':str(quantum),'risk_grid_scope':'ceil(full_mean_plus_zplus_scale_sqrt_variance_upper/quantum); full risk, not an offset-only bound',
            'support_branch_counts':branches,'maximum_upper_expression_interval_width_exact':str(max_width),
            'ambiguous_numeric_designs_abstained':ambiguous,
            'support_scope':'exact_slab_support_in_resolved_branches; conservative_global_prior_Cauchy_outer_bound_if_unresolved; lower_expression_endpoint_is_not_a_lower_bound_on_true_support_in_fallback',
            'risk_scope':'correct_ideal_Gaussian_full_rank_response_independent_fixed_design; per_prespecified_N_total_error_1/20; no_optional_stopping_or_all_looks_joint',
            'numerical_scope':'outward_statistics_of_exact_returned_binary64; finite_generator_not_proved_ideal_Gaussian',
            'new_simulator_calls':0}


__all__=['RegressionPublicProblem','PreparedDesign','prepare_design','load_prepared_design',
         'RegressionStatistics','recommend','Z_PLUS','DEFAULT_QUANTUM']
