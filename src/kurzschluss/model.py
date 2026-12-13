"""Build the reduced Oberrhein network without running any solver."""

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import tomllib

import networkx as nx
import numpy as np
import pandapower as pp
from pandapower.toolbox import select_subnet
from pandapower.topology import create_nxgraph

ROOT = Path(__file__).resolve().parents[2]


def settings():
    with (ROOT / "config/study.toml").open("rb") as stream:
        return tomllib.load(stream)


@dataclass(frozen=True)
class Case:
    pv_mva: float
    load_factor: float
    strength: float = 1.0
    grid_z0: float = 1.0
    line_z0: float = 1.0
    trafo_z0: float = 1.0


def _source(info):
    path = Path(pp.__file__).parent / "networks" / info["file"]
    if (
        pp.__version__ != info["version"]
        or sha256(path.read_bytes()).hexdigest() != info["sha256"]
    ):
        raise ValueError("Unexpected pandapower version or Oberrhein input digest")
    return pp.from_json(str(path))


def reference(cfg):
    """Preserve original IDs. Reduce the network to the two closed feeders."""
    raw = _source(cfg["source"])
    spec = cfg["network"]
    root = spec["source_bus"]
    graph = create_nxgraph(raw, include_trafos=False, respect_switches=True)
    mv = nx.node_connected_component(graph, root)
    stations = raw.trafo.loc[raw.trafo.hv_bus.isin(mv)]
    retained = stations.loc[spec["transformers"]]
    lv = set(retained.lv_bus)
    if len(mv) != 69 or len(stations) != 57 or len(lv) != 2:
        raise ValueError("Unexpected source area")

    # Retain individual load IDs and sum electrically at the common MV bus.
    mapping = stations.drop(retained.index).set_index("lv_bus").hv_bus
    raw.load["original_bus"] = raw.load.bus
    raw.load["bus"] = raw.load.bus.map(mapping).fillna(raw.load.bus).astype("int64")
    net = select_subnet(raw, mv | lv)
    net.name = "Oberrhein – zwei Abgänge"
    net.bus = net.bus.sort_index()
    net.load = net.load.copy()
    net.trafo = net.trafo.copy()
    net.sgen = net.sgen.iloc[:0].copy()
    # Do not keep the open tie as a stub. This also removes its shunt.
    opened = net.switch.loc[~net.switch.closed & (net.switch.et == "l"), "element"]
    net.line = net.line.drop(opened.unique())
    if not net.switch.et.eq("l").all() or not net.ext_grid.empty:
        raise ValueError("Unexpected switch or source in the reduced network")
    net.switch = net.switch.loc[net.switch.element.isin(net.line.index)].copy()
    # A separate, closed study breaker in series with the original load switch.
    pp.create_switch(
        net,
        spec["section_bus"],
        spec["section_line"],
        et="l",
        type="CB",
        name="Abschnittsschutz (Annahme)",
        index=spec["section_breaker"],
    )
    net.trafo["tap_pos"] = net.trafo.tap_neutral
    net.trafo["tap_dependency_table"] = False
    net.trafo["power_station_unit"] = False
    groups = [
        net.std_types["trafo"][kind]["vector_group"] for kind in net.trafo.std_type
    ]
    if set(groups) != {"Dyn5"} or not net.trafo.shift_degree.eq(150).all():
        raise ValueError("Expected Dyn5 transformers")
    net.trafo["vector_group"] = "Dyn"  # clock number is encoded in shift_degree
    return net


def _check_case(case, cfg, source_pu):
    maximum = max(cfg["pv"]["cases_mva"])
    if source_pu is not None:
        if source_pu not in cfg["sensitivity"]["source_voltages_pu"]:
            raise ValueError("Unknown sensitivity voltage")
        maximum = cfg["sensitivity"]["max_mva"]
    if not 0 <= case.pv_mva <= maximum:
        raise ValueError("PV rating outside the study interval")
    if case.load_factor not in cfg["operation"]["load_factors"]:
        raise ValueError("Unknown load factor")
    if case.strength not in cfg["grid"]["strength_factors"]:
        raise ValueError("Unknown upstream strength")
    if any(
        v not in cfg["zero"]["factors"]
        for v in (case.grid_z0, case.line_z0, case.trafo_z0)
    ):
        raise ValueError("Unknown zero-sequence multiplier")


def build(template, cfg, case: Case, *, source_pu=None):
    """An explicit source setpoint selects the extended load-flow study."""
    _check_case(case, cfg, source_pu)
    net = deepcopy(template)
    net.load["scaling"] = case.load_factor
    g = cfg["grid"]
    params = {}
    for mode in ("min", "max"):
        params[f"s_sc_{mode}_mva"] = g[f"{mode}_mva"] * case.strength
        params[f"rx_{mode}"] = g["rx"]
        params[f"x0x_{mode}"] = g["x0x"] * case.grid_z0
        params[f"r0x0_{mode}"] = g["r0x0"]
    voltage = g["vm_pu"] if source_pu is None else source_pu
    pp.create_ext_grid(net, cfg["network"]["source_bus"], vm_pu=voltage, **params)

    line = net.line
    for kind, values in cfg["line"].items():
        mask = line.type == kind
        for key, unit in (("r", "ohm"), ("x", "ohm"), ("c", "nf")):
            ratio = values[f"{key}0_{key}1"]
            if key != "c":
                ratio *= case.line_z0
            line.loc[mask, f"{key}0_{unit}_per_km"] = (
                line.loc[mask, f"{key}_{unit}_per_km"] * ratio
            )
        line.loc[mask, "endtemp_degree"] = values["endtemp_degree"]

    t = cfg["transformer"]
    ratio = t["z0_z1"] * case.trafo_z0
    for key in ("vk", "vkr"):
        net.trafo[f"{key}0_percent"] = net.trafo[f"{key}_percent"] * ratio
    for key in ("mag0_percent", "mag0_rx", "si0_hv_partial"):
        net.trafo[key] = t[key]

    if case.pv_mva:
        pv = cfg["pv"]
        if not (
            0 < pv["reference_a"]
            and 0 < pv["sustained_a"] <= pv["initial_a"]
            and pv["initial_max_ms"] > 0
        ):
            raise ValueError("Invalid converter current model")
        pp.create_sgen(
            net,
            pv["bus"],
            name="PV-Park",
            p_mw=case.pv_mva,
            q_mvar=0.0,
            sn_mva=case.pv_mva,
            current_source=True,
            k=pv["initial_a"] / pv["reference_a"],
        )
    validate(net, cfg)
    return net


def validate(net, cfg):
    """Reject disconnected, non-radial or incomplete inputs before analysis."""
    spec = cfg["network"]
    graph = create_nxgraph(net, respect_switches=True)
    if (len(net.bus), len(net.line), len(net.trafo), len(net.load)) != (71, 68, 2, 61):
        raise ValueError("Unexpected network dimensions")
    if (
        set(graph) != set(net.bus.index)
        or not nx.is_tree(graph)
        or not net.switch.closed.all()
    ):
        raise ValueError("Expected a connected radial network with closed switches")
    if (
        net.ext_grid.bus.tolist() != [spec["source_bus"]]
        or not net.ext_grid.in_service.all()
    ):
        raise ValueError("Invalid equivalent source")
    if (
        not net.bus.vn_kv.isin([20.0, 0.4]).all()
        or not net.trafo.vector_group.eq("Dyn").all()
    ):
        raise ValueError("Unexpected voltage or transformer connection")
    if not (net.load.in_service.all() and np.isfinite(net.load.q_mvar).all()):
        raise ValueError("Invalid load data")
    if len(net.sgen) and (
        net.sgen.bus.tolist() != [cfg["pv"]["bus"]]
        or not net.sgen.current_source.all()
        or not net.sgen.in_service.all()
    ):
        raise ValueError("Unexpected generator")
    breakers = net.switch[net.switch.type == "CB"]
    if set(breakers.index) != {*spec["feeder_breakers"], spec["section_breaker"]}:
        raise ValueError("Unexpected protection locations")
    for row in breakers.itertuples():
        line = net.line.loc[row.element]
        if row.bus not in (line.from_bus, line.to_bus):
            raise ValueError("Breaker is not on its monitored line")
    for table, columns in (
        (
            net.ext_grid,
            ["vm_pu"]
            + [
                f"{key}_{mode}{suffix}"
                for mode in ("min", "max")
                for key, suffix in (
                    ("s_sc", "_mva"),
                    ("rx", ""),
                    ("x0x", ""),
                    ("r0x0", ""),
                )
            ],
        ),
        (
            net.line,
            [
                "r_ohm_per_km",
                "x_ohm_per_km",
                "c_nf_per_km",
                "length_km",
                "r0_ohm_per_km",
                "x0_ohm_per_km",
                "c0_nf_per_km",
                "endtemp_degree",
                "max_i_ka",
            ],
        ),
        (
            net.trafo,
            [
                "sn_mva",
                "vk_percent",
                "vkr_percent",
                "vk0_percent",
                "vkr0_percent",
                "mag0_percent",
            ],
        ),
        (net.load, ["p_mw", "scaling"]),
        (net.sgen, ["sn_mva", "p_mw", "k"] if len(net.sgen) else []),
    ):
        values = table[columns].to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values <= 0).any():
            raise ValueError(f"Missing or nonpositive inputs in {columns}")
    source = net.ext_grid.iloc[0]
    if source.s_sc_min_mva >= source.s_sc_max_mva:
        raise ValueError("Inconsistent source strengths")
    tr = net.trafo
    if not (
        (tr.vk0_percent > tr.vkr0_percent) & (tr.vk_percent > tr.vkr_percent)
    ).all():
        raise ValueError("Invalid transformer impedance")
    if not (
        tr.mag0_rx.ge(0) & tr.si0_hv_partial.between(0, 1, inclusive="neither")
    ).all():
        raise ValueError("Invalid zero-sequence transformer model")
