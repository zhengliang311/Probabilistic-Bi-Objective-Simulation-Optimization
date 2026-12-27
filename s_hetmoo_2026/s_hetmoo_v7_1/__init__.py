"""Finite-horizon heteroscedastic knowledge gradient on integer designs."""

__all__ = ["FHHetKGConfig", "FHHetKGOptimizer", "FHHetKGResult", "FH_HETKG_V71_VARIANTS"]


def __getattr__(name):
    if name in __all__:
        from . import optimizer_v7_1
        return getattr(optimizer_v7_1, name)
    raise AttributeError(name)
