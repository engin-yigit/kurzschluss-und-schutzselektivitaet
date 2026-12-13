"""Independent sequence network. kV, kA and ohms, referred to the MV side.

No pandapower solver, internal matrices or result tables are used here.
All faults are metallic. Only the two terminal Dyn5 transformers are supported.
"""

from dataclasses import dataclass

import networkx as nx
import numpy as np


def line_impedance(row, mode, alpha, zero=False):
    r, x = (
        (row.r0_ohm_per_km, row.x0_ohm_per_km)
        if zero
        else (row.r_ohm_per_km, row.x_ohm_per_km)
    )
    heat = 1 + alpha * (row.endtemp_degree - 20) if mode == "min" else 1
    return row.length_km * complex(r * heat, x) / row.parallel


def _transformer(tr, cmax, include_magnetizing):
    """Series impedance and grounded LV driving impedance on the MV base."""

    def leakage(vk, vkr):
        return complex(vkr, np.sqrt(vk**2 - vkr**2)) / 100

    z = leakage(tr.vk_percent, tr.vkr_percent)
    correction = 0.95 * cmax / (1 + 0.6 * z.imag)
    base = tr.vn_hv_kv**2 / tr.sn_mva
    z0 = base * leakage(tr.vk0_percent, tr.vkr0_percent)
    if not include_magnetizing:
        return z * base * correction, z0 * correction
    magnet = abs(z0) * tr.mag0_percent * np.exp(1j * np.arctan2(1, tr.mag0_rx))
    hv = correction * z0 * tr.si0_hv_partial
    lv = correction * z0 * (1 - tr.si0_hv_partial)
    return z * base * correction, lv + hv * magnet / (hv + magnet)


@dataclass
class Solution:
    fault_ka: np.ndarray
    phase_ka: dict
    residual_ka: dict
    balance_ka: np.ndarray


class Sequences:
    """Columns are fault locations, rows are buses or incoming tree edges."""

    def __init__(self, net, cfg, mode, *, include_magnetizing=False):
        if mode not in ("min", "max"):
            raise ValueError("Expected min or max")
        self.mode = mode
        self.buses = net.bus.index
        idx = self.buses.get_loc
        root = cfg["network"]["source_bus"]
        self.pv = idx(cfg["pv"]["bus"])
        self.voltage = net.bus.at[root, "vn_kv"]
        self.scale = self.voltage / net.bus.vn_kv.to_numpy()
        fault = cfg["fault"]
        cm, cl = fault["voltage_factors_" + mode]
        self.emf = np.where(self.scale == 1, cm, cl) * self.voltage / np.sqrt(3)
        ext = net.ext_grid.iloc[0]
        rx = ext["rx_" + mode]
        zq = cm * self.voltage**2 / ext[f"s_sc_{mode}_mva"]
        zq *= complex(rx, 1) / np.hypot(rx, 1)
        zq0 = zq.imag * ext["x0x_" + mode] * complex(ext["r0x0_" + mode], 1)

        n = len(self.buses)
        self.eye = np.eye(n)
        self.incidence = np.eye(n)
        self.paths = np.eye(n)
        z1 = np.zeros(n, complex)
        z1[idx(root)] = zq
        self.shunt = np.zeros(n, complex)
        self.shunt[idx(root)] = 1 / zq0
        self.charging = np.zeros(n, complex)
        self.phase_shift = np.zeros(n)
        self.series_y0 = np.zeros(n, complex)
        graph = nx.Graph()
        for row in net.line.itertuples():
            graph.add_edge(row.from_bus, row.to_bus, line=row)
        for tr in net.trafo.itertuples():
            graph.add_edge(tr.hv_bus, tr.lv_bus, trafo=tr)
        if not nx.is_tree(graph) or len(graph) != n or net.line.parallel.ne(1).any():
            raise ValueError("Expected a radial network without parallel circuits")

        line_ends = {}
        for up, down in nx.bfs_edges(graph, root):
            i, j = idx(up), idx(down)
            self.paths[:, j] += self.paths[:, i]
            self.incidence[i, j] = -1
            edge = graph[up][down]
            if "trafo" in edge:
                tr = edge["trafo"]
                if (
                    tr.vector_group != "Dyn"
                    or tr.lv_bus != down
                    or graph.degree(down) != 1
                ):
                    raise ValueError("Expected terminal grounded Dyn transformer")
                z1[j], grounded = _transformer(
                    tr, fault["voltage_factors_max"][1], include_magnetizing
                )
                self.shunt[j] = 1 / grounded
                self.phase_shift[j] = np.deg2rad(tr.shift_degree)
            else:
                line = edge["line"]
                line_ends[line.Index] = (i, j)
                alpha = fault["resistance_alpha_per_k"]
                z1[j] = line_impedance(line, mode, alpha)
                self.series_y0[j] = 1 / line_impedance(line, mode, alpha, True)
                half = 1j * np.pi * net.f_hz * line.length_km * line.c0_nf_per_km * 1e-9
                self.charging[j] = half
                self.shunt[[i, j]] += half

        self.breakers = {}
        for sw in net.switch[net.switch.type == "CB"].itertuples():
            i, j = line_ends[sw.element]
            if idx(sw.bus) != i:
                raise ValueError("Expected a breaker at the upstream end")
            self.breakers[sw.Index] = (i, j)

        self.z1 = (self.paths.T * z1) @ self.paths
        y0 = (self.incidence * self.series_y0) @ self.incidence.T + np.diag(self.shunt)
        self.z0 = np.linalg.solve(y0, self.eye)
        self.loop = 2 * self.z1.diagonal() + self.z0.diagonal()

    def injection(self, mva, k):
        return mva * k / (np.sqrt(3) * self.voltage)

    def equivalent(self, kind, injection):
        """Reproduce the 3.3.0 magnitude convention, not a phase current."""
        if kind not in ("3ph", "1ph"):
            raise ValueError("Unknown fault type")
        z = self.z1.diagonal()
        grid = self.emf / abs(z) if kind == "3ph" else 3 * self.emf / abs(self.loop)
        pv = abs(self.z1[:, self.pv] / z) * injection if self.mode == "max" else 0
        return (grid + pv) * self.scale

    def solve(self, kind, injection):
        """Positive-sequence PV injection. Currents point away from the source."""
        if kind not in ("3ph", "1ph"):
            raise ValueError("Unknown fault type")
        p = self.pv
        current = injection * np.exp(-1j * np.angle(self.z1[p, p]))
        voltage = self.emf + self.z1[:, p] * current
        earth = kind == "1ph"
        positive = voltage / (self.loop if earth else self.z1.diagonal())
        negative = (
            positive * np.exp(-2j * self.phase_shift)
            if earth
            else np.zeros_like(positive)
        )
        zero = positive if earth else np.zeros_like(positive)
        # Negative sequence crosses the Dyn unit with opposite phase shift.
        # Its zero sequence closes locally through the grounded LV neutral.
        i1 = self.paths * positive - self.paths[:, [p]] * current
        i2 = self.paths * negative
        u0 = -self.z0 * zero
        i0 = -self.series_y0[:, None] * (self.incidence.T @ u0)
        errors = [
            self.incidence @ i1 + self.eye[:, [p]] * current - self.eye * positive,
            self.incidence @ i2 - self.eye * negative,
            self.incidence @ i0 - self.shunt[:, None] * u0 - self.eye * zero,
        ]
        balance = np.maximum.reduce([abs(err).max(axis=0) for err in errors])
        phases, residual = {}, {}
        a = np.exp(2j * np.pi / 3)
        for breaker, (i, j) in self.breakers.items():
            local = i0[j] + self.charging[j] * u0[i]
            phases[breaker] = np.array(
                [
                    local + i1[j] + i2[j],
                    local + a**2 * i1[j] + a * i2[j],
                    local + a * i1[j] + a**2 * i2[j],
                ]
            )
            residual[breaker] = 3 * local
        return Solution(
            (3 if earth else 1) * abs(positive) * self.scale, phases, residual, balance
        )
