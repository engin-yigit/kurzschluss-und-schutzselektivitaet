"""Shared publication data and consistency checks, without solver imports."""

from pathlib import Path
import tomllib

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
AUTHOR = "Engin Yiğit"
DATE = "13.12.2026"
STEM = "Kurzschluss_und_Schutzselektivitaet"
SHORT = f"{STEM}_Kurzfassung_DE.pdf"
LONG = f"{STEM}_Bericht_DE.pdf"


def de(value, digits=0):
    return f"{value:,.{digits}f}".translate(str.maketrans(",.", ".,"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(name, folder="tables"):
    return pd.read_csv(OUT / folder / (name + ".csv"))


class Study:
    """Summarize only the calculated cases. Reject stale conclusions on changed data."""

    def __init__(self):
        with (ROOT / "config/study.toml").open("rb") as stream:
            self.cfg = tomllib.load(stream)
        self.rules = self.cfg["protection"]
        self.pv = self.cfg["pv"]["base_mva"]
        self.limit = 1000 * self.rules["reserve_s"]
        self.fault = read("kurzschluss", "data")
        self.cases = read("schutzfaelle")
        self.scan = read("schutzscan", "data")
        self.decision = read("grenzleistung")
        self.duty = read("betriebsmittel")
        self.loads = read("betrieb", "data")
        self.extra = read("zusatz_schutzscan", "data")
        self.operating = read("zusatz_betrieb", "data")
        self.events = read("zusatz_grenzen")
        self.voltages = self.cfg["sensitivity"]["source_voltages_pu"]
        self.extreme = read("extremwerte")
        self.hand = read("handrechnung").set_index("mode")
        self.powers = np.sort(self.scan.pv_mva.unique())
        self.top = self.powers[-1]
        self.gaps = self.cases.loc[
            self.cases.groupby("option").gap_s.idxmin()
        ].set_index("option")
        self.worst = self.scan.groupby("profile").min_gap_s.min() * 1000
        self.nominal = self.scan.query(
            "strength==1 and grid_z0==1 and line_z0==1 and trafo_z0==1"
        )
        self.z = self.fault.query(
            "bus==190 and strength==1 and pv_mva==@self.pv and fault=='1ph' and mode=='min'"
        )
        self.lv_z = (
            self.fault.query(
                "bus==14 and strength==1 and pv_mva==@self.pv and fault=='1ph' and mode=='max' and grid_z0==1 and line_z0==1"
            )
            .set_index("trafo_z0")
            .ikss_ka
        )
        self.split = (
            self.fault.query(
                "bus==190 and strength==1 and fault=='3ph' and mode=='max'"
            )
            .set_index("pv_mva")
            .sort_index()
        )
        self.earth = self.fault.query(
            "bus==190 and strength==1 and pv_mva==@self.pv and fault=='1ph' "
            "and mode=='max' and grid_z0==1 and line_z0==1 and trafo_z0==1"
        ).squeeze()
        self.end_gap = (
            1000
            * self.nominal.query(
                "profile=='existing' and pv_mva==@self.top"
            ).min_gap_s.min()
        )
        self.validate()

    def crossing(self, voltage, criterion):
        return self.events.query(
            "source_pu==@voltage and load==0.1 and criterion==@criterion"
        ).iloc[0]

    def interval(self, voltage, criterion):
        r = self.crossing(voltage, criterion)
        return f"{de(r.previous_mva, 2)} → {de(r.pv_mva, 2)}"

    def starts(self, voltage):
        return self.operating.query("source_pu==@voltage and pickup_265").sort_values(
            "pv_mva"
        )

    @property
    def initial_current(self):
        return self.operating.query(
            "source_pu==1 and load==0.6 and pv_mva==0"
        ).i_270_a.item()

    def validate_extra(self):
        grid = np.arange(65) / 4
        op = self.operating
        require(
            self.voltages == [1, 1.02]
            and self.cfg["sensitivity"]["max_mva"] == 16
            and self.cfg["sensitivity"]["step_mva"] == 0.25
            and len(op) == 260
            and not op.duplicated(["source_pu", "load", "pv_mva"]).any()
            and op.source_pu.isin(self.voltages).all()
            and op.load.isin([0.1, 0.6]).all()
            and op.pv_mva.isin(grid).all(),
            "Review supplementary operating grid",
        )
        keys = [
            "strength",
            "grid_z0",
            "line_z0",
            "trafo_z0",
            "mode",
            "fault",
            "profile",
        ]
        scenarios = self.scan.loc[self.scan.pv_mva == 0, keys]
        expected = scenarios.merge(pd.DataFrame({"pv_mva": grid}), how="cross")
        require(
            len(self.extra) == 7800
            and len(expected.merge(self.extra, validate="one_to_one")) == 7800
            and self.extra.failures.eq(0).all()
            and read("zusatz_wechsel").empty,
            "Review supplementary fault scan",
        )
        worst = self.extra.loc[
            self.extra.groupby("profile").min_gap_s.idxmin()
        ].set_index("profile")
        require(
            worst.graded_bus.eq(32).all()
            and worst.fault.eq("1ph").all()
            and worst["mode"].eq("max").all()
            and np.allclose(worst.min_gap_s * 1000, self.worst),
            "Review supplementary grading",
        )
        events = self.events
        require(
            len(events) == 48
            and not events.duplicated(["source_pu", "load", "criterion"]).any()
            and events.event.value_counts().to_dict()
            == {"no_violation": 39, "violation": 8, "initial_violation": 1},
            "Review supplementary transitions",
        )
        for u in self.voltages:
            low = (
                op.query("load==0.1 and source_pu==@u").set_index("pv_mva").sort_index()
            )
            for name, col, limit in [
                ("mv_max", "mv_max_pu", 1.05),
                ("line", "line_max_percent", 100),
                ("load_265", "i_265_a", 280),
                ("pickup_265", "i_265_a", 350),
            ]:
                row = self.crossing(u, name)
                require(
                    row.event == "violation"
                    and row.limit == limit
                    and row.quantity == col
                    and row.previous_mva == row.pv_mva - 0.25
                    and (low[col].gt(limit) == (low.index >= row.pv_mva)).all()
                    and np.allclose(
                        low.loc[[row.previous_mva, row.pv_mva], col],
                        [row.previous_value, row.value],
                    ),
                    "Review operating boundary",
                )
            require(
                low.loc[self.crossing(u, "mv_max").pv_mva, "mv_max_bus"] == 34
                and low.loc[self.crossing(u, "line").pv_mva, "line_max_id"] == 59
                and self.crossing(u, "load_265").pv_mva == 11.75
                and (self.crossing(u, "mv_max").pv_mva < 11.75) == (u == 1.02),
                "Review order of operating limits",
            )
        starts = op[op.pickup_265]
        require(
            op.pickup_265.equals(op.i_265_a.gt(350))
            and starts.load.eq(0.1).all()
            and starts.p_265_mw.lt(0).all()
            and starts.line_max_id.eq(59).all()
            and starts.line_max_percent.gt(100).all()
            and starts.trip_265_s.gt(0).all()
            and np.allclose(
                starts.clear_265_s, starts.trip_265_s + self.rules["breaker_s"]
            ),
            "Review Q265 pickup",
        )
        high = op.query("load==0.6 and source_pu==1")
        initial = events.query("event=='initial_violation'").iloc[0]
        require(
            initial.criterion == "load_270"
            and initial.pv_mva == 0
            and initial.load == 0.6
            and initial.source_pu == 1
            and high.i_270_a.gt(240).all()
            and high.i_270_a.le(300).all()
            and op.query("load==0.6 and source_pu==1.02").violations.eq("ok").all(),
            "Review Q270 initial condition",
        )

    def gap(self, option):
        return de(1000 * self.gaps.at[option, "gap_s"])

    def strength_rows(self):
        for factor, group in self.decision.query("profile=='existing'").groupby(
            "strength"
        ):
            base = group.query("grid_z0==1 and line_z0==1 and trafo_z0==1").iloc[0]
            grid = self.cfg["grid"]
            yield (
                de(grid["min_mva"] * factor) + " / " + de(grid["max_mva"] * factor),
                de(1000 * base.min_gap_s),
                de(1000 * group.min_gap_s.min()),
            )

    def zero_rows(self):
        gaps = self.scan.query(
            "strength==1 and profile=='existing' and mode=='max' and fault=='1ph' and pv_mva==@self.pv"
        )
        for name, factors in [
            ("Netz", (1, 0, 0)),
            ("Leitungen", (0, 1, 0)),
            ("Transformatoren", (0, 0, 1)),
            ("Gemeinsam", (1, 1, 1)),
        ]:
            values = []
            for f in self.cfg["zero"]["factors"][::2]:
                a, b, c = [f if change else 1 for change in factors]
                selection = "grid_z0==@a and line_z0==@b and trafo_z0==@c"
                current = self.z.query(selection).ikss_ka.item()
                gap = gaps.query(selection).min_gap_s.item()
                values.extend([de(current, 3), de(1000 * gap)])
            yield (name, *values)

    def duty_max(self, item, metric, fault="3ph"):
        part = self.duty.query("item==@item and metric==@metric and fault==@fault")
        return part.loc[part.maximum.idxmax()]

    def validate(self):
        self.validate_extra()
        # The narrative and schematic describe this particular study, not arbitrary networks.
        require(
            self.pv == 5
            and self.top == 7.5
            and len(self.powers) == 151
            and self.limit == 200,
            "Review study scope",
        )
        require(
            len(self.fault) == 17040
            and len(self.cases) == 816
            and len(self.scan) == 18120,
            "Incomplete fault or protection data",
        )
        require(
            self.cases.bus.nunique() == 68
            and self.cases.loc[self.cases.primary == 322, "bus"].nunique() == 19,
            "Protection zones changed",
        )
        require(
            self.gaps.bus.eq(32).all()
            and self.gaps.fault.eq("1ph").all()
            and self.gaps["mode"].eq("max").all(),
            "Review limiting fault",
        )
        require(
            self.scan.failures.eq(0).all()
            and not self.cases[
                [
                    "no_trip",
                    "slow",
                    "backup_missing",
                    "backup_slow",
                    "grading",
                    "unwanted",
                ]
            ]
            .any()
            .any()
            and self.scan.min_gap_s.ge(self.limit / 1000).all(),
            "Review protection failures",
        )
        paired = self.cases.query("primary==322")
        np.testing.assert_allclose(
            paired.gap_s, paired.trip_265_s - paired.clear_s, atol=1e-9
        )
        np.testing.assert_allclose(
            paired.clear_s, paired.trip_322_s + self.rules["breaker_s"], atol=1e-9
        )
        np.testing.assert_allclose(self.powers, np.linspace(0, self.top, 151))
        require(
            len(self.loads) == 302 and self.loads.violations.eq("ok").all(),
            "Review operating limits",
        )
        require(
            len(self.duty) == 528
            and self.duty.within.all()
            and self.duty.ratio.le(1).all(),
            "Review equipment limits",
        )
        require(
            len(self.decision) == 54
            and self.decision.checked.eq(len(self.powers)).all()
            and self.decision.first_failed_mva.isna().all()
            and self.decision.largest_passing_mva.eq(self.top).all()
            and read("wechsel").empty,
            "Review PV boundary",
        )
        require(
            self.hand.error_pct.max() < self.cfg["fault"]["comparison_limit_percent"],
            "Hand check failed",
        )
        require(
            self.hand.error_pct.max() < 1e-6
            and self.fault.ik_error_pct.abs().max() < 1e-6,
            "Review published error bound",
        )
        require(
            self.decision.gap_bus.eq(32).all()
            and self.decision.gap_fault.eq("1ph").all()
            and self.decision.gap_mode.eq("max").all(),
            "Review scan minima",
        )
        require(
            self.gaps.index.tolist() == list("ABC")
            and self.worst.adapted > self.worst.existing,
            "Review options",
        )
        require(
            self.scan.groupby(["profile", "pv_mva"])
            .min_gap_s.min()
            .groupby("profile")
            .std()
            .lt(1e-8)
            .all(),
            "Review flat minimum",
        )
        require(
            self.rules["curve_limit"] == 20
            and self.rules["breaker_s"] == 0.08
            and self.rules["relays"]["322"]["adapted_tms"] == 0.05,
            "Review settings",
        )
        require(
            self.split.loc[0, "initial_fault_ka"]
            < self.split.loc[self.pv, "initial_fault_ka"]
            and self.split.loc[0, "initial_265_imax_ka"]
            > self.split.loc[self.pv, "initial_265_imax_ka"],
            "Review current split",
        )
        require(
            np.allclose(
                self.worst,
                self.decision.groupby("profile")
                .min_gap_s.min()
                .reindex(self.worst.index)
                * 1000,
            ),
            "Inconsistent worst margin",
        )
        require(
            self.fault.query("fault=='1ph'")[["ip_ka", "ith_ka"]].isna().all().all(),
            "Review single-phase limitations",
        )
        keys = ["mode", "fault", "bus", "pv_mva"]
        base = self.fault.query(
            "strength==1 and grid_z0==1 and line_z0==1 and trafo_z0==1"
        )
        rows = self.cases.astype({"pv_mva": float}).merge(
            base, on=keys, validate="many_to_one", suffixes=("_relay", "_fault")
        )
        require(len(rows) == len(self.cases), "Missing matching fault")
        for key in self.cases.columns:
            if key.endswith("_ka"):
                np.testing.assert_allclose(
                    rows[key + "_relay"], rows[key + "_fault"], atol=1e-10
                )
