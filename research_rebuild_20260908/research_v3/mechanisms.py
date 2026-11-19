"""Public design geometry and raw-trajectory mechanism environments.

Analytical truth belongs to the evaluator. Learners receive only PublicProblem.
The mechanism family is a diagnostic benchmark, not a traffic model.
"""
from dataclasses import dataclass
import numpy as np
from scipy.special import ndtr


@dataclass(frozen=True)
class PublicProblem:
    keys: np.ndarray
    features: np.ndarray
    feature_names: tuple
    objectives: np.ndarray
    threshold: float = 0.0
    alpha: float = 0.1
    reference: tuple = (1.1, 1.1)


def public_problem(levels=17):
    if levels < 9:
        raise ValueError('At least nine ordered levels required for this dictionary')
    keys = np.array([(i,j) for i in range(levels) for j in range(levels)], dtype=int)
    u, v = (keys / (levels-1)).T
    columns, names = [np.ones(len(keys)),u,v], ['intercept','u','v']
    # A fixed public multiscale library, unchanged by mechanism or observed responses.
    for k in range(1,5):
        columns += [np.cos(2*np.pi*k*u), np.sin(2*np.pi*k*u)]
        names += [f'cos_{k}', f'sin_{k}']
    columns += [u*v, v*np.cos(2*np.pi*u),v*np.sin(2*np.pi*u),
                (u>=.5).astype(float), (u>=.75).astype(float)]
    names += ['u_v','v_cos_1','v_sin_1','step_half','step_three_quarters']
    H = np.column_stack(columns)
    centers, scales = H[:,1:].mean(0), H[:,1:].std(0)
    keep=scales>1e-10
    H=np.column_stack((H[:,0],(H[:,1:][:,keep]-centers[keep])/scales[keep]))
    names=[names[0]]+[name for name,k in zip(names[1:],keep) if k]
    objectives = np.column_stack(((u+.35*v)/1.35, ((1-u)**2+.45*v)/1.45))
    return PublicProblem(keys,H,tuple(names),objectives)


class MechanismEnvironment:
    """One draw of G for each reserved exact integer design in one run."""
    def __init__(self, problem, family, instance, run_seed):
        self.problem, self.family = problem, family
        self.instance, self.run_seed = int(instance), int(run_seed)
        self.used = set()
        rng = np.random.default_rng(np.random.SeedSequence([190823, self.instance]))
        u,v = (problem.keys/(problem.keys.max())).T
        amplitude = rng.uniform(.32,.58)
        phase = rng.uniform(-np.pi,np.pi)
        self.mean = -.85 + rng.uniform(.05,.18)*u
        self.log_sd = -.1 + amplitude*np.cos(2*np.pi*u+phase)-.9*v
        if family == 'homoscedastic':
            self.log_sd = np.full(len(u), -.48 + rng.uniform(-.05,.05))
            self.mean = -.5-.5*v+.22*u
        elif family == 'high_frequency':
            self.log_sd = -.1+amplitude*np.cos(6*np.pi*u+phase)-.9*v
        elif family == 'interaction':
            self.log_sd = -.1 + 1.2*np.cos(2*np.pi*u)*(v-.5)-.9*v
        elif family == 'dense_misaligned':
            self.log_sd = -.1-.9*v + sum(.14*np.sin(2*np.pi*k*u+rng.uniform(-np.pi,np.pi)) for k in range(5,9))
        elif family not in ('sparse_aligned','skew_tail'):
            raise ValueError(f'Unknown mechanism {family}')
        self.sd = np.exp(self.log_sd)

    def simulate(self, index):
        index = int(index)
        if not 0 <= index < len(self.problem.keys):
            raise ValueError('Invalid design')
        key = tuple(int(k) for k in self.problem.keys[index])
        if key in self.used:
            raise ValueError('Repeated full design')
        self.used.add(key)  # A failed attempt would still consume its design.
        rng = np.random.default_rng(np.random.SeedSequence([270911,self.instance,self.run_seed,index]))
        if self.family == 'skew_tail':
            # Mean zero, variance one; continuous skewed Gaussian mixture.
            label = rng.random() < .8
            z = ((-.5 if label else 2.) + .3*rng.standard_normal())/np.sqrt(1.09)
        else:
            z = rng.standard_normal()
        return float(self.mean[index] + self.sd[index]*z)

    def evaluator_truth(self):
        z = (self.problem.threshold-self.mean)/self.sd
        if self.family == 'skew_tail':
            probability = .8*ndtr((z*np.sqrt(1.09)+.5)/.3)+.2*ndtr((z*np.sqrt(1.09)-2)/.3)
        else:
            probability = ndtr(z)
        return {'mean':self.mean.copy(),'sd':self.sd.copy(),'probability':probability}
