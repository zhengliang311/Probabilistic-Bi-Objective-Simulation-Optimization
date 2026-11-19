"""Exact bottleneck boundaries for positive hypervolume attainment.

The variable is r=sqrt(a). Each boundary is a continuous piecewise affine
function obtained from complete design-line intersections and finite portfolio
enumeration. The default positive z must separately be verified as a normal
quantile upper bound before using these geometric curves for probability claims.
"""
from __future__ import annotations

from bisect import bisect_left
from fractions import Fraction as F
from itertools import combinations

from .certified_numeric import Interval
from .location_scale_reference import _rational

FIXED_Z_PLUS = F(1281551565545,10**12)


def _jsonable(value):
    if isinstance(value,F):
        return str(value)
    if isinstance(value,dict):
        return {key:_jsonable(item) for key,item in value.items()}
    if isinstance(value,(tuple,list)):
        return [_jsonable(item) for item in value]
    return value


def _hypervolume(objectives,keys):
    area,previous=F(0),F(1)
    for key in sorted(keys,key=lambda key:(objectives[key][0],objectives[key][1],key)):
        first,second=objectives[key]
        if second<previous:
            area+=(1-first)*(previous-second)
            previous=second
    return area


class AttainmentCurve(dict):
    """Dictionary interface with exact segments and reliable interval evaluation."""

    def as_dict(self):
        return _jsonable(dict(self))

    def value_at_r(self,r):
        r=_rational(r)
        if not self['r_bounds'][0]<=r<=self['r_bounds'][1]:
            raise ValueError('The square-root variance argument is outside the constructed domain')
        if not self['attainable']:
            return None
        for segment in self['segments']:
            if segment['left']<=r<=segment['right']:
                return segment['intercept']+segment['slope']*r
        raise ArithmeticError('A supposedly complete attainment curve has a gap')

    def level_crossings(self,levels):
        """Exact r breakpoints for b(r)=level, including domain endpoints."""
        levels=tuple(_rational(level) for level in levels)
        crossings=set()
        for segment in self['segments']:
            for level in levels:
                root=(level-segment['intercept'])/segment['slope']
                if segment['left']<=root<=segment['right']:
                    crossings.add(root)
        return tuple(sorted(crossings))

    def bounds_on_variance(self,a_interval):
        if not isinstance(a_interval,Interval):
            a_interval=Interval.point(_rational(a_interval))
        a_low,a_high=F(a_interval.lo),F(a_interval.hi)
        r_low,r_high=self['r_bounds']
        if a_low<r_low*r_low or a_high>r_high*r_high:
            raise ValueError('The variance interval must lie in the squared curve domain')
        if not self['attainable']:
            return {'attainable':False,'boundary_interval':None,'active_line':None,'segment_indices':[]}
        segments=self['segments']
        indices=[index for index,segment in enumerate(segments)
                 if segment['left']**2<=a_high and a_low<=segment['right']**2]
        active=next((segment for segment in segments
                     if segment['left']**2<=a_low and a_high<=segment['right']**2),None)

        def endpoint(value):
            segment=next(segment for segment in segments if segment['left']**2<=value<=segment['right']**2)
            return Interval.point(segment['intercept'])+Interval.point(segment['slope'])*Interval.point(value).sqrt()

        # Every design line has negative slope, hence so does each boundary.
        lower=endpoint(a_high).lo
        upper=endpoint(a_low).hi
        line=None if active is None else {key:active[key] for key in ('intercept','slope','design_key')}
        return {'attainable':True,'boundary_interval':Interval(lower,upper),
                'active_line':line,'segment_indices':indices}


class AttainmentGeometry:
    """Build the common rational arrangement once for all positive targets.

    ``quality_curve(h)`` also permits an additional exact positive h without
    changing the arrangement. Nonempty attainment is defined independently
    and includes designs whose objective hypervolume is zero.
    """
    def __init__(self,means,standard_deviations,objectives,thresholds=(),*,
                 z_plus=FIXED_Z_PLUS,r_bounds=(F(0),F(2)),capacity=3):
        self.means=tuple(_rational(value) for value in means)
        self.scales=tuple(_rational(value) for value in standard_deviations)
        self.objectives=tuple(tuple(_rational(value) for value in row) for row in objectives)
        self.z_plus=_rational(z_plus)
        self.r_bounds=tuple(_rational(value) for value in r_bounds)
        if not self.means or len(self.means)!=len(self.scales) or len(self.means)!=len(self.objectives):
            raise ValueError('Every design needs a mean offset, scale, and two objective values')
        if any(scale<=0 for scale in self.scales) or self.z_plus<=0:
            raise ValueError('The relative scales and quantile upper value must be positive')
        if len(self.r_bounds)!=2 or not 0<=self.r_bounds[0]<self.r_bounds[1]:
            raise ValueError('A nondegenerate nonnegative rational r interval is required')
        if type(capacity) is not int or not 1<=capacity<=3:
            raise ValueError('Capacity must be an exact integer from one to three')
        if any(len(row)!=2 or any(not 0<=value<=1 for value in row) for row in self.objectives):
            raise ValueError('Two minimization objectives must lie in [0,1]^2 with reference (1,1)')
        self.capacity=capacity
        self.lines=tuple({'intercept':-mean,'slope':-self.z_plus*scale,'design_key':key}
                         for key,(mean,scale) in enumerate(zip(self.means,self.scales)))
        self.portfolios=tuple((keys,_hypervolume(self.objectives,keys))
                             for size in range(min(capacity,len(self.means))+1)
                             for keys in combinations(range(len(self.means)),size))
        self.maximum_hypervolume=max(hv for _,hv in self.portfolios)
        requested=tuple(_rational(h) for h in thresholds)
        if any(h<=0 for h in requested):
            raise ValueError('Quality targets must be strictly positive; use the separate nonempty curve')
        cuts=set(self.r_bounds)
        for first,second in combinations(self.lines,2):
            if first['slope']==second['slope']:
                continue
            cross=(second['intercept']-first['intercept'])/(first['slope']-second['slope'])
            if self.r_bounds[0]<cross<self.r_bounds[1]:
                cuts.add(cross)
        self.arrangement_breakpoints=tuple(sorted(cuts))
        self._cells=[]
        for left,right in zip(self.arrangement_breakpoints,self.arrangement_breakpoints[1:]):
            midpoint=(left+right)/2
            order=tuple(sorted(range(len(self.lines)),key=lambda key:
                (-(self.lines[key]['intercept']+self.lines[key]['slope']*midpoint),key)))
            rank={key:index for index,key in enumerate(order)}
            best_at_rank=[F(0)]*len(order)
            for keys,hv in self.portfolios:
                if keys:
                    bottleneck_rank=max(rank[key] for key in keys)
                    if hv>best_at_rank[bottleneck_rank]:
                        best_at_rank[bottleneck_rank]=hv
            for index in range(1,len(order)):
                best_at_rank[index]=max(best_at_rank[index],best_at_rank[index-1])
            self._cells.append((left,right,order,tuple(best_at_rank)))
        self._curves={}
        self._nonempty=self._make_curve(None)
        for h in requested:
            self.quality_curve(h)

    def _make_curve(self,h):
        attainable=h is None or h<=self.maximum_hypervolume
        segments=[]
        if attainable:
            for left,right,order,prefix_hv in self._cells:
                rank=0 if h is None else bisect_left(prefix_hv,h)
                if rank>=len(order):
                    raise ArithmeticError('An attainable target was lost by complete portfolio enumeration')
                line=self.lines[order[rank]]
                if segments and all(segments[-1][key]==line[key] for key in ('intercept','slope')):
                    segments[-1]['right']=right
                    segments[-1]['design_key']=min(segments[-1]['design_key'],line['design_key'])
                else:
                    segments.append({'left':left,'right':right,**line})
            for first,second in zip(segments,segments[1:]):
                cross=first['right']
                if cross!=second['left'] or first['intercept']+first['slope']*cross!=second['intercept']+second['slope']*cross:
                    raise ArithmeticError('Attainment segments must meet continuously without gaps')
        return AttainmentCurve(kind='nonempty' if h is None else 'positive_hypervolume',threshold=h,
            attainable=attainable,unattainable_reason=None if attainable else 'target_exceeds_maximum_capacity_hypervolume',
            r_bounds=self.r_bounds,z_plus=self.z_plus,segments=segments,
            line_convention='intercept+slope*r; r=sqrt(a); slope is negative',
            maximum_capacity_hypervolume=self.maximum_hypervolume)

    def quality_curve(self,h):
        h=_rational(h)
        if h<=0:
            raise ValueError('A quality target must be strictly positive')
        if h not in self._curves:
            self._curves[h]=self._make_curve(h)
        return self._curves[h]

    def nonempty_curve(self):
        return self._nonempty

    def bounds_on_variance(self,a_interval,*,threshold=None,kind='quality'):
        if kind=='nonempty':
            if threshold is not None:
                raise ValueError('Nonempty attainment has no hypervolume threshold')
            return self._nonempty.bounds_on_variance(a_interval)
        if kind!='quality' or threshold is None:
            raise ValueError('Specify a positive quality threshold or kind=nonempty')
        return self.quality_curve(threshold).bounds_on_variance(a_interval)

    def as_dict(self):
        return _jsonable({'z_plus':self.z_plus,'r_bounds':self.r_bounds,'capacity':self.capacity,
            'design_count':len(self.lines),'portfolio_count_including_empty':len(self.portfolios),
            'maximum_capacity_hypervolume':self.maximum_hypervolume,
            'arrangement_breakpoints':self.arrangement_breakpoints,'arrangement_cells':len(self._cells),
            'nonempty_curve':self._nonempty,'quality_curves':[self._curves[h] for h in sorted(self._curves)]})
