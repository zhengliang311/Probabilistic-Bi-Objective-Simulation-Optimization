"""Exact finite strata for the unchanged clipped terminal recommendation.

The coordinates are the untruncated location and variance upper limits y,a.
Open variance slabs, their exact boundary sections, the variance-saturated
half-plane, and the location-saturated rays are retained separately. No source
parameter, probability classification, normal integral, or response is used.
"""
from fractions import Fraction as F
from functools import cmp_to_key
from itertools import combinations
from math import isqrt

from .continuous_quality_bounds import _optimal_hv
from .fixed_look_attainment_decision import _public_inputs
from .location_scale_reference import _rational

Z_PLUS=F(1281551565545,10**12)


def _sign(value):
    return (value>0)-(value<0)


def _sign_affine_root(intercept,slope,variance):
    """Sign of exact A+B sqrt(a), by sign-preserving square comparison."""
    intercept,slope,variance=map(_rational,(intercept,slope,variance))
    if variance<0:
        raise ValueError('A real scale requires nonnegative variance')
    if slope==0 or variance==0:return _sign(intercept)
    if intercept==0:return _sign(slope)
    if (intercept>0)==(slope>0):return _sign(intercept)
    difference=intercept*intercept-slope*slope*variance
    return _sign(difference) if intercept>0 else -_sign(difference)


def _finite(intercept,slope=F(0),*,design_keys=(),role='design_line'):
    return {'kind':'affine_scale','intercept_exact':str(intercept),'slope_exact':str(slope),
            'design_keys':list(design_keys),'role':role}


def _compare(first,second,variance):
    return _sign_affine_root(F(first['intercept_exact'])-F(second['intercept_exact']),
                            F(first['slope_exact'])-F(second['slope_exact']),variance)


def _rational_scale_between(left,right):
    denominator=1
    while True:
        floor=isqrt((left.numerator*denominator*denominator)//left.denominator)
        candidate=F(floor+1,denominator)
        if left<candidate*candidate<right:return candidate
        denominator*=2


class FullRecommendationGeometry:
    """Partition and exact point queries for public finite recommendation data.

    Positive-HV ties use the existing Pareto-frontier/DP rule, not unrestricted
    lexicographic optimization over all subsets. At zero HV, the smallest
    accepted key is selected exactly as in fixed_look_decision.
    """
    def __init__(self,means,standard_deviations,objectives,*,domain,capacity=3,z_plus=Z_PLUS):
        self.means,self.scales,self.objectives,self.domain=_public_inputs(
            means,standard_deviations,objectives,domain,capacity)
        self.capacity=capacity;self.z_plus=_rational(z_plus)
        if self.z_plus<=0:raise ValueError('A positive exact normal ordinate is required')
        self.lines=[_finite(-mean,-self.z_plus*scale,design_keys=[key])
                    for key,(mean,scale) in enumerate(zip(self.means,self.scales))]
        self.location_lower=_finite(self.domain.theta_low,role='location_lower')
        self.location_upper=_finite(self.domain.theta_high,role='location_upper')
        cuts={self.domain.variance_low,self.domain.variance_high}
        crossings=[]
        for first,second in combinations(self.lines+[self.location_lower,self.location_upper],2):
            delta=F(first['slope_exact'])-F(second['slope_exact'])
            if not delta:continue
            root=(F(second['intercept_exact'])-F(first['intercept_exact']))/delta
            if root>0 and self.domain.variance_low<root*root<self.domain.variance_high:
                cuts.add(root*root)
                crossings.append({'scale_exact':str(root),'variance_exact':str(root*root),
                                  'first':first,'second':second})
        self.cuts=tuple(sorted(cuts))
        self.crossings=crossings
        self.variance_slabs=[]
        for index,(left,right) in enumerate(zip(self.cuts,self.cuts[1:])):
            probe=_rational_scale_between(left,right)
            self.variance_slabs.append(self._section(f'variance_open_{index:03d}',probe*probe,
                left=left,right=right,probe=probe,variance_kind='open_interval'))
        # Each internal variance boundary has zero probability in the original
        # continuous pivots, but is explicitly retained for pointwise decisions.
        self.variance_boundary_sections=[self._section(f'variance_boundary_{index:03d}',value,
            left=value,right=value,probe=None,variance_kind='singleton')
            for index,value in enumerate(self.cuts[:-1])]
        self.variance_saturated_slab=self._section('variance_saturated',self.domain.variance_high,
            left=self.domain.variance_high,right=None,probe=None,variance_kind='saturated_half_line')

    def _recommend(self,accepted):
        accepted=tuple(sorted(accepted))
        hv,keys=_optimal_hv(self.objectives,accepted,self.capacity)
        if accepted and not keys:keys=(accepted[0],)
        return {'accepted_keys':list(accepted),'recommendation_keys':list(keys),'exact_hypervolume':str(hv)}

    def _accepted_at(self,boundary,variance):
        return tuple(key for key,line in enumerate(self.lines) if _compare(line,boundary,variance)>=0)

    def _section(self,identity,variance,*,left,right,probe,variance_kind):
        lines=sorted(self.lines,key=cmp_to_key(lambda a,b:_compare(a,b,variance)))
        interior=[]
        for line in lines:
            if _compare(line,self.location_lower,variance)<=0 or _compare(line,self.location_upper,variance)>=0:
                continue
            if interior and _compare(line,interior[-1],variance)==0:
                merged=dict(interior[-1]);merged['design_keys']=sorted(merged['design_keys']+line['design_keys'])
                interior[-1]=merged
            else:interior.append(dict(line))
        bounds=[self.location_lower,*interior,self.location_upper]
        cells=[]
        def append(kind,lower,upper,accepted,*,lower_inclusive=False,upper_inclusive=False,empty=False,saturated=False,zero_measure=False):
            cells.append({'cell_id':f'{identity}_y_{len(cells):03d}','kind':kind,
                'lower_boundary':lower,'upper_boundary':upper,
                'lower_inclusive':lower_inclusive,'upper_inclusive':upper_inclusive,
                'empty_parameter_rectangle':empty,'location_saturated':saturated,
                'zero_probability_in_original_space':zero_measure or variance_kind=='singleton',
                **self._recommend(accepted)})
        append('location_empty',{'kind':'negative_infinity'},self.location_lower,(),empty=True)
        if self.domain.theta_low<self.domain.theta_high:
            append('location_lower_boundary',self.location_lower,self.location_lower,
                   self._accepted_at(self.location_lower,variance),lower_inclusive=True,upper_inclusive=True,zero_measure=True)
            for lower,upper in zip(bounds,bounds[1:]):
                append('location_interval',lower,upper,self._accepted_at(upper,variance),
                       upper_inclusive=upper['role']!='location_upper')
        append('location_saturated',self.location_upper,{'kind':'positive_infinity'},
               self._accepted_at(self.location_upper,variance),lower_inclusive=True,saturated=True)
        return {'slab_id':identity,'variance_kind':variance_kind,
                'variance_lower_exact':str(left),'variance_upper_exact':None if right is None else str(right),
                'variance_lower_inclusive':variance_kind!='open_interval','variance_upper_inclusive':variance_kind=='singleton',
                'evaluated_variance_exact':str(variance),
                'probe_scale_exact':None if probe is None else str(probe),
                'variance_saturated':variance_kind=='saturated_half_line','vertical_cells':cells}

    def _slab_at(self,variance_raw):
        if variance_raw>=self.domain.variance_high:return self.variance_saturated_slab
        if variance_raw in self.cuts:
            return self.variance_boundary_sections[self.cuts.index(variance_raw)]
        return next(s for s in self.variance_slabs
                    if F(s['variance_lower_exact'])<variance_raw<F(s['variance_upper_exact']))

    def evaluate_uncapped(self,y,a):
        """Exact raw-limit query, including all otherwise zero-measure boundaries."""
        y,a=map(_rational,(y,a))
        if a<0:raise ValueError('Raw variance upper limit must be nonnegative')
        location_saturated=y>=self.domain.theta_high
        variance_saturated=a>=self.domain.variance_high
        empty=y<self.domain.theta_low or a<self.domain.variance_low
        clipped_a=min(a,self.domain.variance_high)
        clipped_y=min(y,self.domain.theta_high)
        if a<self.domain.variance_low:
            identity='variance_empty';cell_id='variance_empty_all_y';accepted=()
        else:
            slab=self._slab_at(a);identity=slab['slab_id']
            y_boundary=_finite(y)
            selected=[]
            for cell in slab['vertical_cells']:
                lower,upper=cell['lower_boundary'],cell['upper_boundary']
                lc=1 if lower['kind']=='negative_infinity' else _compare(y_boundary,lower,clipped_a)
                uc=-1 if upper['kind']=='positive_infinity' else _compare(y_boundary,upper,clipped_a)
                if (lc>0 or lc==0 and cell['lower_inclusive']) and (uc<0 or uc==0 and cell['upper_inclusive']):
                    selected.append(cell)
            if len(selected)!=1:raise ArithmeticError('The exact strata do not locate one unique terminal region')
            cell_id=selected[0]['cell_id'];accepted=tuple(selected[0]['accepted_keys'])
            direct=() if empty else self._accepted_at(_finite(clipped_y),clipped_a)
            if accepted!=direct:raise ArithmeticError('A stored cell disagrees with exact acceptance')
        return {'slab_id':identity,'cell_id':cell_id,'location_saturated':location_saturated,
                'variance_saturated':variance_saturated,'empty_parameter_rectangle':empty,
                'clipped_variance_exact':str(clipped_a),'clipped_location_exact':str(clipped_y),
                **self._recommend(accepted)}

    def as_dict(self):
        # JSON round-trip prevents a caller from mutating the stored partition.
        import json
        return json.loads(json.dumps({'means':list(map(str,self.means)),
            'standard_deviations':list(map(str,self.scales)),
            'objectives':[list(map(str,row)) for row in self.objectives],
            'public_domain':self.domain.as_dict(),'capacity':self.capacity,'reference':['1','1'],
            'z_plus_exact':str(self.z_plus),'variance_breakpoints_exact':list(map(str,self.cuts)),
            'design_lines':self.lines,'crossings':self.crossings,
            'variance_empty_region':{'variance_raw_lower_exact':'0','variance_raw_upper_exact':str(self.domain.variance_low),
                'upper_inclusive':False,'all_y':True,'accepted_keys':[],'recommendation_keys':[],'exact_hypervolume':'0'},
            'variance_slabs':self.variance_slabs,'variance_boundary_sections':self.variance_boundary_sections,
            'variance_saturated_slab':self.variance_saturated_slab,
            'scope':'Exact public decision geometry only; no source feasibility labels or probability integral. Saturated half-plane/rays are not zero-measure exclusions.',
            'new_simulation_calls':0,'observed_response_reads':0,'integrals_evaluated':0}))
