from copy import deepcopy

import numpy as np
import pytest

from kurzschluss.model import Case, build
from kurzschluss.operation import check_operation
from kurzschluss.scenarios import operating_cases


def test_operating_sweep(template, cfg):
    rows = []
    for case in operating_cases(cfg):
        net = build(template, cfg, case)
        summary = check_operation(net, cfg)
        assert not summary["violations"], (case, summary)
        for tr in net.trafo.itertuples():
            shift = (
                net.res_bus.at[tr.hv_bus, "va_degree"]
                - net.res_bus.at[tr.lv_bus, "va_degree"]
            )
            assert 149 < shift < 154
        balance = (
            net.res_ext_grid.p_mw.sum()
            + net.res_sgen.p_mw.sum()
            - net.res_load.p_mw.sum()
        )
        losses = net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum()
        assert balance == pytest.approx(losses, abs=1e-6)
        assert losses > 0
        rows.append(summary)
    assert len(rows) == 62
    for key in rows[0]:
        if key != "violations":
            values = [row[key] for row in rows]
            print(key, np.min(values), np.max(values))


def test_violation_is_reported(template, cfg):
    limits = deepcopy(cfg)
    limits["operation"]["loading_limit_percent"] = 5
    net = build(template, cfg, Case(0.0, 0.6))
    assert set(check_operation(net, limits)["violations"]) == {"line", "trafo"}
