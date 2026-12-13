from copy import deepcopy
from dataclasses import replace

import networkx as nx
import numpy as np
from pandapower.topology import create_nxgraph
import pytest

from kurzschluss.model import Case, build, reference, validate
from kurzschluss.scenarios import pv_ratings, zero_variants


BASE = Case(5.0, 0.6)


def test_source_integrity(cfg):
    altered = deepcopy(cfg)
    altered["source"]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="digest"):
        reference(altered)


def test_area_and_switches(template, cfg):
    net = build(template, cfg, BASE)
    g = create_nxgraph(net)
    assert nx.is_tree(g)
    assert net.bus.vn_kv.value_counts().to_dict() == {20: 69, 0.4: 2}
    assert set(net.trafo.index) == {10, 48}
    assert set(net.trafo.lv_bus) == {14, 262}
    assert net.trafo.tap_pos.eq(0).all()
    assert net.trafo.shift_degree.eq(150).all()
    assert net.trafo.sn_mva.eq(0.63).all()
    for switch, bus, line, kind in [
        (265, 39, 162, "CB"),
        (270, 39, 165, "CB"),
        (96, 34, 60, "LBS"),
        (322, 34, 60, "CB"),
    ]:
        assert tuple(net.switch.loc[switch, ["bus", "element", "type"]]) == (
            bus,
            line,
            kind,
        )
    assert (net.line.at[162, "to_bus"], net.line.at[165, "from_bus"]) == (39, 39)
    assert 34 in nx.shortest_path(g, 39, 14)
    assert 34 not in nx.shortest_path(g, 39, 262)
    assert nx.shortest_path_length(g, 39, 190, weight="weight") == pytest.approx(
        20.292189
    )
    assert nx.shortest_path_length(g, 39, 223, weight="weight") == pytest.approx(
        18.475449
    )
    assert not {66, 8, 23, 88, 188, 31}.intersection(net.line.index)


def test_load_relocation_and_source_exclusion(template, cfg):
    net = build(template, cfg, Case(0, 0.6))
    assert net.sgen.empty and net.gen.empty and net.res_bus.empty
    assert (net.load.original_bus != net.load.bus).sum() == 55
    assert net.load.p_mw.sum() == pytest.approx(28.07)
    assert net.load.q_mvar.sum() == pytest.approx(5.699856604)
    g = create_nxgraph(net)
    g.remove_node(39)
    for start, expected in [(80, 8.766), (86, 8.076)]:
        buses = nx.node_connected_component(g, start)
        loads = net.load[net.load.bus.isin(buses)]
        assert (loads.p_mw * loads.scaling).sum() == pytest.approx(expected)


def test_pv_and_case_isolation(template, cfg):
    net = build(template, cfg, BASE)
    assert net.sgen.bus.tolist() == [34]
    assert net.sgen.iloc[0].sn_mva == net.sgen.iloc[0].p_mw == 5.0
    assert net.sgen.iloc[0].k == pytest.approx(175 / 158.8)
    net.line.at[60, "r0_ohm_per_km"] = 0
    assert "r0_ohm_per_km" not in template.line
    assert template.sgen.empty and template.ext_grid.empty


@pytest.mark.parametrize("factor", [0.8, 1.0, 1.2])
def test_upstream_cases(template, cfg, factor):
    net = build(template, cfg, replace(BASE, strength=factor))
    source = net.ext_grid.iloc[0]
    assert source.s_sc_min_mva == pytest.approx(120 * factor)
    assert source.s_sc_max_mva == pytest.approx(180 * factor)


def test_zero_impedance_sweep(template, cfg):
    cases = list(zero_variants(cfg, BASE))
    assert len(set(cases)) == len(cases) == 9
    ref = build(template, cfg, BASE)
    for case in cases:
        net = build(template, cfg, case)
        for key in ["r0_ohm_per_km", "x0_ohm_per_km"]:
            np.testing.assert_allclose(net.line[key], ref.line[key] * case.line_z0)
        for key in ["vk0_percent", "vkr0_percent"]:
            np.testing.assert_allclose(net.trafo[key], ref.trafo[key] * case.trafo_z0)
        for mode in ("min", "max"):
            assert net.ext_grid.at[0, f"x0x_{mode}"] == pytest.approx(case.grid_z0)
            assert net.ext_grid.at[0, f"r0x0_{mode}"] == 3.0
        for key in ["r_ohm_per_km", "x_ohm_per_km", "c0_nf_per_km"]:
            np.testing.assert_array_equal(net.line[key], ref.line[key])
        np.testing.assert_array_equal(net.trafo.vk_percent, ref.trafo.vk_percent)


def test_ratings_and_refinement(cfg):
    ratings = pv_ratings(cfg)
    assert len(ratings) == 31 and ratings == sorted(set(ratings))
    assert set(cfg["pv"]["cases_mva"]).issubset(ratings)
    assert pv_ratings(cfg, interval=(5, 5.25)) == [5, 5.05, 5.1, 5.15, 5.2, 5.25]
    with pytest.raises(ValueError):
        pv_ratings(cfg, interval=(7.5, 7.75))


@pytest.mark.parametrize(
    "change",
    [
        {"pv_mva": -1},
        {"pv_mva": np.nan},
        {"pv_mva": 7.51},
        {"strength": 0},
        {"load_factor": 2},
        {"line_z0": 0},
    ],
)
def test_bad_case(template, cfg, change):
    with pytest.raises(ValueError):
        build(template, cfg, replace(BASE, **change))


@pytest.mark.parametrize(
    "element,idx,key,value",
    [
        ("switch", 265, "closed", False),
        ("ext_grid", 0, "x0x_min", np.nan),
        ("trafo", 10, "vkr0_percent", 9.0),
        ("line", 60, "r0_ohm_per_km", 0.0),
        ("load", 0, "q_mvar", np.nan),
        ("sgen", 0, "k", np.inf),
    ],
)
def test_bad_inputs(template, cfg, element, idx, key, value):
    net = build(template, cfg, BASE)
    if element == "load":
        idx = net.load.index[0]
    net[element].at[idx, key] = value
    with pytest.raises(ValueError):
        validate(net, cfg)
