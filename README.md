# Process Mining Case Study – Purchase-to-Pay

[![tests](https://github.com/Moltazim-Data/Process-Mining-Purchase-to-Pay/actions/workflows/tests.yml/badge.svg)](https://github.com/Moltazim-Data/Process-Mining-Purchase-to-Pay/actions/workflows/tests.yml) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

> Practice project: finding out **how a purchasing process really runs** from the event log of an ERP system – variants, bottlenecks, rework, maverick buying and lost cash discounts – and turning it into concrete improvements. Done in Python (pandas + Graphviz), the same method that tools like Celonis or Power Automate Process Mining use.

Fictional Austrian manufacturing SME · 2,000 purchase orders in 2025 · 14,158 events · synthetic data with realistic, planted problems.

![Process map](reports/figures/process_map.png)

## Key results
| KPI | Value |
|---|---|
| Process variants | 23 |
| Happy path | **60.6 %** of cases |
| Median throughput | 20.8 days (P90 29.9) |
| Invoices blocked (3-way match failed) | **24.1 %** – 3 suppliers at 38–41 % |
| Maverick buying | 7.8 % (Services: 16.3 %) |
| Approval time > €10k vs. ≤ €10k | 72 h vs. 26 h (August: 91 h) |
| Cash discount lost (assumption 2 % / 14 days) | **€41,622 – 72 % of it on blocked invoices** |

**Recommendations:** price agreements with the 3 suppliers · tolerance rule + automated block worklist (Power Automate) · deputy approvers in August · framework contracts for services · monthly process KPI report in Power BI.
Full case study: [`reports/Case_Study.md`](reports/Case_Study.md)

## Contents
| Folder | Content |
|---|---|
| `src/generate_log.py` | synthetic P2P event log (case, activity, timestamp, resource) + case attributes |
| `src/analyze.py` | variants, conformance, directly-follows graph with waiting times, bottlenecks, rework, maverick buying, approval times, cash discount, root causes by supplier/amount/month |
| `data/` | `event_log.csv`, `cases.csv`, `case_table.csv` (one row per case, ready for Power BI) |
| `reports/` | case study, KPI file, process map and charts |
| `powerbi/POWERBI.md` | DAX measures and report pages |
| `tests/` | 5 pytest checks (log consistency, KPI logic) |

## Quick start
```bash
pip install -r requirements.txt      # plus Graphviz for the process map
python src/generate_log.py
python src/analyze.py
pytest -q
```

**Tech:** Python · pandas · Graphviz · matplotlib · pytest · Power BI (DAX)

## License
MIT – see [LICENSE](LICENSE). Sample data only.

---

### 🇩🇪 Kurzfassung
Übungsprojekt Process Mining: Aus dem Ereignisprotokoll eines Einkaufsprozesses (Bestellanforderung bis Zahlung, 2.000 Bestellungen) werden Prozessvarianten, Engpässe, Nacharbeit, Maverick Buying und entgangene Skonti ermittelt. Ergebnis: 24 % der Rechnungen werden gesperrt (drei Lieferanten mit ~40 %), dadurch gehen rund 30.000 € Skonto verloren. Mit konkreten Maßnahmen (Preisvereinbarungen, Toleranzregel, automatisierte Sperrliste, Vertretungsregel bei Freigaben). Synthetische Daten.

**Author:** Abdelhamid Moltazim · Vienna
