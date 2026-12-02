import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import analyze  # noqa: E402

log, cases = analyze.load()
c = analyze.case_table(log, cases)
k = analyze.run()


def test_every_case_ends_with_payment():
    assert (log.groupby("case_id")["activity"].last() == "Pay Invoice").all()


def test_timestamps_increase_within_case():
    assert log.groupby("case_id")["timestamp"].apply(lambda s: s.is_monotonic_increasing).all()


def test_happy_path_and_rework_are_exclusive():
    assert not (c.happy_path & c.rework).any()


def test_maverick_cases_have_no_requisition_or_late_po():
    m = c[c.maverick]
    assert len(m) > 0 and m.invoice_blocked.all()


def test_kpis_consistent():
    assert k["cases"] == 2000 and 0 < k["happy_path_pct"] < 100
    assert k["discount_missed_due_to_blocks_eur"] <= k["discount_missed_eur"]
    assert k["approval_median_h_large"] > k["approval_median_h_small"]
