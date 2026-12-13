"""Non-directional normal-inverse relays in a radial MV study.

Arrays have axes (PV power, fault location) and optionally a leading phase axis.
Open-ended times remain infinite until export.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .model import Case, build
from .operation import check_operation
from .scenarios import pv_ratings


def ratings(cfg):
    """Refine every coarse interval, including those with equal endpoint verdicts."""
    coarse = pv_ratings(cfg)
    points = [coarse[0]]
    for lo, hi in zip(coarse, coarse[1:]):
        points.extend(pv_ratings(cfg, interval=(lo, hi))[1:])
    return np.array(points)


def operating_limits(template, cfg, powers, *, source_pu=None):
    protection = cfg["protection"]
    rows = []
    for load in cfg["operation"]["load_factors"]:
        for power in powers:
            net = build(template, cfg, Case(power, load), source_pu=source_pu)
            result = check_operation(net, cfg, locations=source_pu is not None)
            violations = list(result.pop("violations"))
            if source_pu is not None:
                result["source_pu"] = source_pu
            for key, relay in protection["relays"].items():
                sw = net.switch.loc[int(key)]
                line = net.line.loc[sw.element]
                side = "from" if line.from_bus == sw.bus else "to"
                amps = 1000 * net.res_line.at[sw.element, f"i_{side}_ka"]
                if not np.isfinite(amps):
                    raise ValueError("Invalid operating current")
                result[f"i_{key}_a"] = amps
                if source_pu is not None and key == "265":
                    # Positive at the breaker terminal means flow into the feeder.
                    result["p_265_mw"] = net.res_line.at[sw.element, f"p_{side}_mw"]
                if amps * protection["load_margin"] > relay["phase_a"]:
                    violations.append(f"load_{key}")
            rows.append(
                dict(
                    pv_mva=power,
                    load=load,
                    **result,
                    violations=",".join(violations) or "ok",
                )
            )
    return pd.DataFrame(rows)


def trip_rate(current_ka, pickup_a, tms, policy):
    """Fraction of timer completed per second. No start at the exact threshold."""
    if (
        pickup_a <= 0
        or tms <= 0
        or not np.isfinite(current_ka).all()
        or np.any(current_ka < 0)
    ):
        raise ValueError("Invalid relay current or setting")
    ratio = np.clip(1000 * current_ka / pickup_a, 1, policy["curve_limit"])
    return np.expm1(policy["curve_alpha"] * np.log(ratio)) / (policy["curve_k"] * tms)


def trip_time(initial, sustained, duration):
    """Integrate two constant rates with no reset during the current step."""
    first = np.divide(
        1.0, initial, out=np.full_like(initial, np.inf, dtype=float), where=initial > 0
    )
    remaining = np.maximum(0.0, 1 - initial * duration)
    later = np.divide(
        remaining, sustained, out=np.full_like(first, np.inf), where=sustained > 0
    )
    return np.where(first <= duration, first, duration + later)


@dataclass
class Signal:
    initial: np.ndarray
    sustained: np.ndarray

    def times(self, relay, tms, cfg):
        policy = cfg["protection"]

        def rates(values):
            phases = trip_rate(abs(values), relay["phase_a"], tms, policy)
            earth = trip_rate(abs(values.sum(axis=0)), relay["earth_a"], tms, policy)
            return np.concatenate([phases, earth[None]])

        # Independent timers for each phase and the residual element.
        timers = trip_time(
            rates(self.initial),
            rates(self.sustained),
            cfg["pv"]["initial_max_ms"] / 1000,
        )
        return timers.min(axis=0)


def signals(seq, cfg, kind, powers):
    """Interpolate complex phasors before taking magnitudes. The network is linear."""
    pv = cfg["pv"]
    off = seq.solve(kind, 0.0)
    on = seq.solve(kind, seq.injection(1.0, 1.0))
    if (
        max(off.balance_ka.max(), on.balance_ka.max())
        * (1 + powers.max() * pv["initial_a"] / pv["reference_a"])
        > cfg["fault"]["balance_limit_ka"]
    ):
        raise ValueError("Unbalanced sequence currents")
    out = {}
    for switch in seq.breakers:
        intercept = off.phase_ka[switch][:, None, :]
        slope = (on.phase_ka[switch] - off.phase_ka[switch])[:, None, :]
        gain = powers[None, :, None] / pv["reference_a"]
        out[switch] = Signal(
            intercept + slope * gain * pv["initial_a"],
            intercept + slope * gain * pv["sustained_a"],
        )
    return out


def zones(seq):
    """Classify by the closed path, independent of which relay operates first."""

    def downstream(key):
        return seq.paths[seq.breakers[key][1]].astype(bool)

    a, b, section = map(downstream, (265, 270, 322))
    valid = (seq.scale == 1) & (a | b)
    if (a & b).any() or (section & ~a).any() or valid.sum() != 68:
        raise ValueError("Invalid protection areas")
    primary = np.where(section, 322, np.where(a, 265, 270))
    return valid, primary


def classify(primary, backup, unrelated, paired, policy):
    """A backup must stay quiet through clearing plus the specified reserve."""
    clearing = primary + policy["breaker_s"]
    gap = np.full_like(primary, np.nan, dtype=float)
    finite = paired & np.isfinite(primary) & np.isfinite(backup)
    np.subtract(backup, clearing, out=gap, where=finite)
    return (
        clearing,
        gap,
        {
            "no_trip": ~np.isfinite(primary),
            "slow": np.isfinite(primary) & (clearing > policy["primary_limit_s"]),
            "backup_missing": paired & ~np.isfinite(backup),
            "backup_slow": paired
            & np.isfinite(backup)
            & (backup + policy["breaker_s"] > policy["backup_limit_s"]),
            "grading": finite & (gap < policy["reserve_s"]),
            "unwanted": np.isfinite(unrelated) & (unrelated <= clearing),
        },
    )


def assess(seq, currents, profile, cfg):
    if profile not in ("existing", "adapted"):
        raise ValueError("Unknown protection settings")
    policy = cfg["protection"]
    valid, primary = zones(seq)
    times = {}
    for key, signal in currents.items():
        relay = policy["relays"][str(key)]
        tms = (
            relay.get("adapted_tms", relay["tms"])
            if profile == "adapted"
            else relay["tms"]
        )
        times[key] = signal.times(relay, tms, cfg)[:, valid]
    main = primary[valid]
    paired = main == 322
    command = np.where(
        paired, times[322], np.where(main == 265, times[265], times[270])
    )
    unrelated = np.minimum.reduce(
        [
            np.where((main == key) | (paired & (key == 265)), np.inf, t)
            for key, t in times.items()
        ]
    )
    clear, gap, flags = classify(command, times[265], unrelated, paired, policy)
    return dict(
        primary=main,
        times=times,
        clear=clear,
        gap=gap,
        flags=flags,
        unrelated=unrelated,
        buses=seq.buses.to_numpy()[valid],
        valid=valid,
    )
