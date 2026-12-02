"""Synthetic Purchase-to-Pay event log (fictional Austrian manufacturing SME, 2025).

The generator plants realistic process problems (maverick buying, approval rework, price changes,
invoice blocks, partial deliveries, slow approvals for large orders and in August).
The analysis in src/analyze.py has to find and quantify them from the event log alone.
"""
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
rng = np.random.default_rng(42)
N = 2000
DEPTS = ["Production", "Maintenance", "IT", "Marketing", "Logistics"]
CATS = {"Raw material": (2000, 25000), "Spare parts": (200, 4000), "IT hardware": (500, 15000),
        "Services": (1000, 30000), "Office": (50, 800)}
SUPPLIERS = [f"S{i:02d}" for i in range(1, 26)]
BAD_SUPPLIERS = {"S07", "S13", "S21"}          # frequent price differences on invoices
H = lambda h: pd.Timedelta(hours=float(h))


def work(ts):
    """Move a timestamp into working hours (Mon–Fri 8–17)."""
    while ts.weekday() >= 5:
        ts = (ts + pd.Timedelta(days=1)).replace(hour=8, minute=0)
    if ts.hour < 8:
        ts = ts.replace(hour=8)
    if ts.hour >= 17:
        ts = (ts + pd.Timedelta(days=1)).replace(hour=8 + int(rng.integers(0, 3)))
        return work(ts)
    return ts


cases, events = [], []
for i in range(N):
    cid = f"PO{i + 1:05d}"
    cat = rng.choice(list(CATS), p=[0.3, 0.25, 0.15, 0.15, 0.15])
    amount = round(float(rng.uniform(*CATS[cat])), 2)
    dept = rng.choice(DEPTS)
    sup = rng.choice(SUPPLIERS)
    start = work(pd.Timestamp("2025-01-02 08:00") + pd.Timedelta(minutes=int(rng.integers(0, 355 * 24 * 60))))
    maverick = rng.random() < (0.15 if cat == "Services" else 0.06)
    t, ev = start, []

    def add(act, wait_h, res):
        global t
        t = work(t + H(wait_h))
        ev.append((cid, act, t, res))

    if not maverick:
        ev.append((cid, "Create Purchase Requisition", t, f"{dept} user"))
        approval_wait = rng.gamma(2, 10) * (3.0 if amount > 10000 else 1.0) * (2.5 if t.month == 8 else 1.0)
        if rng.random() < 0.12:                           # rejected once -> rework
            add("Reject Purchase Requisition", approval_wait, "Head of " + dept)
            add("Change Purchase Requisition", rng.gamma(2, 6), f"{dept} user")
            add("Approve Purchase Requisition", rng.gamma(2, 8), "Head of " + dept)
        else:
            add("Approve Purchase Requisition", approval_wait, "Head of " + dept)
        if amount > 10000:
            add("Approve Purchase Requisition (CFO)", rng.gamma(2, 20), "CFO")
        add("Create Purchase Order", rng.gamma(2, 6), "Purchasing")
    price_change = rng.random() < (0.35 if sup in BAD_SUPPLIERS else 0.10)
    if maverick:                                           # order placed directly, PO created afterwards
        add("Receive Goods", rng.gamma(3, 40), "Warehouse")
        add("Receive Invoice", rng.gamma(2, 24), "Accounts payable")
        add("Create Purchase Order", rng.gamma(2, 30), "Purchasing")
    else:
        if price_change:
            add("Change Purchase Order Price", rng.gamma(2, 12), "Purchasing")
        add("Receive Goods", rng.gamma(3, 40), "Warehouse")
        if rng.random() < 0.10:
            add("Receive Goods", rng.gamma(3, 30), "Warehouse")   # partial delivery
        add("Receive Invoice", rng.gamma(2, 24), "Accounts payable")
    blocked = price_change or maverick or rng.random() < 0.05
    if blocked:
        add("Block Invoice (3-way match failed)", rng.gamma(1, 1), "System")
        add("Clear Invoice Block", rng.gamma(2, 60), "Accounts payable")
    pay_wait = rng.gamma(4, 40) if not blocked else rng.gamma(3, 50)
    add("Pay Invoice", pay_wait, "Treasury")
    events += ev
    cases.append({"case_id": cid, "department": dept, "category": cat, "supplier": sup, "amount_eur": amount})

log = pd.DataFrame(events, columns=["case_id", "activity", "timestamp", "resource"])
log["timestamp"] = log["timestamp"].dt.floor("min")
log = log.sort_values(["case_id", "timestamp"], kind="stable")
(ROOT / "data").mkdir(exist_ok=True)
log.to_csv(ROOT / "data" / "event_log.csv", index=False)
pd.DataFrame(cases).to_csv(ROOT / "data" / "cases.csv", index=False)
print(f"{len(log):,} events, {log.case_id.nunique():,} cases, {log.activity.nunique()} activities")
