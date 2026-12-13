"""Additional PV sweep. Keep normal operation and fault clearing independent."""

import numpy as np
import pandas as pd

from .model import reference, settings
from .protection import operating_limits, trip_rate
from .scenarios import power_grid
from .study import protection_sweep, write_results


def steady_times(amps, policy):
    """Q265, fixed balanced current from an idle timer. Return seconds."""
    relay = policy["relays"]["265"]
    rate = trip_rate(np.asarray(amps) / 1000, relay["phase_a"], relay["tms"], policy)
    command = np.divide(1.0, rate, out=np.full_like(rate, np.inf), where=rate > 0)
    return command, command + policy["breaker_s"]


def criteria(cfg):
    """Yield criterion, measured column, limit and direction of violation."""
    op = cfg["operation"]
    for level in ("mv", "lv"):
        low, high = op[f"{level}_limits_pu"]
        yield level + "_min", level + "_min_pu", low, "below"
        yield level + "_max", level + "_max_pu", high, "above"
    for item in ("line", "trafo"):
        yield item, item + "_max_percent", op["loading_limit_percent"], "above"
    policy = cfg["protection"]
    for key, relay in policy["relays"].items():
        pickup = relay["phase_a"]
        yield "load_" + key, f"i_{key}_a", pickup / policy["load_margin"], "above"
        yield "pickup_" + key, f"i_{key}_a", pickup, "above"


def boundaries(operation, cfg):
    """Keep initial violations, both transition directions and unbreached limits."""
    for (voltage, load), group in operation.groupby(["source_pu", "load"]):
        group = group.sort_values("pv_mva")
        powers = group.pv_mva.to_numpy()
        if powers[0] != 0 or np.any(np.diff(powers) <= 0):
            raise ValueError("Expected distinct powers starting at zero")
        for reason, column, limit, direction in criteria(cfg):
            values = group[column].to_numpy()
            if not np.isfinite(values).all():
                raise ValueError(f"Non-finite {column}")
            failed = values > limit if direction == "above" else values < limit
            base = dict(
                source_pu=voltage,
                load=load,
                criterion=reason,
                quantity=column,
                limit=limit,
                violation_if=direction,
            )
            if not failed.any():
                yield dict(
                    **base,
                    event="no_violation",
                    previous_mva=powers[-1],
                    previous_value=values[-1],
                    pv_mva=np.nan,
                    value=np.nan,
                )
                continue
            if failed[0]:
                yield dict(
                    **base,
                    event="initial_violation",
                    previous_mva=np.nan,
                    previous_value=np.nan,
                    pv_mva=powers[0],
                    value=values[0],
                )
            for i in np.flatnonzero(failed[1:] != failed[:-1]) + 1:
                yield dict(
                    **base,
                    event="violation" if failed[i] else "recovery",
                    previous_mva=powers[i - 1],
                    previous_value=values[i - 1],
                    pv_mva=powers[i],
                    value=values[i],
                )


def run(template, cfg):
    spec = cfg["sensitivity"]
    powers = np.array(power_grid(0, spec["max_mva"], spec["step_mva"]))
    operation = pd.concat(
        [
            operating_limits(template, cfg, powers, source_pu=v)
            for v in spec["source_voltages_pu"]
        ],
        ignore_index=True,
    )
    # Operating flags cover planning margins. Pickup is a separate observation.
    if not np.isfinite(operation.p_265_mw).all():
        raise ValueError("Invalid active power at Q265")
    trip, clear = steady_times(operation.i_265_a, cfg["protection"])
    operation["pickup_265"] = np.isfinite(trip)
    operation["trip_265_s"] = trip
    operation["clear_265_s"] = clear
    limits = pd.DataFrame(boundaries(operation, cfg))
    faults = protection_sweep(template, cfg, powers)
    return {
        "data/zusatz_betrieb": operation,
        "tables/zusatz_grenzen": limits,
        "data/zusatz_schutzscan": faults["data/schutzscan"],
        "tables/zusatz_wechsel": faults["tables/wechsel"],
    }


def main():
    cfg = settings()
    write_results(run(reference(cfg), cfg))


if __name__ == "__main__":
    main()
