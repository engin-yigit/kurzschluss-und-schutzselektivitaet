"""Checks for the additional grid and the separation of operating and fault limits."""

import numpy as np
import pandas as pd
import pytest

from kurzschluss.model import ROOT, Case, build
from kurzschluss.operation import check_operation
from kurzschluss.protection import assess, signals
from kurzschluss.scenarios import power_grid
from kurzschluss.sensitivity import boundaries, steady_times
from kurzschluss.sequences import Sequences


def test_separate_grid(template, cfg):
    spec = cfg["sensitivity"]
    grid = power_grid(0, spec["max_mva"], spec["step_mva"])
    np.testing.assert_array_equal(grid, np.arange(65) / 4)
    with pytest.raises(ValueError):
        build(template, cfg, Case(16, 0.1))
    with pytest.raises(ValueError):
        build(template, cfg, Case(16.25, 0.1), source_pu=1.02)
    with pytest.raises(ValueError):
        build(template, cfg, Case(16, 0.1), source_pu=1.01)


def test_load_pickup_and_inverse_time(cfg):
    trip, clear = steady_times([280, 350, 352.5], cfg["protection"])
    assert np.isinf(trip[:2]).all() and np.isinf(clear[:2]).all()
    seconds = 0.14 * 0.22 / ((352.5 / 350) ** 0.02 - 1)
    assert trip[2] == pytest.approx(seconds)
    assert clear[2] == pytest.approx(seconds + 0.08)


def test_reverse_pickup_on_feeder_b(template, cfg):
    """Distinguish momentary pickup, sustained pickup and an unwanted command."""
    spec = cfg["sensitivity"]
    powers = np.array(power_grid(0, spec["max_mva"], spec["step_mva"]))
    # Independent two-stage calculation at 16 MVA with a fresh timer.
    ratio = 16 / (20 * np.sqrt(3) * 0.350)
    t_initial = 0.14 * 0.22 / ((ratio * 175 / 158.8) ** 0.02 - 1)
    t_steady = 0.14 * 0.22 / (ratio**0.02 - 1)
    command = 0.05 + (1 - 0.05 / t_initial) * t_steady
    assert command == pytest.approx(5.519, abs=0.0005)
    latest_clear = 0.0
    for strength in cfg["grid"]["strength_factors"]:
        net = build(template, cfg, Case(0, 0.6, strength))
        for mode in ("min", "max"):
            seq = Sequences(net, cfg, mode)
            currents = signals(seq, cfg, "3ph", powers)
            result = assess(seq, currents, "existing", cfg)
            feeder = result["primary"] == 270
            assert feeder.sum() == 32
            # At a three-phase fault on B, Q265 carries the park current towards bus 39.
            angle = np.angle(seq.z1[seq.pv, seq.pv])
            for stage, factor, first in [
                ("initial", 175 / 158.8, 11.25),
                ("sustained", 1, 12.25),
            ]:
                phase = getattr(currents[265], stage)[0][:, result["valid"]][:, feeder]
                expected = -powers * factor * np.exp(-1j * angle) / (20 * np.sqrt(3))
                np.testing.assert_allclose(
                    phase, np.broadcast_to(expected[:, None], phase.shape), atol=1e-12
                )
                assert ((abs(phase) > 0.350) == (powers[:, None] >= first)).all()
            commands = result["times"][265][:, feeder]
            clears = result["clear"][:, feeder]
            assert np.isinf(commands[powers < 12.25]).all()
            assert np.isfinite(commands[powers >= 12.25]).all()
            assert (commands > clears).all()
            assert not result["flags"]["unwanted"][:, feeder].any()
            np.testing.assert_allclose(commands[-1], command, atol=1e-10, rtol=0)
            latest_clear = max(latest_clear, clears[-1].max())
    assert latest_clear == pytest.approx(0.592, abs=0.0005)
    print(
        "16 MVA, Q265 prospective command / latest Q270 clearing (s):",
        command,
        latest_clear,
    )


def test_initial_and_repeated_crossings(cfg):
    data = pd.read_csv(ROOT / "results/data/zusatz_betrieb.csv").iloc[:5].copy()
    data["i_265_a"] = [351, 350, 280, 281, 351]
    events = pd.DataFrame(boundaries(data, cfg))
    assert list(events.query("criterion=='load_265'").event) == [
        "initial_violation",
        "recovery",
        "violation",
    ]
    pickup = events.query("criterion=='pickup_265'")
    assert list(pickup.event) == ["initial_violation", "recovery", "violation"]
    assert list(pickup.pv_mva) == [0, 0.25, 1.0]
    assert np.isnan(pickup.iloc[0].previous_mva)


@pytest.mark.parametrize("kind", ["1ph", "3ph"])
def test_extended_direct_fault_solution(template, cfg, kind):
    # Source voltage setpoint and load affect only the load flow.
    a = build(template, cfg, Case(0, 0.6))
    b = build(template, cfg, Case(16, 0.1), source_pu=1.0)
    for mode in ("min", "max"):
        interpolated = signals(
            Sequences(a, cfg, mode), cfg, kind, np.array([0.0, 16.0])
        )
        direct = Sequences(b, cfg, mode)
        for stage, factor in [("initial", 175 / 158.8), ("sustained", 1)]:
            answer = direct.solve(kind, 16 * factor / (np.sqrt(3) * 20))
            for relay, values in interpolated.items():
                np.testing.assert_allclose(
                    getattr(values, stage)[:, 1], answer.phase_ka[relay], atol=1e-12
                )


@pytest.mark.parametrize(
    "voltage,load,power", [(1.0, 0.6, 0), (1.0, 0.1, 14.25), (1.02, 0.1, 14.5)]
)
def test_source_power_balance(template, cfg, voltage, load, power):
    """Reconstruct Q265 at bus 39 from the source and the other feeder."""
    net = build(template, cfg, Case(power, load), source_pu=voltage)
    check_operation(net, cfg)
    source = net.res_ext_grid.iloc[0]
    other = net.res_line.loc[165]
    assert net.line.at[165, "from_bus"] == 39
    sb = complex(other.p_from_mw, other.q_from_mvar)
    sa = complex(source.p_mw, source.q_mvar) - sb
    amps_per_mva = 1000 / (np.sqrt(3) * 20 * voltage)
    df = pd.read_csv(ROOT / "results/data/zusatz_betrieb.csv")
    row = df.set_index(["source_pu", "load", "pv_mva"]).loc[(voltage, load, power)]
    assert row.i_265_a == pytest.approx(abs(sa) * amps_per_mva, abs=1e-5)
    assert row.p_265_mw == pytest.approx(sa.real, abs=1e-6)
    assert row.i_270_a == pytest.approx(abs(sb) * amps_per_mva, abs=1e-5)


def test_operating_results():
    folder = ROOT / "results"
    op = pd.read_csv(folder / "data/zusatz_betrieb.csv")
    events = pd.read_csv(folder / "tables/zusatz_grenzen.csv")
    assert len(op) == 260 and not op.duplicated(["source_pu", "load", "pv_mva"]).any()
    assert len(events) == 48
    failed = events.query("event!='no_violation'").set_index(
        ["source_pu", "load", "criterion"]
    )
    assert failed.pv_mva.to_dict() == {
        (1.0, 0.6, "load_270"): 0,
        (1.0, 0.1, "mv_max"): 15.5,
        (1.02, 0.1, "mv_max"): 9.5,
        (1.0, 0.1, "line"): 14,
        (1.02, 0.1, "line"): 14.25,
        (1.0, 0.1, "load_265"): 11.75,
        (1.02, 0.1, "load_265"): 11.75,
        (1.0, 0.1, "pickup_265"): 14.25,
        (1.02, 0.1, "pickup_265"): 14.5,
    }
    assert failed.loc[(1.0, 0.6, "load_270"), "event"] == "initial_violation"
    initial = op.query("source_pu==1 and load==0.6")
    assert len(initial) == 65 and initial.violations.eq("load_270").all()
    assert initial.i_270_a.between(240, 300, inclusive="neither").all()
    assert op.query("source_pu==1.02 and load==0.6").violations.eq("ok").all()
    crossings = failed.query("event=='violation'")
    assert (crossings.pv_mva - crossings.previous_mva).eq(0.25).all()
    assert (crossings.previous_value <= crossings.limit).all()
    assert (crossings.value > crossings.limit).all()
    assert op.pickup_265.equals(op.i_265_a.gt(350))
    starts = op[op.pickup_265]
    assert len(starts) == 15 and starts.p_265_mw.lt(0).all()
    assert starts.line_max_percent.gt(100).all()
    assert starts.line_max_id.eq(59).all()
    assert np.isinf(op.loc[~op.pickup_265, ["trip_265_s", "clear_265_s"]]).all().all()
    expected = 0.14 * 0.22 / ((starts.i_265_a / 350) ** 0.02 - 1)
    np.testing.assert_allclose(starts.trip_265_s, expected)
    np.testing.assert_allclose(starts.clear_265_s, expected + 0.08)
    base = pd.read_csv(folder / "data/betrieb.csv")
    overlap = op.query("source_pu==1.02 and pv_mva<=7.5")[base.columns]
    pd.testing.assert_frame_equal(
        overlap.reset_index(drop=True),
        base[base.pv_mva.isin(op.pv_mva)].reset_index(drop=True),
    )


def test_fault_results():
    folder = ROOT / "results/data"
    extra = pd.read_csv(folder / "zusatz_schutzscan.csv")
    base = pd.read_csv(folder / "schutzscan.csv")
    assert len(extra) == 7800
    assert extra.groupby("pv_mva").size().eq(120).all()
    keys = [
        "strength",
        "grid_z0",
        "line_z0",
        "trafo_z0",
        "mode",
        "fault",
        "profile",
        "pv_mva",
    ]
    assert not extra.duplicated(keys).any()
    counts = (
        extra.groupby(["pv_mva", "strength", "mode", "profile", "fault"])
        .size()
        .unstack()
    )
    assert counts["1ph"].eq(9).all() and counts["3ph"].eq(1).all()
    for profile, tms in [("existing", 0.07), ("adapted", 0.05)]:
        floor = 0.14 * (0.22 - tms) / (20**0.02 - 1) - 0.08
        minima = extra[extra.profile == profile].groupby("pv_mva").min_gap_s.min()
        np.testing.assert_allclose(minima, floor, atol=1e-9)
    assert extra.failures.eq(0).all()
    assert extra.min_gap_s.ge(0.2).all()
    assert extra.max_clear_s.le(1.5).all()
    assert (extra.max_backup_command_s + 0.08).le(2).all()
    assert pd.read_csv(ROOT / "results/tables/zusatz_wechsel.csv").empty
    overlap = extra[extra.pv_mva <= 7.5].reset_index(drop=True)
    pd.testing.assert_frame_equal(
        overlap, base[base.pv_mva.isin(extra.pv_mva)].reset_index(drop=True)
    )
