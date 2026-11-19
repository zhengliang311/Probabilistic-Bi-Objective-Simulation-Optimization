"""Exact-pivot, outward joint Gaussian regression LR calibration for rank six.

T=U+Q-N-N*log(Q/N), U~chi2_6 independent Q~chi2_(N-6).
The rank-six conditional Erlang tail reduces its CDF to a finite elementary
antiderivative plus an even chi-square mass. No simulation or asymptotic
chi-square approximation is used, and no saved response is read.
"""
from __future__ import annotations

from copy import deepcopy
from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
import time

from .certified_numeric import Interval
from .regression_distributions import chi_square_cdf_interval

SUPPORTED_SAMPLE_SIZES=(60,240,960)
REGRESSION_RANK=6
TARGET=F(19,20)
CRITICAL_TOLERANCE=F(1,10**5)
CDF_WIDTH_TOLERANCE=F(1,10**8)
ROOT_BISECTIONS=88
INITIAL_CRITICAL_UPPER=F(64)


def _sample_size(value):
    if type(value) is not int or value not in SUPPORTED_SAMPLE_SIZES:
        raise ValueError('Only rank-six sample sizes 60, 240 and 960 are supported')
    return value


def _exact(value):
    if isinstance(value,F): return value
    if type(value) is int or isinstance(value,(str,Decimal)): return F(value)
    raise TypeError('Use an exact rational, integer or decimal string, not float')


def _serial(value): return [str(value.lo),str(value.hi)]


def _g(x,n):
    x=Interval.point(x)
    return n*(x-1-x.log())


def _root_bracket(c,n,side):
    """Enclose the two roots of n*(x-1-log x)=c in exact rational boxes."""
    if side=='lower':
        left,right=F(1,16),F(1)
        for _ in range(32):
            if F(_g(left,n).lo)>=c: break
            left/=2
        else: raise ArithmeticError('Lower LR root was not bracketed')
    elif side=='upper':
        left,right=F(1),F(4)
        for _ in range(32):
            if F(_g(right,n).lo)>=c: break
            right*=2
        else: raise ArithmeticError('Upper LR root was not bracketed')
    else: raise ValueError('Unknown root side')
    completed=0
    for _ in range(ROOT_BISECTIONS):
        midpoint=(left+right)/2
        value=_g(midpoint,n)
        if F(value.lo)>=c:
            if side=='lower': left=midpoint
            else: right=midpoint
        elif F(value.hi)<=c:
            if side=='lower': right=midpoint
            else: left=midpoint
        else:
            break
        completed+=1
    return left,right,completed


@lru_cache(maxsize=3)
def _correction_coefficient(n):
    # K_N=exp(-n/2)*(n/2)^m/Gamma(m), m=(n-6)/2.
    # Positive scaled Poisson terms avoid large factorial/power cancellation.
    half=F(n,2);m=(n-6)//2
    term=Interval.point(-half).exp()
    for j in range(1,m): term=term*half/j
    return half*term


def _primitive(x,c,n):
    """Antiderivative of x^-4*(1+h/2+h^2/8), h=c+n+n log x-n x."""
    x=Interval.point(x);log=x.log();square=x.square();cube=square*x
    a=c+n
    a0=1+a/2+a*a/8
    a1=F(n,4)*(a+2)
    a2=F(n*n,8)
    j0=-1/(3*cube)
    j1=-(log/3+F(1,9))/cube
    j2=-(log.square()/3+2*log/9+F(2,27))/cube
    k0=-1/(2*square)
    k1=-(log/2+F(1,4))/square
    l0=-1/x
    return a0*j0+a1*j1-a1*k0+a2*j2-2*a2*k1+a2*l0


@lru_cache(maxsize=512)
def _cdf_details(c,n):
    if c==0:
        return Interval.point(0),None,None,Interval.point(0),Interval.point(0)
    lower=_root_bracket(c,n,'lower');upper=_root_bracket(c,n,'upper')
    left=Interval(Interval.point(lower[0]).lo,Interval.point(lower[1]).hi)
    right=Interval(Interval.point(upper[0]).lo,Interval.point(upper[1]).hi)
    mass=chi_square_cdf_interval(n*right,n-6)-chi_square_cdf_interval(n*left,n-6)
    correction=Interval.point(-c/2).exp()*_correction_coefficient(n)*(_primitive(right,c,n)-_primitive(left,c,n))
    raw=mass-correction
    cdf=Interval(max(Decimal(0),raw.lo),min(Decimal(1),raw.hi))
    return cdf,lower,upper,mass,correction


def joint_cdf_interval(critical,sample_size):
    """Outward CDF enclosure of the exact rank-six LR pivot at rational c>=0."""
    n=_sample_size(sample_size);c=_exact(critical)
    if c<0: raise ValueError('Critical value must be nonnegative')
    return _cdf_details(c,n)[0]


def cdf_record(critical,sample_size):
    n=_sample_size(sample_size);c=_exact(critical)
    if c<0: raise ValueError('Critical value must be nonnegative')
    value,lower,upper,mass,correction=_cdf_details(c,n)
    roots=None if lower is None else {
        'normalized_lower_root_bracket':[str(lower[0]),str(lower[1])],
        'normalized_upper_root_bracket':[str(upper[0]),str(upper[1])],
        'lower_root_bisections':lower[2],'upper_root_bisections':upper[2]}
    return {'sample_size':n,'regression_rank':6,'degrees':n-6,'critical_exact':str(c),
            'cdf_interval':_serial(value),'cdf_width_exact':str(F(value.hi)-F(value.lo)),
            'root_enclosures':roots,'chi_square_mass_interval':_serial(mass),
            'erlang_correction_interval':_serial(correction),
            'method':'finite elementary antiderivative and even chi-square mass with outward arithmetic'}


@lru_cache(maxsize=3)
def _critical_values_cached(n):
    started=time.monotonic()
    left,right=F(0),INITIAL_CRITICAL_UPPER
    upper_value=joint_cdf_interval(right,n)
    if F(upper_value.lo)<TARGET:
        raise ArithmeticError('Predeclared critical upper bracket failed the .95 CDF check')
    trace=[]
    while right-left>CRITICAL_TOLERANCE:
        midpoint=(left+right)/2
        value=joint_cdf_interval(midpoint,n)
        width=F(value.hi)-F(value.lo)
        if width>CDF_WIDTH_TOLERANCE:
            raise ArithmeticError('CDF enclosure did not meet the predeclared width requirement')
        if F(value.lo)>=TARGET:
            action='move_upper';right=midpoint
        elif F(value.hi)<=TARGET:
            action='move_lower';left=midpoint
        else:
            raise ArithmeticError('CDF comparison unresolved before critical precision was achieved')
        trace.append({'critical_exact':str(midpoint),'cdf_interval':_serial(value),'action':action,
                      'bracket_after':[str(left),str(right)]})
    lower_record=cdf_record(left,n);upper_record=cdf_record(right,n)
    if (F(lower_record['cdf_interval'][1])>TARGET or F(upper_record['cdf_interval'][0])<TARGET
            or F(upper_record['cdf_width_exact'])>CDF_WIDTH_TOLERANCE):
        raise ArithmeticError('Final reliable critical bracket verification failed')
    return {'sample_size':n,'regression_rank':6,'degrees':n-6,
            'c_lower':str(left),'c_upper':str(right),'critical_bracket':[str(left),str(right)],
            'critical_bracket_width_exact':str(right-left),'critical_tolerance_exact':str(CRITICAL_TOLERANCE),
            'cdf_interval_at_lower':lower_record['cdf_interval'],'cdf_interval_at_upper':upper_record['cdf_interval'],
            'cdf_width_tolerance_exact':str(CDF_WIDTH_TOLERANCE),'target':str(TARGET),'delta':'1/20',
            'fixed_look_total_error':'1/20','root_bisections_per_side':ROOT_BISECTIONS,
            'initial_critical_bracket':['0',str(INITIAL_CRITICAL_UPPER)],'critical_bisections':len(trace),
            'cdf_evaluations':len(trace)+1,'trace':trace,
            'lower_cdf_record':lower_record,'upper_cdf_record':upper_record,
            'elapsed_seconds':time.monotonic()-started,'verified':True,
            'pivot':'U + Q - N - N*log(Q/N); independent U~chi2_6 and Q~chi2_(N-6)',
            'scope':'unrestricted Gaussian likelihood reference; fixed response-independent full-rank design; one prescribed N',
            'simulation_calls':0,'saved_response_records_read':0}


def critical_values(sample_size):
    """Return a fresh JSON-ready conservative exact-pivot .95 LR critical."""
    return deepcopy(_critical_values_cached(_sample_size(sample_size)))


__all__=['critical_values','joint_cdf_interval','cdf_record','SUPPORTED_SAMPLE_SIZES']
