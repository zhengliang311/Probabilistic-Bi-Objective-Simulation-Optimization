"""SHetKG (`s_hetmoo_v2`): Semiparametric Heteroscedastic Multi-Objective Knowledge Gradient.

Clean, unified Operations Research solver built on three exact mathematical pillars:
  1. Exact Compressed-Design Woodbury REML Joint Heteroscedastic Universal Kriging
     with full-d sparse-shrinkage ARD Matern-5/2 and MLL structural basis competition.
  2. Semiparametric Exceedance-Calibrated Tail Process (SECTP) with leave-one-draw-out
     probit offsets and strictly concave Laplace GP tail-discrepancy posterior.
  3. Unified Risk-Penalized Hypervolume Knowledge Gradient (cHV-KG) with exact
     bivariate-normal explore-vs-replicate VoI and Bayes-optimal frontier admission.
"""

from s_hetmoo_v2.optimizer_v2 import SHetKGConfig, SHetKGOptimizer, SHetKGResult

__all__ = ["SHetKGConfig", "SHetKGOptimizer", "SHetKGResult"]
