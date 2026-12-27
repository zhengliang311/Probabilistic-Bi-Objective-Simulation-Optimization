"""Finite-horizon heteroscedastic knowledge gradient on integer designs."""

__all__ = ["FHHetKGConfig", "FHHetKGOptimizer", "FHHetKGResult", "FH_HETKG_V6_VARIANTS"]


def __getattr__(name):
    if name in __all__:
        from . import optimizer_v6
        return getattr(optimizer_v6, name)
    raise AttributeError(name)
