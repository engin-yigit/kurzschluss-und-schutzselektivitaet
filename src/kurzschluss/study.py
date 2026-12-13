"""Protection sweep and evidence tables for the three study options."""

import numpy as np
import pandas as pd

from .duty import duty_rows, earth_ac_rows
from .model import ROOT, Case, build, reference, settings
from .protection import assess, operating_limits, ratings, signals
from .scenarios import zero_variants
from .sequences import Sequences

CONTEXT = ["strength", "grid_z0", "line_z0", "trafo_z0"]
OPTIONS = [("A", "existing", 0.0), ("B", "existing", None), ("C", "adapted", None)]


def _context(case, mode, kind, profile):
    return dict(
        **{key: getattr(case, key) for key in CONTEXT},
        mode=mode,
        fault=kind,
        profile=profile,
    )


def _summary(a, ctx, powers):
    buses = a["buses"]
    worst = np.where(np.isfinite(a["gap"]), a["gap"], np.inf).argmin(axis=1)
    margin = a["gap"][np.arange(len(powers)), worst]
    slow = a["clear"].argmax(axis=1)
    flags = a["flags"]
    return pd.DataFrame(
        dict(
            **ctx,
            pv_mva=powers,
            graded_bus=np.where(np.isfinite(margin), buses[worst], np.nan),
            min_gap_s=margin,
            slow_bus=buses[slow],
            max_clear_s=a["clear"].max(axis=1),
            max_backup_command_s=a["times"][265][:, a["primary"] == 322].max(axis=1),
            **{name: value.sum(axis=1) for name, value in flags.items()},
            failures=np.logical_or.reduce(list(flags.values())).sum(axis=1),
        )
    )


def transitions(a, ctx, powers):
    """Report every per-cause transition, including recovery and nonmonotone cases."""
    for name, flag in a["flags"].items():
        for r, c in zip(*np.nonzero(flag[1:] != flag[:-1])):
            yield dict(
                **ctx,
                reason=name,
                bus=a["buses"][c],
                primary=a["primary"][c],
                low_mva=powers[r],
                high_mva=powers[r + 1],
                failed_after=flag[r + 1, c],
                gap_before_s=a["gap"][r, c],
                gap_after_s=a["gap"][r + 1, c],
            )


def details(a, currents, ctx, powers, cfg):
    """Nominal reference cases including all faults inside the three zones."""
    for name, profile, value in OPTIONS:
        if profile != ctx["profile"]:
            continue
        target = cfg["pv"]["base_mva"] if value is None else value
        idx = np.flatnonzero(powers == target).item()
        rows = dict(
            **ctx,
            option=name,
            pv_mva=target,
            bus=a["buses"],
            primary=a["primary"],
            clear_s=a["clear"][idx],
            gap_s=a["gap"][idx],
            **{k: v[idx] for k, v in a["flags"].items()},
        )
        for switch, sig in currents.items():
            rows[f"trip_{switch}_s"] = a["times"][switch][idx]
            for stage in ("initial", "sustained"):
                abc = getattr(sig, stage)[:, idx][:, a["valid"]]
                rows[f"{stage}_{switch}_imax_ka"] = abs(abc).max(axis=0)
                rows[f"{stage}_{switch}_3i0_ka"] = abs(abc.sum(axis=0))
        yield pd.DataFrame(rows)


def decision_table(scan, operation):
    """Combine the invariant three-phase rows with each earth-fault variant."""
    rows = []
    admissible = operation.violations.eq("ok").groupby(operation.pv_mva).all()
    for (profile, strength), group in scan.groupby(["profile", "strength"]):
        three = group[group.fault == "3ph"]
        for z, earth in group[group.fault == "1ph"].groupby(CONTEXT[1:]):
            combined = pd.concat([three, earth], ignore_index=True)
            by_power = combined.groupby("pv_mva").failures.sum()
            if not by_power.index.equals(admissible.index) or len(combined) != 4 * len(
                by_power
            ):
                raise ValueError("Incomplete protection scan")
            failed = by_power > 0
            edges = failed.to_numpy()[1:] != failed.to_numpy()[:-1]
            first = combined[combined.failures > 0].sort_values("pv_mva")
            critical = first.iloc[0].pv_mva if len(first) else np.nan
            gaps = combined.min_gap_s
            worst = combined.loc[gaps.idxmin() if gaps.notna().any() else 0]
            rows.append(
                dict(
                    profile=profile,
                    strength=strength,
                    grid_z0=z[0],
                    line_z0=z[1],
                    trafo_z0=z[2],
                    checked=len(by_power),
                    operating_failures=(~admissible).sum(),
                    protection_failures=failed.sum(),
                    changes=edges.sum(),
                    first_failed_mva=critical,
                    largest_passing_mva=by_power[~failed & admissible].index.max(),
                    min_gap_s=worst.min_gap_s,
                    gap_bus=worst.graded_bus,
                    gap_mva=worst.pv_mva,
                    gap_mode=worst["mode"],
                    gap_fault=worst.fault,
                    max_clear_s=combined.max_clear_s.max(),
                )
            )
    return pd.DataFrame(rows)


def protection_sweep(template, cfg, powers, *, base_outputs=False):
    """Evaluate the fault grid once, independent of load-flow setpoints."""
    scans, changes, options, duties = [], [], [], []
    for strength in cfg["grid"]["strength_factors"]:
        base = Case(0, max(cfg["operation"]["load_factors"]), strength)
        for case in zero_variants(cfg, base):
            net = build(template, cfg, case)
            for mode in ("min", "max"):
                seq = Sequences(net, cfg, mode)
                for kind in ("3ph", "1ph") if case == base else ("1ph",):
                    currents = signals(seq, cfg, kind, powers)
                    for profile in ("existing", "adapted"):
                        ctx = _context(case, mode, kind, profile)
                        a = assess(seq, currents, profile, cfg)
                        scans.append(_summary(a, ctx, powers))
                        changes.extend(transitions(a, ctx, powers))
                        if not base_outputs:
                            continue
                        if strength == 1.0 and case == base:
                            options.extend(details(a, currents, ctx, powers, cfg))
                        if kind == "3ph":
                            duties.extend(
                                dict(**ctx, **r)
                                for r in duty_rows(net, seq, currents, a, powers, cfg)
                            )
                        else:
                            duties.extend(
                                dict(**ctx, **r)
                                for r in earth_ac_rows(currents, a, powers, cfg)
                            )
    scan = pd.concat(scans, ignore_index=True)
    if len(scan) != 120 * len(powers):
        raise ValueError("Unexpected number of study cases")
    change = pd.DataFrame(
        changes,
        columns=CONTEXT
        + [
            "mode",
            "fault",
            "profile",
            "reason",
            "bus",
            "primary",
            "low_mva",
            "high_mva",
            "failed_after",
            "gap_before_s",
            "gap_after_s",
        ],
    )
    results = {
        "data/schutzscan": scan,
        "tables/wechsel": change,
    }
    if base_outputs:
        option = pd.concat(options, ignore_index=True)
        if len(option) != 816:
            raise ValueError("Unexpected number of reference cases")
        results["tables/schutzfaelle"] = option
        results["tables/betriebsmittel"] = pd.DataFrame(duties)
    return results


def run(template, cfg, powers, operation):
    results = protection_sweep(template, cfg, powers, base_outputs=True)
    results["data/betrieb"] = operation
    results["tables/grenzleistung"] = decision_table(
        results["data/schutzscan"], operation
    )
    return results


def write_results(tables):
    for name, data in tables.items():
        path = ROOT / "results" / (name + ".csv")
        path.parent.mkdir(parents=True, exist_ok=True)
        data.to_csv(path, index=False, float_format="%.10g", na_rep="NA")
        print(path.name, len(data))


def main():
    cfg = settings()
    template = reference(cfg)
    powers = ratings(cfg)
    operation = operating_limits(template, cfg, powers)
    write_results(run(template, cfg, powers, operation))


if __name__ == "__main__":
    main()
