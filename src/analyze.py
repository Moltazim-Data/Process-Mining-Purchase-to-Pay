"""Process mining analysis of the Purchase-to-Pay event log (pandas only, no proprietary tool).

Steps: variants & conformance -> throughput -> process map (directly-follows graph) with waiting times
-> bottlenecks -> rework & maverick buying -> payment and cash discount -> root causes -> recommendations.
Run:  python src/analyze.py
"""
import json
import pathlib
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIG = ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
HAPPY = ["Create Purchase Requisition", "Approve Purchase Requisition", "Create Purchase Order",
         "Receive Goods", "Receive Invoice", "Pay Invoice"]
REWORK = {"Reject Purchase Requisition", "Change Purchase Requisition", "Change Purchase Order Price",
          "Block Invoice (3-way match failed)", "Clear Invoice Block"}
DISCOUNT_RATE, DISCOUNT_DAYS = 0.02, 14      # assumption: 2 % cash discount if paid within 14 days


def load():
    log = pd.read_csv(ROOT / "data" / "event_log.csv", parse_dates=["timestamp"])
    cases = pd.read_csv(ROOT / "data" / "cases.csv")
    log = log.sort_values(["case_id", "timestamp"], kind="stable")
    return log, cases


def case_table(log, cases):
    g = log.groupby("case_id")
    c = cases.set_index("case_id").copy()
    c["variant"] = g["activity"].agg(" → ".join)
    c["start"], c["end"] = g["timestamp"].min(), g["timestamp"].max()
    c["throughput_days"] = (c["end"] - c["start"]).dt.total_seconds() / 86400
    acts = g["activity"].agg(list)
    c["happy_path"] = acts.map(lambda a: a == HAPPY or a == HAPPY[:2] + ["Approve Purchase Requisition (CFO)"] + HAPPY[2:])
    c["rework"] = acts.map(lambda a: bool(REWORK & set(a)))
    c["invoice_blocked"] = acts.map(lambda a: "Block Invoice (3-way match failed)" in a)
    c["price_changed"] = acts.map(lambda a: "Change Purchase Order Price" in a)
    c["approval_rejected"] = acts.map(lambda a: "Reject Purchase Requisition" in a)
    c["partial_delivery"] = acts.map(lambda a: a.count("Receive Goods") > 1)
    c["maverick"] = acts.map(lambda a: "Create Purchase Requisition" not in a
                             or a.index("Create Purchase Order") > a.index("Receive Invoice"))
    ts = lambda act: log[log.activity == act].groupby("case_id")["timestamp"].first()
    c["invoice_to_pay_days"] = (ts("Pay Invoice") - ts("Receive Invoice")).dt.total_seconds() / 86400
    pr, appr = ts("Create Purchase Requisition"), ts("Approve Purchase Requisition")
    c["approval_hours"] = (appr - pr).dt.total_seconds() / 3600
    c["discount_missed_eur"] = (c["invoice_to_pay_days"] > DISCOUNT_DAYS) * c["amount_eur"] * DISCOUNT_RATE
    return c


def transitions(log):
    l = log.copy()
    l["next_activity"] = l.groupby("case_id")["activity"].shift(-1)
    l["wait_h"] = (l.groupby("case_id")["timestamp"].shift(-1) - l["timestamp"]).dt.total_seconds() / 3600
    t = l.dropna(subset=["next_activity"]).groupby(["activity", "next_activity"]).agg(
        cases=("case_id", "nunique"), median_wait_h=("wait_h", "median"), total_wait_h=("wait_h", "sum")).reset_index()
    return t.sort_values("total_wait_h", ascending=False)


def process_map(log, t, path):
    """Directly-follows graph: arrow width = frequency, red = slow (median wait > 5 days)."""
    starts = log.groupby("case_id")["activity"].first().value_counts()
    ends = log.groupby("case_id")["activity"].last().value_counts()
    freq = log["activity"].value_counts()
    t = t[t["cases"] >= 20]
    lines = ['digraph P2P { rankdir=TB; node [shape=box, style="rounded,filled", fillcolor="#EEF2F8", fontname="Helvetica", fontsize=11];',
             'edge [fontname="Helvetica", fontsize=9]; start [shape=circle, label="", fillcolor="#2E8B57", width=0.3];',
             'end [shape=doublecircle, label="", fillcolor="#333333", width=0.25];']
    for a, n in freq.items():
        fill = "#FBE3E3" if a in REWORK else "#EEF2F8"
        lines.append(f'"{a}" [label="{a}\\n{n:,}", fillcolor="{fill}"];')
    for a, n in starts.items():
        lines.append(f'start -> "{a}" [label="{n:,}", color="#2E8B57"];')
    for a, n in ends.items():
        lines.append(f'"{a}" -> end [label="{n:,}", color="#333333"];')
    mx = t["cases"].max()
    for _, r in t.iterrows():
        slow = r.median_wait_h > 120
        lines.append(f'"{r.activity}" -> "{r.next_activity}" [label="{int(r.cases):,} | {r.median_wait_h / 24:.1f} d", '
                     f'penwidth={1 + 5 * r.cases / mx:.1f}, color="{"#D9534F" if slow else "#5B7DB1"}"];')
    lines.append("}")
    dot = path.with_suffix(".dot")
    dot.write_text("\n".join(lines), encoding="utf-8")
    subprocess.run(["dot", "-Tpng", "-Gdpi=110", str(dot), "-o", str(path)], check=True)


def charts(c, t):
    v = c["variant"].value_counts().head(8)[::-1]
    short = {"Create Purchase Requisition": "PR", "Approve Purchase Requisition": "Appr", "Approve Purchase Requisition (CFO)": "CFO",
             "Reject Purchase Requisition": "Reject", "Change Purchase Requisition": "ChgPR", "Create Purchase Order": "PO",
             "Change Purchase Order Price": "ChgPrice", "Receive Goods": "GR", "Receive Invoice": "Inv",
             "Block Invoice (3-way match failed)": "Block", "Clear Invoice Block": "Clear", "Pay Invoice": "Pay"}
    labels = [" → ".join(short[a] for a in x.split(" → ")) for x in v.index]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.barh(labels, v.values / len(c) * 100, color="#2E6FBA")
    for y, val in enumerate(v.values): ax.text(val / len(c) * 100 + 0.3, y, f"{val / len(c) * 100:.1f} %", va="center", fontsize=8)
    ax.set_title("Top 8 process variants (share of cases)"); ax.tick_params(axis="y", labelsize=8)
    ax.spines[["top", "right"]].set_visible(False); plt.tight_layout(); plt.savefig(FIG / "variants.png", dpi=130); plt.close()

    b = t.head(6)[::-1]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.barh([f"{a} → {n}" for a, n in zip(b.activity, b.next_activity)], b.total_wait_h / 24, color="#D9534F")
    ax.set_title("Bottlenecks: total waiting time per step (days, all cases)"); ax.tick_params(axis="y", labelsize=8)
    ax.spines[["top", "right"]].set_visible(False); plt.tight_layout(); plt.savefig(FIG / "bottlenecks.png", dpi=130); plt.close()

    fig, ax = plt.subplots(figsize=(7, 3.6))
    for flag, lab, col in [(False, "no invoice block", "#2E6FBA"), (True, "invoice blocked", "#D9534F")]:
        ax.hist(c.loc[c.invoice_blocked == flag, "throughput_days"], bins=30, alpha=0.65, label=lab, color=col)
    ax.set_xlabel("throughput time (days)"); ax.set_title("Throughput time: blocked invoices take much longer"); ax.legend()
    ax.spines[["top", "right"]].set_visible(False); plt.tight_layout(); plt.savefig(FIG / "throughput.png", dpi=130); plt.close()


def run():
    log, cases = load()
    c = case_table(log, cases)
    t = transitions(log)
    process_map(log, t, FIG / "process_map.png")
    charts(c, t)
    pct = lambda s: round(float(s.mean()) * 100, 1)
    blocked_by_sup = c.groupby("supplier")["invoice_blocked"].mean().sort_values(ascending=False)
    appr = c.dropna(subset=["approval_hours"]).copy()
    appr["band"] = pd.cut(appr.amount_eur, [0, 10000, 1e9], labels=["≤ €10k", "> €10k"])
    appr["month"] = appr["start"].dt.month
    k = {
        "cases": len(c), "events": len(log), "activities": int(log.activity.nunique()), "variants": int(c.variant.nunique()),
        "happy_path_pct": pct(c.happy_path), "first_time_right_pct": pct(~c.rework),
        "median_throughput_days": round(c.throughput_days.median(), 1), "p90_throughput_days": round(c.throughput_days.quantile(.9), 1),
        "maverick_pct": pct(c.maverick), "maverick_pct_services": pct(c[c.category == "Services"].maverick),
        "invoice_block_pct": pct(c.invoice_blocked), "price_change_pct": pct(c.price_changed),
        "approval_reject_pct": pct(c.approval_rejected), "partial_delivery_pct": pct(c.partial_delivery),
        "median_throughput_blocked_days": round(c[c.invoice_blocked].throughput_days.median(), 1),
        "median_throughput_not_blocked_days": round(c[~c.invoice_blocked].throughput_days.median(), 1),
        "paid_within_discount_pct": pct(c.invoice_to_pay_days <= DISCOUNT_DAYS),
        "discount_missed_eur": round(c.discount_missed_eur.sum()),
        "discount_missed_due_to_blocks_eur": round(c[c.invoice_blocked].discount_missed_eur.sum()),
        "approval_median_h_small": round(appr[appr.band == "≤ €10k"].approval_hours.median(), 1),
        "approval_median_h_large": round(appr[appr.band == "> €10k"].approval_hours.median(), 1),
        "approval_median_h_august": round(appr[appr.month == 8].approval_hours.median(), 1),
        "approval_median_h_other_months": round(appr[appr.month != 8].approval_hours.median(), 1),
        "top_block_suppliers": {s: round(v * 100, 1) for s, v in blocked_by_sup.head(3).items()},
        "block_rate_other_suppliers_pct": round(blocked_by_sup.iloc[3:].mean() * 100, 1),
        "top_bottlenecks": [{"from": r.activity, "to": r.next_activity, "cases": int(r.cases),
                             "median_wait_days": round(r.median_wait_h / 24, 1), "total_wait_days": round(r.total_wait_h / 24)}
                            for r in t.head(5).itertuples()],
    }
    (ROOT / "reports" / "kpis.json").write_text(json.dumps(k, indent=2, ensure_ascii=False), encoding="utf-8")
    c.reset_index().to_csv(ROOT / "data" / "case_table.csv", index=False)
    return k


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
