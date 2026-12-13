"""Regression checks for the linkage between numerical data and publication."""

import pytest

from presentation import overview
from study_data import ROOT, Study, de
from verify_delivery import check_links, public_text


def test_overview_matches_results():
    study = Study()
    assert overview(study) == (ROOT / "README.md").read_text(encoding="utf-8")
    assert de(1000 * study.gaps.loc["B", "gap_s"]) != de(study.worst.existing)


def test_refuse_new_protection_failure():
    study = Study()
    study.scan.loc[0, "failures"] = 1
    with pytest.raises(ValueError, match="protection failures"):
        study.validate()


def test_refuse_inconsistent_time_margin():
    study = Study()
    study.cases.loc[study.cases.primary == 322, "gap_s"] += 0.08
    with pytest.raises(AssertionError):
        study.validate()


def test_reject_broken_link():
    with pytest.raises(ValueError, match="Broken local link"):
        check_links(ROOT / "README.md", "[missing](results/missing.csv)")


def test_refuse_shifted_threshold():
    study = Study()
    study.events.loc[study.events.criterion == "load_265", "previous_mva"] = 11
    with pytest.raises(ValueError, match="operating boundary"):
        study.validate()


def test_refuse_wrong_power_direction_at_pickup():
    study = Study()
    study.operating.loc[study.operating.pickup_265, "p_265_mw"] = 1
    with pytest.raises(ValueError, match="Q265 pickup"):
        study.validate()


def test_refuse_supplementary_failure():
    study = Study()
    study.extra.loc[study.extra.pv_mva == 16, "failures"] = 1
    with pytest.raises(ValueError, match="supplementary fault scan"):
        study.validate()


def test_reject_local_paths():
    with pytest.raises(ValueError, match="private information"):
        public_text("report", "/" + "home/" + "example/project")
