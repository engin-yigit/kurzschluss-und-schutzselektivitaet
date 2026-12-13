"""Conditional MV equipment checks up to primary grid-side interruption."""

import numpy as np


def thermal(initial, sustained, grid, kappa, clearing, step, frequency):
    """I²t in kA²s. AC current changes after step, DC is from the grid only."""
    first = np.minimum(clearing, step)
    ac = initial**2 * first + sustained**2 * (clearing - first)
    decay = 4 * frequency * np.log(kappa - 1)
    dc = 2 * grid**2 * np.expm1(decay * clearing) / decay
    return ac + dc


def _limits(item, cfg):
    equipment = cfg["equipment"]
    if item == "bus_39":
        limits = equipment["busbar"]
    elif item == "cable_60":
        limits = equipment["cable"]
    else:
        limits = equipment["breaker"]
    return dict(
        ac=limits.get("breaking_ka"),
        peak=limits.get("making_ka", limits.get("peak_ka")),
        energy=limits["duration_s"] * limits["short_time_ka"] ** 2,
        duration=limits.get("max_duration_s", limits["duration_s"]),
    )


def _maximum(item, metric, values, duration, buses, powers, cfg):
    bound = _limits(item, cfg)[metric]
    if not np.isfinite(values).all():
        raise ValueError("Non-finite equipment stress")
    row, col = np.unravel_index(values.argmax(), values.shape)
    maximum = values[row, col]
    return dict(
        item=item,
        metric=metric,
        maximum=maximum,
        limit=bound,
        ratio=maximum / bound,
        within=maximum <= bound,
        bus=buses[col],
        pv_mva=powers[row],
        clearing_s=duration[row, col],
    )


def earth_ac_rows(currents, assessment, powers, cfg):
    """AC comparison only. No peak or thermal claim for earth faults."""
    for switch, sig in currents.items():
        worst = np.maximum(abs(sig.initial), abs(sig.sustained)).max(axis=0)
        yield _maximum(
            f"cb_{switch}",
            "ac",
            worst[:, assessment["valid"]],
            assessment["clear"],
            assessment["buses"],
            powers,
            cfg,
        )


def duty_rows(net, seq, currents, assessment, powers, cfg):
    """Calculate maxima for three-phase faults. No assumption of LV coordination."""
    pv = cfg["pv"]
    equipment = cfg["equipment"]
    cable = equipment["cable"]
    if (
        net.switch.at[322, "element"] != cable["line"]
        or net.line.at[cable["line"], "std_type"] != cable["type"]
    ):
        raise ValueError("Cable and protection location disagree")
    if min(equipment[key]["rated_kv"] for key in ("breaker", "busbar")) < seq.voltage:
        raise ValueError("Equipment voltage mismatch")
    if powers[0] != 0 or np.any(np.diff(powers) <= 0):
        raise ValueError("First case must be the PV-free reference")
    # Include the station bus as a separate fault with assumed external clearing.
    source = cfg["network"]["source_bus"]
    mask = assessment["valid"].copy()
    root = seq.buses.get_loc(source)
    mask[root] = True
    buses = seq.buses.to_numpy()[mask]
    dt = equipment["busbar"]["assumed_clear_s"]
    clear = np.insert(assessment["clear"], np.searchsorted(buses, source), dt, axis=1)
    z = seq.z1.diagonal()[mask]
    kappa = 1.02 + 0.98 * np.exp(-3 * z.real / z.imag)
    for switch, sig in currents.items():
        first = sig.initial[0][:, mask]
        later = sig.sustained[0][:, mask]
        grid = abs(first[0])
        pv_peak = abs(first - first[0]) * pv["peak_a"] / pv["initial_a"]
        peak = np.sqrt(2) * kappa * grid + pv_peak
        for item in [f"cb_{switch}", "cable_60"] if switch == 322 else [f"cb_{switch}"]:
            if item != "cable_60":
                yield _maximum(
                    item,
                    "ac",
                    np.maximum(abs(first), abs(later)),
                    clear,
                    buses,
                    powers,
                    cfg,
                )
                yield _maximum(item, "peak", peak, clear, buses, powers, cfg)
            energy = thermal(
                abs(first),
                abs(later),
                grid,
                kappa,
                clear,
                pv["initial_max_ms"] / 1000,
                net.f_hz,
            )
            yield _maximum(item, "energy", energy, clear, buses, powers, cfg)
            yield _maximum(
                item,
                "duration",
                np.where(energy > 0, clear, 0),
                clear,
                buses,
                powers,
                cfg,
            )

    # Total prospective current at the 20 kV station bus, including the park.
    grid = abs(seq.emf[root] / seq.z1[root, root])
    park = powers[:, None] / (np.sqrt(3) * seq.voltage * pv["reference_a"])
    k = 1.02 + 0.98 * np.exp(-3 * seq.z1[root, root].real / seq.z1[root, root].imag)
    peak = np.sqrt(2) * k * grid + park * pv["peak_a"]
    duration = np.full_like(peak, dt)
    energy = thermal(
        grid + park * pv["initial_a"],
        grid + park * pv["sustained_a"],
        grid,
        k,
        duration,
        pv["initial_max_ms"] / 1000,
        net.f_hz,
    )
    for metric, values in (("peak", peak), ("energy", energy), ("duration", duration)):
        yield _maximum("bus_39", metric, values, duration, [source], powers, cfg)
