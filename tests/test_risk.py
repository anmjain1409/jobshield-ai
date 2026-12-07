from core.risk import risk_factors, risk_level

H = {"severity": "high"}
M = {"severity": "medium"}
L = {"severity": "low"}


def test_low_for_clean_genuine():
    assert risk_level(False, 0.02, []) == "Low"
    assert risk_level(False, 0.02, [L, L]) == "Low"      # low-severity notes never raise risk


def test_genuine_with_high_flag_is_medium():
    assert risk_level(False, 0.1, [H]) == "Medium"


def test_fake_levels():
    assert risk_level(True, 0.6, []) == "Medium"
    assert risk_level(True, 0.95, []) == "High"
    assert risk_level(True, 0.6, [H]) == "High"


def test_high_flag_contribution_is_capped():
    assert risk_level(False, 0.0, [H, H, H, H]) == "Medium"   # max 2 points


def test_factors_sum_matches_level():
    f = risk_factors(True, 0.9, [H, M])
    assert sum(p for _, p in f) == 2 + 1 + 1 + 1
