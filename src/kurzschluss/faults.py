"""Calculate and cross-check fault currents before publishing any results."""

import csv
from itertools import product
from math import hypot, sqrt

import numpy as np
import pandas as pd
from pandapower.shortcircuit import calc_sc

from .model import ROOT, Case, build, reference, settings
from .scenarios import zero_variants
from .sequences import Sequences


def hand_calculation(cfg, mode):
    """Scalar check for the unloaded radial circuit, independent of network code."""
    grid, fault = cfg["grid"], cfg["fault"]
    c = fault["voltage_factors_" + mode][0]
    voltage = 20.0
    xq = c * voltage**2 / (grid[mode + "_mva"] * hypot(1, grid["rx"]))
    rq = xq * grid["rx"]
    r, x = 0.0, 0.0
    with (ROOT / "data/pfad_190.csv").open(encoding="utf-8") as stream:
        for section in csv.DictReader(stream):
            length = float(section["length_km"])
            temperature = (
                cfg["line"][section["type"]]["endtemp_degree"] if mode == "min" else 20
            )
            r += (
                length
                * float(section["r_ohm_per_km"])
                * (1 + fault["resistance_alpha_per_k"] * (temperature - 20))
            )
            x += length * float(section["x_ohm_per_km"])
    z = hypot(rq + r, xq + x)
    return dict(
        mode=mode,
        bus=fault["hand_bus"],
        c=c,
        rq_ohm=rq,
        xq_ohm=xq,
        rl_ohm=r,
        xl_ohm=x,
        z_ohm=z,
        hand_ka=c * voltage / (sqrt(3) * z),
    )


def discrepancy(actual, reference, limit, label):
    if not np.isfinite(reference).all() or np.any(np.asarray(reference) <= 0):
        raise ValueError(f"{label}: invalid reference")
    diff = 100 * abs(actual - reference) / reference
    if not np.isfinite(diff).all() or np.any(diff > limit):
        raise ValueError(f"{label}: validation failed ({np.max(diff):.5g} %)")
    return diff


def _check_peak_and_thermal(seq, result, ik, duration, freq, limit):
    z = seq.z1.diagonal()
    kappa = 1.02 + 0.98 * np.exp(-3 * z.real / z.imag)
    grid = seq.emf / abs(z) * seq.scale
    peak = np.sqrt(2) * (ik + (kappa - 1) * grid)
    # Integrate the decaying DC term with constant AC component over duration.
    exponent = 4 * freq * duration * np.log(kappa - 1)
    thermal = ik * np.sqrt(1 + 2 * np.expm1(exponent) / exponent)
    return {
        "ip_error_pct": discrepancy(result.ip_ka.to_numpy(), peak, limit, "ip"),
        "ith_error_pct": discrepancy(result.ith_ka.to_numpy(), thermal, limit, "Ith"),
    }


def fault_table(net, cfg, case, mode, kind):
    """One row per faulted bus. Never use bus currents as breaker currents."""
    f, pv = cfg["fault"], cfg["pv"]
    limit = f["comparison_limit_percent"]
    seq = Sequences(net, cfg, mode)
    initial = seq.injection(case.pv_mva, pv["initial_a"] / pv["reference_a"])
    sustained = seq.injection(case.pv_mva, pv["sustained_a"] / pv["reference_a"])
    standard = seq.equivalent(kind, initial)
    three = kind == "3ph"
    calc_sc(
        net,
        case=mode,
        fault=kind,
        topology="radial",
        lv_tol_percent=f["lv_tolerance_percent"],
        ip=three,
        ith=three,
        tk_s=f["thermal_reference_s"],
        branch_results=False,
    )
    pp_result = net.res_bus_sc.loc[seq.buses]
    ik = pp_result.ikss_ka.to_numpy()
    cols = dict(
        fault=kind,
        mode=mode,
        strength=case.strength,
        pv_mva=case.pv_mva,
        grid_z0=case.grid_z0,
        line_z0=case.line_z0,
        trafo_z0=case.trafo_z0,
        bus=seq.buses,
        vn_kv=net.bus.vn_kv.to_numpy(),
        ikss_ka=ik,
        check_ka=standard,
        ik_error_pct=discrepancy(ik, standard, limit, "Ik"),
    )
    if three:
        cols.update(
            ip_ka=pp_result.ip_ka.to_numpy(),
            ith_ka=pp_result.ith_ka.to_numpy(),
            tk_s=f["thermal_reference_s"],
        )
        cols.update(
            _check_peak_and_thermal(
                seq, pp_result, standard, f["thermal_reference_s"], net.f_hz, limit
            )
        )
    for stage, injection in (("initial", initial), ("sustained", sustained)):
        sol = seq.solve(kind, injection)
        if (
            not np.isfinite(sol.balance_ka).all()
            or sol.balance_ka.max() > f["balance_limit_ka"]
        ):
            raise ValueError("Current balance failed")
        cols[f"{stage}_fault_ka"] = sol.fault_ka
        cols[f"{stage}_balance_ka"] = sol.balance_ka
        for switch, abc in sol.phase_ka.items():
            cols[f"{stage}_{switch}_imax_ka"] = abs(abc).max(axis=0)
            cols[f"{stage}_{switch}_3i0_ka"] = abs(sol.residual_ka[switch])
    table = pd.DataFrame(cols)
    if not np.isfinite(table.select_dtypes("number")).all().all():
        raise ValueError("Non-finite current or input")
    return table


def hand_table(results, cfg):
    sample = results.query("fault == '3ph' and pv_mva == 0 and strength == 1")
    rows = []
    for mode in ("min", "max"):
        values = hand_calculation(cfg, mode)
        current = sample.loc[
            (sample["mode"] == mode) & (sample.bus == values["bus"]), "ikss_ka"
        ].item()
        error = discrepancy(
            current, values["hand_ka"], cfg["fault"]["comparison_limit_percent"], "Hand"
        )
        rows.append(dict(**values, pandapower_ka=current, error_pct=error))
    return pd.DataFrame(rows)


def calculate(cfg):
    template = reference(cfg)
    tables = []
    for strength, rating in product(
        cfg["grid"]["strength_factors"], cfg["pv"]["cases_mva"]
    ):
        base = Case(rating, max(cfg["operation"]["load_factors"]), strength)
        for case in zero_variants(cfg, base):
            net = build(template, cfg, case)
            for mode in ("max", "min"):
                # Z0 does not enter a three-phase fault. Avoid duplicate rows.
                if case == base:
                    tables.append(fault_table(net, cfg, case, mode, "3ph"))
                tables.append(fault_table(net, cfg, case, mode, "1ph"))
    results = pd.concat(tables, ignore_index=True)
    keys = [
        "fault",
        "mode",
        "strength",
        "pv_mva",
        "grid_z0",
        "line_z0",
        "trafo_z0",
        "bus",
    ]
    expected = (
        len(template.bus)
        * 2
        * len(cfg["grid"]["strength_factors"])
        * len(cfg["pv"]["cases_mva"])
    )
    if (
        len(results) != expected * 10
        or results.duplicated(keys).any()
        or results.fault.eq("3ph").sum() != expected
    ):
        raise ValueError("Missing or repeated scenario")
    return results, hand_table(results, cfg)


def extrema(results):
    nominal = results.query(
        "strength == 1 and grid_z0 == 1 and line_z0 == 1 and trafo_z0 == 1"
    )
    groups = ["fault", "mode", "pv_mva", "vn_kv"]
    by = nominal.groupby(groups)["ikss_ka"]
    return pd.concat(
        [
            nominal.loc[index, groups + ["bus", "ikss_ka", "ip_ka", "ith_ka"]].assign(
                extreme=label
            )
            for index, label in [(by.idxmin(), "min"), (by.idxmax(), "max")]
        ]
    ).sort_values(groups + ["extreme"])


def main():
    results, hand = calculate(settings())
    for name, table in (
        ("data/kurzschluss", results),
        ("tables/handrechnung", hand),
        ("tables/extremwerte", extrema(results)),
    ):
        target = ROOT / "results" / (name + ".csv")
        target.parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(target, index=False, float_format="%.12g", na_rep="NA")
        print(target.name, len(table))
    print(hand.to_string(index=False))


if __name__ == "__main__":
    main()
