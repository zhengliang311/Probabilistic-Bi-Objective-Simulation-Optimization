"""Finite-horizon heteroscedastic multi-objective knowledge gradient."""

__all__ = ["FHHetKGConfig", "FHHetKGOptimizer", "FHHetKGResult"]


def __getattr__(name):
    # Let the shard worker set its thread limits before importing NumPy.
    if name in __all__:
        from . import optimizer_v3
        return getattr(optimizer_v3, name)
    raise AttributeError(name)
