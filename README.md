# MuleTrace

> **Team HyperNode** · INCURSION 2027 · Track: Firewall Zero · Problem FZ-2 (MuleTrace India)
>
> *Alerts indicate potential risk for human review, not proof of wrongdoing.*

## Problem

Stolen money is rapidly moved through layers of **mule accounts** that receive funds and forward them within minutes. Individual banks typically see only isolated hops, making it hard to stop funds in time or distinguish mule-like pass-through networks from legitimate high-volume accounts such as busy shops, payroll employers, or landlords.

## Solution

**MuleTrace** is a free, offline Streamlit dashboard for bank analysts that combines two workflows:

- **Proactive detection (`Alerts`, `Account Review`, `Model Performance`):** Scores all accounts from behaviour and network structure using explainable rules + a `RandomForestClassifier` (blended 60% rules / 40% ML), generating plain-language top reasons for every flagged account.
- **Reactive tracing (`Trace a Complaint`):** Given a victim complaint transaction, runs a forward breadth-first trace (up to 5 hops / 72 hours / 40 accounts) and renders an interactive offline `pyvis` money-trail graph, shared-device links, transfer timeline, and analyst disposition controls (demo session state).

All data is **synthetic** (`Demo: synthetic data`). No external APIs, LLMs, paid services, or database servers are used.

## Architecture

```mermaid
flowchart LR
    A["data/ CSVs\n(accounts, transactions, devices)"] --> B["features.py\n(F01–F13)"]
    B --> C["rules.py\n(2-pass rule score + F14 neighbor_risk)"]
    C --> D["model.py\n(GroupKFold OOF threshold + RF)"]
    C --> E["explain.py\n(Top-3 plain-language reasons)"]
    D --> F["scoring.py\n(0.6 rule + 0.4 ML blend)"]
    D --> G["evaluate.py\n(TEST split metrics -> metrics.json)"]
    F --> H["artifacts/\n(scores, features, reasons, metrics, config, model)"]
    A --> I["trace.py\n(Forward BFS money trail)"]
    H --> J["Streamlit Dashboard (app.py + 4 pages)"]
    I --> J
```

**Label isolation:** `data/labels.csv` is read **only** by `model.py` (training) and `evaluate.py` (held-out evaluation). Feature engineering, rules, explanations, tracing, and UI pages never read labels. Enforced automatically by `tests/test_label_isolation.py`.

## Screens

1. **Alerts:** KPI cards (`Accounts monitored`, `Open alerts`, `High risk`, `Cleared today`), risk/pattern/ID filters, CSV `Export Queue` download, sorted alert queue with score bars and top reasons, and `Alerts by pattern` chart.
2. **Trace a Complaint (hero screen):** Complaint form, clickable trail list, offline left-to-right `pyvis` network graph (victim blue, HIGH red, MEDIUM amber, LOW grey, shared devices teal squares with dashed links), transfer timeline, and `Why this was flagged` panel.
3. **Account Review:** Side-by-side comparison (default: top flagged account vs. unflagged busy shopkeeper), normalised signal-strength chart (Plotly), last 8 transactions with `Minutes until moved onward`, and raw feature inspector.
4. **Model Performance:** Held-out TEST split KPI cards (`Precision`, `Recall`, `False-alert rate`, `F1`), 2×2 confusion matrix, rule-based only vs. Rules + ML comparison, per-pattern recall, hard-negative table, and scoring latency.

## How to Run (Windows PowerShell)

Prerequisites: **Python 3.11** (no database, no API keys needed).

```powershell
# 1. Clone and enter the project folder
git clone <your-repo-url>
cd Incursion

# 2. Create and activate the virtual environment (Python 3.11)
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install pinned dependencies
pip install -r requirements.txt

# 4. (Optional) Regenerate all precomputed artifacts (~63s)
python scripts/precompute.py

# 5. Launch the dashboard
streamlit run app.py
```

*Note: If PowerShell blocks script activation, run `.venv\Scripts\python.exe` and `.venv\Scripts\streamlit.exe` directly.*

### Verification Commands

```powershell
# Run the test suite (includes label isolation & wording rule checks)
pytest -v

# Scan the repository for accidental secrets before committing
python scripts/check_secrets.py
```

## Synthetic Dataset & Limitations

All data is **synthetic**. No real person, bank account, or transaction is represented. Regenerate deterministically with `python generate_dataset.py` (seed `42`).

| File | Columns | Notes |
|---|---|---|
| `accounts.csv` | `account_id, account_type, created_date, city` | Mules appear with normal-looking types (`salaried` / `student` / `small_business`). |
| `transactions.csv` | `txn_id, from_account, to_account, amount_inr, timestamp, channel` | Sorted by time, 5 Jan to 18 Feb 2025 (45 days). |
| `devices.csv` | `account_id, device_id` | Some accounts have 2 devices; some devices are shared. |
| `labels.csv` | `account_id, is_mule, ring_id, pattern_type` | Synthetic labels, used only for training and evaluation, never to score accounts in the app. |

- **Size (seed 42):** `8,000` accounts, `149` mules (`1.9%`) across `20` rings, `110,711` transactions (`3,875` involving a mule), and `319` legitimate hard-negative accounts (busy shops: `60`, payroll employers: `110`, rent-forwarding landlords: `89`, family shared devices: `60`).
- **Injected mule patterns (20 rings):** `fan_in` (4), `fan_out` (3), `rapid_pass_through` (3), `layering` (4), `ring` (2), `shared_device` (2), `new_account_burst` (2), including 3 slower "stealth" rings.

### Known Limitations
- **Simulated, not real bank data:** Results show the pipeline works on this simulation, not on real UPI traffic.
- **Generic typologies:** Real-world fraud is messier and drifts over time.
- **No external cash-out endpoints:** The final tier of a synthetic ring holds the funds.
- **Class imbalance:** Mule transactions are rare by design, so accuracy alone is misleading. Always report precision, recall, false-alert rate, and F1.

## Metrics Honesty Note

Headline metrics are reported **once on the held-out TEST split** (6 unseen mule rings, `2,396` accounts; `40` mules and `2,356` normal/hard-negative accounts), with **no retuning after evaluation**.

- The alert threshold (`34`) and rule weights were frozen from **out-of-fold** predictions using `GroupKFold(n_splits=5)` on the training split (14 rings, `5,604` accounts).
- Test performance (`Precision 89.66%`, `Recall 65.00%`, `False-alert rate 0.13%`, `F1 0.7536`, `PR-AUC 0.8036`) is **lower** than training out-of-fold F1 (`0.8627`) — primarily due to multi-tier `layering` recall on unseen rings — and is reported honestly without post-hoc adjustment.
- Because the frozen ring-grouped test split (`seed=42`, 6 of 20 rings) drew `rapid_pass_through`, `layering`, and `ring` rings only, **recall is not measured on the test split for `fan_in`, `fan_out`, `shared_device`, and `new_account_burst`**.
- Rules + ML substantially outperforms the rule-only baseline on the same test split (`F1 0.7536` vs. `0.5208`, false-alert rate `0.13%` vs. `1.32%`).

## Security & Privacy

- Zero API keys or LLM calls in the baseline app.
- `.gitignore` excludes `.env`, `.env.*`, `.streamlit/secrets.toml`, `secrets/`, `*.key`, `*.pem`, `.venv/`, and caches.
- Run `python scripts/check_secrets.py` before every commit.

## Font Licences

Self-hosted font files in `static/fonts/` are served locally (`enableStaticServing = true`) with no runtime Google Fonts requests:
- **Manrope** (weights 400, 500, 600) — SIL Open Font License 1.1.
- **Geist Mono** (weights 400, 500) — SIL Open Font License 1.1.

---

Built by **Team HyperNode** · Synthetic demo only · *Alerts indicate potential risk for human review, not proof of wrongdoing.*
