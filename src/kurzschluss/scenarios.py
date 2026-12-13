"""Generate the study axes independently of any protection verdict."""

from dataclasses import replace
from decimal import Decimal
from itertools import product

from .model import Case


def pv_ratings(cfg, *, interval=None):
    """Include both endpoints. Refine only a bracket inside the scan domain."""
    pv = cfg["pv"]
    maximum = max(pv["cases_mva"])
    start, stop = interval if interval is not None else (0, maximum)
    if not 0 <= start < stop <= maximum:
        raise ValueError("Invalid scan interval")
    key = "scan_step_mva" if interval is None else "refine_step_mva"
    return power_grid(start, stop, pv[key])


def power_grid(start, stop, step):
    """Return an exact decimal grid with both endpoints."""
    lo, hi, step = (Decimal(str(x)) for x in (start, stop, step))
    if not all(x.is_finite() for x in (lo, hi, step)) or not 0 <= lo < hi:
        raise ValueError("Invalid scan interval")
    if step <= 0 or (hi - lo) % step:
        raise ValueError("Scan step must divide the interval")
    return [float(lo + i * step) for i in range(int((hi - lo) / step) + 1)]


def operating_cases(cfg):
    """Upstream fault level and Z0 do not enter this balanced load flow."""
    for load, rating in product(cfg["operation"]["load_factors"], pv_ratings(cfg)):
        yield Case(pv_mva=rating, load_factor=load)


def zero_variants(cfg, base):
    """One-factor changes and both joint extremes, relative to nominal Z0."""
    if (base.grid_z0, base.line_z0, base.trafo_z0) != (1.0, 1.0, 1.0):
        raise ValueError("Expected a nominal zero-sequence case")
    yield base
    for factor in cfg["zero"]["factors"]:
        if factor != 1.0:
            yield replace(base, grid_z0=factor)
            yield replace(base, line_z0=factor)
            yield replace(base, trafo_z0=factor)
            yield replace(base, grid_z0=factor, line_z0=factor, trafo_z0=factor)
