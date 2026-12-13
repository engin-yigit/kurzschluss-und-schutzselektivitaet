"""Balanced operating-point checks. No fault currents are calculated here."""

import numpy as np
import pandapower as pp


def check_operation(net, cfg, *, locations=False):
    """Solve in place and flag any operating limit violation."""
    op = cfg["operation"]
    # Initialize angles with the Dyn5 shift before the AC Newton iterations.
    pp.runpp(net, numba=False, calculate_voltage_angles=True, init="dc")
    if not net.converged:
        raise ValueError("Load flow did not converge")

    limits = {}
    summary = {}
    for kind, voltage in (("mv", 20.0), ("lv", 0.4)):
        buses = net.bus.index[net.bus.vn_kv == voltage]
        values = net.res_bus.loc[buses, "vm_pu"]
        if not len(buses) or not np.isfinite(values).all():
            raise ValueError("Invalid bus voltages")
        low, high = op[f"{kind}_limits_pu"]
        summary[f"{kind}_min_pu"] = values.min()
        summary[f"{kind}_max_pu"] = values.max()
        if locations:
            summary[f"{kind}_min_bus"] = values.idxmin()
            summary[f"{kind}_max_bus"] = values.idxmax()
        limits[kind] = values.between(low, high).all()

    for kind in ("line", "trafo"):
        values = net[f"res_{kind}"].loc[net[kind].index, "loading_percent"]
        if not np.isfinite(values).all():
            raise ValueError("Invalid equipment loading")
        summary[f"{kind}_max_percent"] = values.max()
        if locations:
            summary[f"{kind}_max_id"] = values.idxmax()
        limits[kind] = values.max() <= op["loading_limit_percent"]

    summary["violations"] = tuple(key for key, ok in limits.items() if not ok)
    return summary
