"""Finite-horizon heteroscedastic knowledge gradient on integer designs."""

__all__ = ["FHHetKGConfig", "FHHetKGOptimizer", "FHHetKGResult"]


def __getattr__(name):
    if name in __all__:
        from . import optimizer_v4
        return getattr(optimizer_v4, name)
    raise AttributeError(name)
