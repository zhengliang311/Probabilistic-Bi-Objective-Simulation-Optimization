"""RPR-HetKG development package. The frozen parent imports its siblings by name."""
from pathlib import Path
import sys

_source = str(Path(__file__).resolve().parents[1])
if _source not in sys.path:
    sys.path.insert(0, _source)

__all__ = ["RPRHetKGOptimizer", "CacheOnlyParentReplay"]


def __getattr__(name):
    if name in __all__:
        from . import optimizer_v8
        return getattr(optimizer_v8, name)
    raise AttributeError(name)
