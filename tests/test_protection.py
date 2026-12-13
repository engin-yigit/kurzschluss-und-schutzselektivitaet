from copy import deepcopy

import numpy as np
import pytest

from kurzschluss.duty import duty_rows, earth_ac_rows, thermal
from kurzschluss.model import Case, build
from kurzschluss.protection import (
    assess,
    classify,
    ratings,
    signals,
    trip_rate,
    trip_time,
    zones,
)
from kurzschluss.sequences import Sequences
from kurzschluss.scenarios import zero_variants
from kurzschluss.study import transitions


@pytest.mark.parametrize("cap,step_ms", [(20, 0), (np.inf, 50), (np.inf, 0)])
def test_timing_assumptions(template, cfg, cap, step_ms):
    """Diagnostic only. Perturb the curve truncation and the PV step duration."""
    variant = deepcopy(cfg)
    variant["protection"]["curve_limit"] = cap
    variant["pv"]["initial_max_ms"] = step_ms
    powers = ratings(cfg)
    minimum = np.inf
    for strength in cfg["grid"]["strength_factors"]:
        base = Case(0, 0.6, strength)
        for case in zero_variants(cfg, base):
            net = build(template, cfg, case)
            for mode in ("min", "max"):
                seq = Sequences(net, cfg, mode)
                for kind in ("3ph", "1ph") if case == base else ("1ph",):
                    curr = signals(seq, cfg, kind, powers)
                    result = assess(seq, curr, "existing", variant)
                    minimum = min(minimum, np.nanmin(result["gap"]))
                    assert not any(v.any() for v in result["flags"].values())
    assert minimum >= cfg["protection"]["reserve_s"]
    print("cap, step_ms, minimum gap (s)", cap, step_ms, minimum)


def test_normal_inverse_threshold_and_limit(cfg):
    rate = trip_rate(
        np.array([0.0, 0.35, 0.70, 3.5, 7.0, 10.5]), 350, 0.1, cfg["protection"]
    )
    assert np.all(rate[:2] == 0)
    assert 1 / rate[2] == pytest.approx(0.1 * 0.14 / (2**0.02 - 1))
    assert 1 / rate[3] == pytest.approx(0.297060, abs=1e-6)
    assert rate[4] == rate[5]
    assert np.all(np.diff(rate) >= 0)


@pytest.mark.parametrize("value", [-1, np.nan, np.inf])
def test_bad_current(value, cfg):
    with pytest.raises(ValueError):
        trip_rate(np.array([value]), 100, 0.1, cfg["protection"])


def test_separate_intervals():
    delay = trip_time(
        np.array([10.0, 30.0, 2.0, 0.0]), np.array([5.0, 0.0, 0.0, 2.0]), 0.05
    )
    np.testing.assert_allclose(delay, [0.15, 1 / 30, np.inf, 0.55])


def test_failure_categories(cfg):
    clear, gap, flags = classify(
        np.array([0.3, np.inf, 1.5, 0.2, 0.3]),
        np.array([0.5, 1.0, 1.95, np.inf, np.inf]),
        np.array([np.inf, np.inf, 1.0, np.inf, 0.37]),
        np.array([True, True, True, True, False]),
        cfg["protection"],
    )
    assert clear[0] == pytest.approx(0.38)
    assert gap[0] == pytest.approx(0.12)
    assert np.isnan(gap[4])
    for key, index in [
        ("no_trip", 1),
        ("grading", 0),
        ("backup_missing", 3),
        ("backup_slow", 2),
        ("slow", 2),
    ]:
        assert np.flatnonzero(flags[key]).tolist() == [index]
    assert np.flatnonzero(flags["unwanted"]).tolist() == [2, 4]


def test_both_edges_of_local_failure(cfg):
    grid = ratings(cfg)
    assert grid.size == 151
    assert np.allclose(np.diff(grid), 0.05)
    bad = np.zeros((len(grid), 1), dtype=bool)
    bad[21] = True
    a = dict(
        flags={"grading": bad},
        buses=[32],
        primary=[322],
        gap=np.zeros_like(bad, dtype=float),
    )
    changes = list(transitions(a, {}, grid))
    assert [(r["low_mva"], r["high_mva"], r["failed_after"]) for r in changes] == [
        (1.0, 1.05, True),
        (1.05, 1.1, False),
    ]


@pytest.fixture
def circuit(template, cfg):
    net = build(template, cfg, Case(0, 0.6))
    return net, Sequences(net, cfg, "max")


def test_zone_boundary(circuit):
    net, seq = circuit
    valid, primary = zones(seq)
    assert set(net.bus.index[~valid]) == {39, 14, 262}
    assert dict(zip(*np.unique(primary[valid], return_counts=True))) == {
        265: 17,
        270: 32,
        322: 19,
    }
    for bus, relay in [(34, 265), (32, 322), (190, 322), (223, 270)]:
        assert primary[seq.buses.get_loc(bus)] == relay


@pytest.mark.parametrize("kind", ["3ph", "1ph"])
def test_complex_interpolation_matches_direct_solve(circuit, cfg, kind):
    _, seq = circuit
    pv = cfg["pv"]
    powers = np.array([0, 5, 5.75])
    data = signals(seq, cfg, kind, powers)
    for stage in ("initial", "sustained"):
        direct = seq.solve(
            kind, seq.injection(5.75, pv[stage + "_a"] / pv["reference_a"])
        )
        for sw in seq.breakers:
            np.testing.assert_allclose(
                getattr(data[sw], stage)[:, 2], direct.phase_ka[sw], atol=1e-12
            )


def test_reverse_feed_and_grading(circuit, cfg):
    _, seq = circuit
    currents = signals(seq, cfg, "3ph", np.array([0.0, 5.0, 7.5]))
    existing = assess(seq, currents, "existing", cfg)
    adapted = assess(seq, currents, "adapted", cfg)
    i = np.flatnonzero(existing["buses"] == 223).item()
    assert abs(currents[265].initial[0, -1, seq.buses.get_loc(223)]) > 0
    assert np.isinf(existing["times"][265][:, i]).all()
    j = np.flatnonzero(existing["buses"] == 190).item()
    assert existing["times"][265][1, j] > existing["times"][265][0, j]
    assert existing["gap"][1, j] == pytest.approx(
        existing["times"][265][1, j] - existing["clear"][1, j]
    )
    assert adapted["gap"][1, j] > existing["gap"][1, j]
    np.testing.assert_allclose(adapted["times"][265], existing["times"][265])


def test_thermal_integral():
    assert thermal(4, 2, 0, 1.5, 0.1, 0.05, 50) == pytest.approx(1.0)
    assert thermal(4, 2, 0, 1.5, 0.02, 0.05, 50) == pytest.approx(0.32)
    assert thermal(4, 2, 3, 1.5, 0.1, 0.05, 50) > 1.0


def test_equipment_units_and_deliberate_overload(circuit, cfg):
    net, seq = circuit
    powers = np.array([0.0, 5.0])
    data = signals(seq, cfg, "3ph", powers)
    a = assess(seq, data, "existing", cfg)
    reduced = deepcopy(cfg)
    reduced["equipment"]["breaker"]["breaking_ka"] = 1.0
    rows = list(duty_rows(net, seq, data, a, powers, reduced))
    assert len(rows) == 17
    assert all(not row["within"] for row in rows if row["metric"] == "ac")
    cable = next(
        row for row in rows if row["item"] == "cable_60" and row["metric"] == "energy"
    )
    assert cable["limit"] == pytest.approx(17.39**2)
    assert cable["bus"] == 32
    earth = signals(seq, cfg, "1ph", powers)
    a = assess(seq, earth, "existing", cfg)
    assert {row["metric"] for row in earth_ac_rows(earth, a, powers, cfg)} == {"ac"}
