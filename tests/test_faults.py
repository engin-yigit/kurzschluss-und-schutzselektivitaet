"""Numerical, topological and physical checks of the fault-current study."""

import csv
from math import sqrt

import networkx as nx
import numpy as np
from pandapower.topology import create_nxgraph
import pytest

from kurzschluss.faults import discrepancy, fault_table, hand_calculation
from kurzschluss.model import ROOT, Case, build
from kurzschluss.protection import assess, signals
from kurzschluss.sequences import Sequences


def test_hand_route_matches_source(template, cfg):
    lines = template.line
    route = [cfg["network"]["source_bus"]]
    with (ROOT / "data/pfad_190.csv").open() as stream:
        for group in csv.DictReader(stream):
            part = lines.loc[list(map(int, group["line_ids"].split()))]
            assert part.type.eq(group["type"]).all()
            assert part.length_km.sum() == pytest.approx(
                float(group["length_km"]), abs=1e-10
            )
            for column in ("r_ohm_per_km", "x_ohm_per_km"):
                np.testing.assert_allclose(
                    part[column], float(group[column]), rtol=1e-12
                )
            for edge in part.itertuples():
                ends = {edge.from_bus, edge.to_bus}
                ends.remove(route[-1])
                route.append(ends.pop())
    assert route == nx.shortest_path(
        create_nxgraph(template), route[0], cfg["fault"]["hand_bus"]
    )


@pytest.mark.parametrize(
    "mode,expected", [("max", 2.0149383871), ("min", 1.3148002332)]
)
def test_scalar_and_source_limit(template, cfg, mode, expected):
    case = Case(0, 0.6)
    table = fault_table(build(template, cfg, case), cfg, case, mode, "3ph").set_index(
        "bus"
    )
    hand = hand_calculation(cfg, mode)
    assert hand["hand_ka"] == pytest.approx(expected)
    assert table.at[190, "ikss_ka"] == pytest.approx(hand["hand_ka"], rel=1e-9)
    assert table.at[39, "ikss_ka"] == pytest.approx(
        cfg["grid"][mode + "_mva"] / (20 * sqrt(3))
    )
    assert (table.ip_ka > table.ith_ka).all() and (table.ith_ka > table.ikss_ka).all()


@pytest.mark.parametrize("kind", ["1ph", "3ph"])
@pytest.mark.parametrize("mode", ["max", "min"])
def test_converter_conventions(template, cfg, kind, mode):
    frames = []
    for power in (0, 5):
        case = Case(power, 0.6)
        df = fault_table(build(template, cfg, case), cfg, case, mode, kind).set_index(
            "bus"
        )
        assert df.ik_error_pct.max() < 1e-8
        assert df.initial_balance_ka.max() < 1e-10
        assert df.sustained_balance_ka.max() < 1e-10
        assert ("ip_ka" in df) == ("ith_ka" in df) == (kind == "3ph")
        frames.append(df)
    off, on = frames
    np.testing.assert_allclose(off.ikss_ka, off.initial_fault_ka, rtol=1e-9)
    if mode == "min":
        np.testing.assert_allclose(on.ikss_ka, off.ikss_ka)
    else:
        assert (on.ikss_ka > off.ikss_ka).all()
    assert (
        on.at[190, "initial_fault_ka"]
        > on.at[190, "sustained_fault_ka"]
        > off.at[190, "ikss_ka"]
    )


def test_3ph_branch_currents_independent_divider(template, cfg):
    net = build(template, cfg, Case(5, 0.6))
    seq = Sequences(net, cfg, "max")
    j = seq.injection(5, 175 / 158.8)
    sol = seq.solve("3ph", j)
    idx = net.bus.index.get_loc
    # A fault on B draws exactly the converter current in reverse on A.
    ref = j * np.exp(-1j * np.angle(seq.z1[idx(34), idx(34)]))
    assert sol.phase_ka[265][0, idx(223)] == pytest.approx(-ref)
    assert sol.phase_ka[322][0, idx(223)] == pytest.approx(0)
    # From 34 to 190, calculate the voltage drop independently of the matrix.
    buses = nx.shortest_path(create_nxgraph(net), 34, 190)
    downstream = net.line[net.line.from_bus.isin(buses) & net.line.to_bus.isin(buses)]
    zd = (
        downstream.length_km * (downstream.r_ohm_per_km + 1j * downstream.x_ohm_per_km)
    ).sum()
    hand = hand_calculation(cfg, "max")
    total = complex(hand["rq_ohm"] + hand["rl_ohm"], hand["xq_ohm"] + hand["xl_ohm"])
    upstream = (20 * 1.1 / sqrt(3) - ref * zd) / total
    assert sol.phase_ka[265][0, idx(190)] == pytest.approx(upstream)
    assert sol.phase_ka[322][0, idx(190)] == pytest.approx(upstream + ref)


def test_earth_fault_32_by_radial_reduction(template, cfg):
    """Reduce the MV zero network towards bus 32, without nodal matrices."""
    net = build(template, cfg, Case(5, 0.6))
    graph = nx.Graph()
    for line in net.line.itertuples():
        length = line.length_km
        graph.add_edge(
            line.from_bus,
            line.to_bus,
            z=length * complex(line.r_ohm_per_km, line.x_ohm_per_km),
            z0=length * complex(line.r0_ohm_per_km, line.x0_ohm_per_km),
            shunt=1j * np.pi * net.f_hz * length * line.c0_nf_per_km * 1e-9,
        )
    source = (1.1 * 20**2 / 180) * complex(0.1, 1) / sqrt(1.01)
    y = {node: sum(edge["shunt"] for edge in graph[node].values()) for node in graph}
    y[39] += 1 / (source.imag * complex(3, 1))
    edges = list(nx.bfs_edges(graph, 32))
    for parent, child in reversed(edges):
        y[parent] += 1 / (graph[parent][child]["z0"] + 1 / y[child])
    # Voltages for one kA withdrawn at the fault, then scale by fault current.
    u = {32: -1 / y[32]}
    for parent, child in edges:
        u[child] = u[parent] / (1 + graph[parent][child]["z0"] * y[child])

    path = nx.shortest_path(graph, 39, 34)
    upstream = source + sum(graph[i][j]["z"] for i, j in zip(path, path[1:]))
    total = upstream + graph[34][32]["z"]
    seq = Sequences(net, cfg, "max")
    data = signals(seq, cfg, "1ph", np.array([0.0, 5.0]))
    result = assess(seq, data, "existing", cfg)
    index = np.flatnonzero(result["buses"] == 32).item()
    commands = {}
    for relay, start, end, pickup, tms in [
        (265, 39, 80, 100, 0.22),
        (322, 34, 32, 80, 0.07),
    ]:
        edge = graph[start][end]
        branch = (u[start] - u[end]) / edge["z0"] + u[start] * edge["shunt"]
        times = []
        for factor, stage in [
            (175 / 158.8, data[relay].initial),
            (1, data[relay].sustained),
        ]:
            injection = 5 * factor / (sqrt(3) * 20)
            i0 = (1.1 * 20 / sqrt(3) + abs(upstream) * injection) / (
                2 * total + 1 / y[32]
            )
            residual = 3 * branch * i0
            actual = stage[:, 1, net.bus.index.get_loc(32)].sum()
            assert actual == pytest.approx(residual, abs=1e-10)
            multiple = min(20, 1000 * abs(residual) / pickup)
            times.append(0.14 * tms / (multiple**0.02 - 1))
        assert times[0] > 0.05
        commands[relay] = 0.05 + (1 - 0.05 / times[0]) * times[1]
        assert result["times"][relay][1, index] == pytest.approx(
            commands[relay], abs=1e-10
        )
    assert result["gap"][1, index] == pytest.approx(
        commands[265] - commands[322] - 0.08, abs=1e-10
    )


def test_dyn_ground_path_and_phase_rotation(template, cfg):
    net = build(template, cfg, Case(0, 0.6))
    seq = Sequences(net, cfg, "max")
    sol = seq.solve("1ph", 0)
    low = net.bus.index.get_loc(14)
    high = net.bus.index.get_loc(190)
    assert sol.residual_ka[265][low] == pytest.approx(0, abs=1e-10)
    assert abs(sol.residual_ka[265][high]) > 0.5
    # LV earth fault appears in two MV phases. No zero-sequence transfer.
    amp = sol.fault_ka[low] * 0.4 / (20 * sqrt(3))
    np.testing.assert_allclose(
        sorted(abs(sol.phase_ka[265][:, low])), [0, amp, amp], atol=1e-10
    )
    for switch, phase in sol.phase_ka.items():
        np.testing.assert_allclose(
            phase.sum(axis=0), sol.residual_ka[switch], atol=1e-12
        )


def test_zero_variation_is_local_to_grounded_side(template, cfg):
    def earth(**kw):
        net = build(template, cfg, Case(0, 0.6, **kw))
        return Sequences(net, cfg, "min").solve("1ph", 0).fault_ka

    base = earth()
    low = (template.bus.vn_kv == 0.4).to_numpy()
    np.testing.assert_allclose(earth(grid_z0=1.3, line_z0=1.3)[low], base[low])
    np.testing.assert_allclose(earth(trafo_z0=1.3)[~low], base[~low])
    assert (earth(trafo_z0=1.3)[low] < base[low]).all()


def test_transformer_model_difference(template, cfg):
    net = build(template, cfg, Case(0, 0.6))
    pi = Sequences(net, cfg, "max").solve("1ph", 0).fault_ka
    t = Sequences(net, cfg, "max", include_magnetizing=True).solve("1ph", 0).fault_ka
    assert 0.0007 < max(abs(t / pi - 1)) < 0.0008


@pytest.mark.parametrize("actual,reference", [(1.011, 1.0), (np.nan, 1), (1, 0)])
def test_refuse_invalid_check(actual, reference):
    with pytest.raises(ValueError):
        discrepancy(actual, reference, 1, "test")
