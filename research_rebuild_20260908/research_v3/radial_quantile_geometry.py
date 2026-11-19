"""Public full-domain information geometry for conservative radial calibration."""
from fractions import Fraction as F
from itertools import product

from .certified_numeric import Interval
from .regression_information import RegressionPublicProblem, prepare_design

Z_PLUS = F(1281551565545, 10**12)
LEVELS = tuple(F(j,4) for j in range(5))


def exact(value):
    if isinstance(value,F) or type(value) in (int,str):
        return F(value)
    raise TypeError('Exact rational public inputs required')


def k_extrema(leverages, scales):
    h, s = tuple(map(exact,leverages)), tuple(map(exact,scales))
    if not h or len(h)!=len(s) or any(v<=0 for v in h+s):
        raise ValueError('Positive aligned leverage and relative scale values required')
    squares = tuple(Z_PLUS**2*scale**2/value for value,scale in zip(h,s))
    low,high=min(squares),max(squares)
    low_root,high_root=Interval.point(low).sqrt(),Interval.point(high).sqrt()
    return dict(k_squared_exact=list(map(str,squares)),k_min_squared_exact=str(low),
                k_max_squared_exact=str(high),k_min_keys=[i for i,v in enumerate(squares) if v==low],
                k_max_keys=[i for i,v in enumerate(squares) if v==high],
                k_min_interval=[str(low_root.lo),str(low_root.hi)],
                k_max_interval=[str(high_root.lo),str(high_root.hi)])


def build_full_domain_geometry(public_record, prepared_record):
    """Reconstruct M, its exact inverse and all h from public data, not responses."""
    public=RegressionPublicProblem(**{key:public_record[key] for key in
        ('features','scales','objectives','offsets','intercept_bounds','variance_bounds','capacity')})
    if public.as_dict()!=public_record:
        raise ValueError('Public problem record identity or fields disagree')
    expected=tuple((F(1),*row) for row in product(LEVELS,repeat=5))
    if public.features!=expected or public.rank!=6:
        raise ValueError('Require the original five-variable quarter-grid in fixed order')
    if prepared_record['sampling_keys']!=list(range(3125)) or prepared_record['sample_size']!=3125:
        raise ValueError('Require the full fixed ascending sample design')
    prepared=prepare_design(public,tuple(range(3125)))
    if prepared.as_dict()!=prepared_record:
        raise ValueError('Reconstructed full information geometry differs from the saved public design')
    h=prepared.leverages
    ell=tuple(v/s**2 for v,s in zip(h,public.scales))
    if sum(ell,F(0))!=6 or any(not 0<v<=1 for v in ell):
        raise ArithmeticError('Full fixed-design hat diagonal identity failed')
    return dict(rank=6,degrees=3119,sample_count=3125,design_count=3125,
        control_variables=5,candidate_levels_per_variable=[5]*5,levels_exact=list(map(str,LEVELS)),
        public_identity=public.public_identity,prepared_identity=prepared_record['prepared_identity'],
        sampling_keys=list(range(3125)),z_plus_exact=str(Z_PLUS),
        precision_matrix_exact=prepared_record['precision_matrix_exact'],
        inverse_precision_exact=prepared_record['inverse_precision_exact'],
        h_exact=list(map(str,h)),hat_diagonal_exact=list(map(str,ell)),hat_trace_exact='6',
        matrix_entries_reconstructed=36,public_leverages_reconstructed=3125,
        public_scale_count=3125,matrix_inverse_and_full_record_identity_verified=True,
        **k_extrema(h,public.scales),
        scope='Fixed full-domain Gaussian WLS public geometry; no statistical fit, response data or recommendation',
        new_scalar_responses=0,old_response_values_parsed=0,new_statistical_fits=0,
        new_recommendations=0,random_generator_calls=0)
