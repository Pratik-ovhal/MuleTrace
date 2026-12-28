# MuleTrace: Master Build Plan

> **This file is the single source of truth.** The coding agent must re-read it at the start of every session, tick a step only after its "Done when" check passes, and log every step in the Progress Log at the bottom.
> Team HyperNode · INCURSION 2027 · Track: Firewall Zero · Problem FZ-2 (MuleTrace India)

---

## 0. Rules for the coding agent (read first, obey always)

1. **One step at a time.** Implement only the step the user names. Stop after it. Never skip ahead.
2. **After each step:** run the step's "Done when" check, show the output, then tick the checkbox here and add a row to the Progress Log (step, files created or changed, how verified, result). If the check fails, do not tick.
3. **Do not change anything in Section 2 (Fixed decisions) without asking the user.** If a change is needed, write it under "Deviations" at the bottom and ask.
4. **No scope creep.** Do not add features, libraries, services or refactors that are not in this plan. Bonus items (Phase 5) only when the user asks.
5. **Free only.** No paid services, no paid APIs, no database server, no Docker.
6. **No network calls at runtime.** The app reads local CSV files and precomputed artifacts only.
7. **Wording rule (very important).** The UI must never say "fraudster", "criminal" or "guilty". Use "flagged for review", "potential risk", "mule-like behaviour". Every page shows the footer: *"Alerts indicate potential risk for human review, not proof of wrongdoing."*
8. **Never hardcode results.** All numbers shown in the UI (counts, risk scores, precision, recall) must come from the data or from `artifacts/`. No placeholder or invented metrics.
9. **Label isolation.** `data/labels.csv` is used ONLY by (a) the model training code and (b) the evaluation code. Feature code, rule code, tracing code and every page except Model Performance must never read it. A test enforces this (Step 3.1).
10. **Secrets.** See Section 6. Never print, log, commit or hardcode a secret.
11. **Windows.** The user works on Windows PowerShell (project folder `D:\Hackathon\Incursion`). Give commands for PowerShell. Activate the virtual environment with `.venv\Scripts\Activate.ps1`.
12. **Keep replies short.** After each step reply with: what changed, how to verify, what the next step is.
13. **Plan vs. design conflicts.** `PLAN.md` decides behaviour (data, logic, wording, security, scope). The Stitch design decides appearance (colours, fonts, spacing, layout). If they differ on anything else (a card, control, or text), do not guess: record it in the "Differences" section of `DESIGN_NOTES.md` with your proposed choice and ask the user before building that element. Never build a control that has no real data behind it.

---

## 1. Project summary (what we are building)

**Problem:** Stolen money is moved through "mule accounts" that receive it and pass it on within minutes. Banks see only fragments.

**Solution:** MuleTrace is a bank-analyst web dashboard that (a) traces where a victim's money went and (b) scans all accounts for mule-like behaviour, shows the money trail as a graph, and explains every alert in plain language.

**Two modes:**
- **Reactive:** victim complaint, then follow the money forward from the scammer's account.
- **Proactive:** score all accounts and show an alert queue.

**Four screens** (designs are in the project's design folder, made with Google Stitch): Alerts, Trace a Complaint (hero screen), Account Review, Model Performance.

**All data is synthetic.** The dashboard must say "Demo: synthetic data".

---

## 2. Fixed decisions (technology, do not change)

| Area | Decision |
|---|---|
| Language | Python 3.11 only. No JavaScript framework. No separate backend. |
| Web app | **Streamlit** (>=1.36, use `st.navigation` / `st.Page` multipage) with custom CSS to match the Stitch design |
| Data handling | **pandas** (>=2.2), **numpy** (>=1.26) |
| Graph analysis | **networkx** (>=3.2) |
| Machine learning | **scikit-learn** (>=1.4): `RandomForestClassifier(n_estimators=300, class_weight="balanced_subsample", min_samples_leaf=3, random_state=42)`. No deep learning, no XGBoost, no LLM. |
| Network graph display | **pyvis** (0.3.2), rendered with `streamlit.components.v1.html` |
| Charts | **plotly** (>=5.20) via `st.plotly_chart` |
| Config / env | **python-dotenv** (only to load local `.env`) |
| Testing | **pytest** |
| Storage | **CSV files** in `data/` + precomputed files in `artifacts/`. No database. |
| Hosting | **Streamlit Community Cloud** from a public GitHub repo (free). Backup: Render free tier. |
| Randomness | `random_state=42` everywhere |

After installing, pin exact versions into `requirements.txt` (`pip freeze`, keep only the libraries above and their needed dependencies).

**No API key is needed for the baseline app.** There is no LLM and no paid service in this plan.

---

## 3. Data contract (files already in `data/`)

| File | Columns | Who may read it |
|---|---|---|
| `accounts.csv` | account_id, account_type, created_date, city | everything |
| `transactions.csv` | txn_id, from_account, to_account, amount_inr, timestamp, channel | everything |
| `devices.csv` | account_id, device_id | everything |
| `labels.csv` | account_id, is_mule, ring_id, pattern_type | **only training + evaluation** |

Facts: 8,000 accounts, about 110,000 transactions, 5 Jan to 18 Feb 2025. 149 mules in 20 rings. `pattern_type` values: normal, fan_in, fan_out, rapid_pass_through, layering, ring, shared_device, new_account_burst, and hard negatives (hard_negative_busy_shop, hard_negative_payroll, hard_negative_landlord_forward, hard_negative_family_device). Timestamps are strings like `2025-01-05 14:32:10`. Amounts are in INR. Show amounts in Indian grouping, e.g. ₹1,00,000.

---

## 4. Detection specification

### 4.1 Features per account (computed from accounts, transactions, devices only; never labels)

| ID | Feature | Definition |
|---|---|---|
| F01 | in_count, out_count | number of incoming and outgoing transactions |
| F02 | unique_senders, unique_receivers | distinct counterparties |
| F03 | total_in, total_out, forward_ratio | forward_ratio = total_out / total_in, capped at 1.5; 0 if no inflow |
| F04 | passthrough_median_min | for each incoming txn, minutes until the account's next outgoing txn; take the median; use 99999 if the account has no such pair |
| F05 | fast_forward_share | share of incoming value where the account sends out >= 70% of that amount within 30 minutes of receipt |
| F06 | max_senders_2h, max_receivers_2h | max distinct senders (receivers) in any 2-hour window |
| F07 | night_share | share of the account's transactions between 00:00 and 04:59 |
| F08 | round_share | share of the account's transactions with amount divisible by 100 |
| F09 | account_age_days, is_new | days between created_date and the account's first transaction (min 0); is_new = age < 30 |
| F10 | new_burst | 1 if age < 14 days at first activity and txn count >= 15 |
| F11 | shared_device_accounts | number of OTHER accounts sharing at least one device |
| F12 | in_cycle | 1 if the account lies on a directed cycle of length 3 or 4 among transfers >= INR 2,000 (use `nx.simple_cycles(G, length_bound=4)` on a pruned graph) |
| F13 | chain_depth | longest chain (max 6) of pass-through hops, where hop A to B counts if B forwards >= 70% of that amount within 60 minutes |
| F14 | neighbor_risk | mean first-pass rule score of the account's counterparties (second pass; rule scores only, never labels) |

### 4.2 Rule score (0 to 100, explainable)

Points are summed then capped at 100. Weights are starting values; they may be tuned on the **training split only**, and must be frozen (saved in `artifacts/config.json`) **before** Step 1.6 evaluates the test split.

| Signal | Max points | Scaling |
|---|---|---|
| fast_forward_share | 30 | linear from 0.2 to 0.8 |
| max_senders_2h | 20 | linear from 3 to 10 |
| max_receivers_2h | 15 | linear from 3 to 8 |
| in_cycle | 20 | 0 or 20 |
| chain_depth | 15 | linear from 2 to 4 |
| shared_device_accounts | 15 | linear from 1 to 3 |
| new_burst | 15 | 0 or 15 |
| night_share | 8 | linear from 0.05 to 0.25 |
| round_share | 8 | linear from 0.3 to 0.7, only if in_count + out_count >= 5 |
| neighbor_risk | 10 | linear from 20 to 60 |

**Legitimate-retention dampener:** if forward_ratio < 0.4, multiply the score by 0.4 (a busy shop that keeps its money must not be flagged).
**Payroll dampener:** if out_count >= 8 and all outgoing transfers fall inside one 30-minute window and in_count is small, multiply by 0.5 (employer paying salaries).

### 4.3 Reasons (plain language)

Every account gets its top 3 contributing signals turned into sentences with real numbers, for example:
- "Received money from 14 different senders within 2 hours"
- "Forwarded 96% of incoming money within 30 minutes"
- "Shares a device with 2 other flagged accounts"
- "Account was created 6 days before its first activity"
- "Part of a money loop between 3 accounts"
- "Sent money to 7 different accounts within 2 hours"
- "Active mostly at night (31% of transactions between midnight and 5 AM)"
Store reasons as JSON in `artifacts/reasons.json`. If an account is LOW risk, show one reassuring reason (e.g. "Keeps most incoming money; slow, regular payments").

### 4.4 ML model and final score
- Train `RandomForestClassifier` (Section 2) on features F01 to F13 and F14, target = `is_mule`.
- `ml_prob` = predicted probability of mule.
- **final_score = round(0.6 × rule_score + 0.4 × 100 × ml_prob)**
- Risk bands: **HIGH >= 70, MEDIUM 40 to 69, LOW < 40**.
- **ALERT_THRESHOLD:** choose from **out-of-fold** predictions on the TRAIN split (not in-sample training predictions). Use `GroupKFold(n_splits=5)` on the training split, grouped by `ring_id` (assign each normal account a random group). Train 5 models, collect out-of-fold `ml_prob`, compute out-of-fold `final_score`, then pick the lowest threshold with out-of-fold false-alert rate <= 1%, maximizing F1. Save the threshold and frozen rule weights in `artifacts/config.json`. After that, fit the final model on all training data. A flagged account = `final_score >= ALERT_THRESHOLD`.

### 4.5 Train / test split (no leakage)
- Split **by ring**: about 14 rings (and their mules) to train, about 6 rings to test (seed 42).
- Normal accounts (including hard negatives) split randomly 70/30, stratified so hard negatives appear in both.
- Neighbour-based features use only rule scores, so ring-mates do not leak labels.
- **Report headline numbers on the TEST split only.** Also show a rule-only baseline on the same test split. Label any whole-dataset number clearly as "all accounts (includes training data)".

### 4.6 Metrics to compute and show
Precision, recall, false-alert rate (false alerts / all legitimate accounts), F1, PR-AUC, confusion matrix, per-pattern recall (which mule patterns are caught), hard-negative table (flagged / total for each hard-negative type), and scoring latency (ms per account and seconds for all accounts). Save to `artifacts/metrics.json`.

### 4.7 Reactive trace (money trail)
Input: a transaction ID (or victim account + amount + time to find it).
Algorithm: start at the transaction's `to_account`. Breadth-first search forward over outgoing transfers that happen AFTER the money was received, within 72 hours of the first transaction, up to 5 hops. Cap the result at 40 nodes (keep the largest amounts). For each edge record amount, timestamp, and `gap_minutes` (receipt to forward). Mark accounts with no onward transfers as "holding / end of trail". Return nodes (with final_score and risk band), edges, and a list of the hops for the timeline.

---

## 5. Folder structure

```
Incursion/
├─ PLAN.md                    (this file)
├─ DESIGN_NOTES.md            (Step 0.1)
├─ README.md
├─ requirements.txt
├─ .gitignore                 (created BEFORE the first commit)
├─ .env.example               (names only, no values)
├─ .streamlit/config.toml     (theme)
├─ design/                    (Stitch design files, already present)
├─ data/                      (4 CSVs, already present)
├─ artifacts/                 (precomputed: features.csv, scores.csv, reasons.json, metrics.json, config.json, model.joblib)
├─ src/muletrace/
│  ├─ config.py
│  ├─ data_loader.py
│  ├─ features.py
│  ├─ rules.py
│  ├─ model.py
│  ├─ scoring.py
│  ├─ explain.py
│  ├─ trace.py
│  ├─ evaluate.py
│  └─ ui/ (theme.py, components.py, graph_view.py, formatting.py)
├─ scripts/
│  ├─ precompute.py           (features, scores, model, metrics → artifacts/)
│  └─ check_secrets.py        (Step 3.2)
├─ app.py                     (st.navigation entry)
├─ pages/ (1_Alerts.py, 2_Trace_a_Complaint.py, 3_Account_Review.py, 4_Model_Performance.py)
└─ tests/
```

---

## 6. Security and secrets (mandatory)

- **The baseline app needs NO API key.** Do not add any API or LLM call.
- If a key is ever added later (only if the user asks): keep it in a local `.env` file, load it with `python-dotenv` on the **server side only**, on Streamlit Cloud use the app's **Secrets** panel (`st.secrets`). **Never** put a key in front-end code, in HTML or JavaScript sent to the browser, in a CSV, in a notebook, in a commit, in logs, or in this plan.
- Create `.gitignore` **before the first commit** with at least:
  ```
  .env
  .env.*
  !.env.example
  .streamlit/secrets.toml
  secrets/
  *.key
  *.pem
  .venv/
  venv/
  __pycache__/
  *.pyc
  .pytest_cache/
  .ipynb_checkpoints/
  .DS_Store
  .idea/
  .vscode/
  *.log
  logs/
  tmp/
  ```
  Do NOT ignore `data/` or `artifacts/` (the deployed app needs them; they are synthetic and safe to publish).
- Create `.env.example` that lists variable NAMES only (empty values).
- `scripts/check_secrets.py` scans the repo for key patterns (`AIza[0-9A-Za-z_\-]{35}`, `sk-[A-Za-z0-9]{20,}`, `ghp_[A-Za-z0-9]{30,}`, private-key headers, `api[_-]?key\s*=\s*['"][^'"]+['"]`) and exits non-zero if it finds any. Run it before every commit.
- If a secret is ever committed: revoke it immediately and create a new one; deleting the file is not enough.
- The app must contain no real personal or financial data. Everything is synthetic.

---

## 7. Step checklist

Tick `[x]` only after the "Done when" check passes. Do one step at a time.

### Phase 0: Setup and design analysis

- [x] **0.1 Inspect the design.** List every file in `design/`. Open the images / HTML. Identify which file is which screen. Write `DESIGN_NOTES.md` with: file to screen mapping, color hex values, fonts, spacing and corner radius, sidebar items, per-screen component list, and any wording on screens. No code.
  *Done when:* `DESIGN_NOTES.md` covers all 4 screens and the global style.
- [x] **0.2 Scaffold.** Create the folder structure (Section 5), `.gitignore` (Section 6), `.env.example`, empty `README.md`, `.streamlit/config.toml` with the Stitch colors, a virtual environment (`python -m venv .venv`), install the Section 2 libraries, write pinned `requirements.txt`. `git init` and make a first commit only after `.gitignore` exists.
  *Done when:* `streamlit hello` or a stub `app.py` runs, and `git status` shows `.env` and `.venv` are not tracked.
- [x] **0.3 Config and data loader.** `config.py` (paths, thresholds, constants) and `data_loader.py` (load and validate the 3 non-label CSVs with proper dtypes, parse timestamps; a separate function `load_labels()` used only by training and evaluation). Add `tests/test_data_loader.py`.
  *Done when:* test passes and loading all 110k transactions takes under 2 seconds.

### Phase 1: Detection engine

- [x] **1.1 Feature engineering.** Implement F01 to F11 in `features.py` (vectorized pandas; no per-row Python loops over all transactions). Output one row per account.
  *Done when:* a script prints the feature table shape (8000 rows) and no NaN except documented ones; unit test on a tiny hand-made 6-transaction example checks forward_ratio, passthrough_median_min and max_senders_2h.
- [x] **1.2 Graph features.** Implement F12 (cycles) and F13 (chain depth) using networkx. Keep runtime under 60 seconds.
  *Done when:* tests on a 3-account loop and a 4-hop chain return in_cycle=1 and chain_depth=4.
- [x] **1.3 Rule scoring and dampeners.** `rules.py` implements 4.2 including the neighbor_risk second pass (F14). Return both the score and per-signal contributions. Rule weights may be tuned on the training split only; freeze them (save in `artifacts/config.json`) before Step 1.6.
  *Done when:* a busy-shop example scores LOW and a hand-made fast pass-through chain scores HIGH (tests).
- [x] **1.4 Reasons.** `explain.py` turns the top 3 contributions into sentences with real numbers (4.3).
  *Done when:* reasons for 5 sample accounts read naturally and contain correct numbers.
- [x] **1.5 ML model and final score.** `model.py`: group split (4.5), out-of-fold `ALERT_THRESHOLD` selection using `GroupKFold(n_splits=5)` on the training split (grouped by `ring_id`, normal accounts in random groups) — train 5 models, collect out-of-fold `ml_prob`, compute out-of-fold `final_score`, pick the lowest threshold with out-of-fold false-alert rate <= 1% maximizing F1 — then fit the final Random Forest on all training data. `scoring.py`: blend into `final_score`, bands, `ALERT_THRESHOLD`. Freeze rule weights and threshold in `artifacts/config.json` before Step 1.6. Save `model.joblib` and `config.json`.
  *Done when:* training runs without errors and the split sizes (rings, accounts) are printed.
- [x] **1.6 Evaluation.** `evaluate.py`: metrics in 4.6 on the TEST split (evaluated once, with no retuning afterwards), rule-only baseline, per-pattern recall, hard-negative table, latency. Save `metrics.json`.
  *Done when:* `metrics.json` exists with every key from 4.6. **Report the numbers honestly even if they are weaker than training results. Do not tune on the test split.**
- [x] **1.7 Reactive tracing.** `trace.py` implements 4.7, including `list_account_transactions(account_id, date_from, date_to, min_amount, max_amount, direction)` for searching an account's transactions.
  *Done when:* a test traces a known mule ring transaction and returns hops in time order with gap_minutes, capped at 40 nodes.
- [x] **1.8 Precompute script.** `scripts/precompute.py` runs everything and writes `artifacts/features.csv`, `scores.csv` (account_id, rule_score, ml_prob, final_score, band, flagged), `reasons.json`, `metrics.json`, `config.json`, `model.joblib`. Print a timing summary.
  *Done when:* running it from a clean checkout recreates all artifacts in under 3 minutes.

### Phase 2: User interface (match `DESIGN_NOTES.md` and `design/`)

- [x] **2.1 Theme and shell (styling superseded by Phase 2B).** `ui/theme.py` (injects CSS: navy sidebar, cards, badges, fonts), `app.py` with `st.navigation` and the 4 pages as empty shells, sidebar logo "MuleTrace", "Demo: synthetic data" tag (global search removed in Step 2.9), global footer wording from rule 7. Shared components in `ui/components.py` (stat card, risk badge with color AND text, score bar, reason list) and `ui/formatting.py` (Indian rupee grouping).
  *Done when:* app opens, sidebar navigation works, visual style matches the Stitch design closely.
- [x] **2.2 Alerts page.** 4 stat cards (with "Cleared today" driven by `st.session_state`, starting at 0), filter bar (risk level, pattern shown as detected signal, search by account ID — skip "Date range" filter and "Detection mode" toggle), "Export Queue" via `st.download_button` exporting currently filtered alerts as CSV (real data only), alerts table sorted by score with bar, badge, top reason, connected accounts, "Review" action. Show "Alerts by pattern" chart. Pattern shown here is the detected top signal, not the hidden label.
  *Done when:* counts match `scores.csv`; filters work; clicking Review opens Account Review for that account.
- [x] **2.3 Trace a Complaint page (superseded by Step 2.7).** Left form (victim account, transaction ID, amount, date; "Trace the money" button; trail list). Center pyvis graph with physics off, hierarchical left-to-right layout, `cdn_resources="in_line"` (no external CDN dependency at runtime), nodes colored by risk (victim blue, red/amber/grey), edge labels with amount and time gap, dashed link and teal square node for shared devices, max 40 nodes. Bottom timeline of hops. Right "Why this was flagged" panel with score, band, 3 to 4 reasons and the buttons "Mark for investigation" / "Mark as cleared" (kept in `st.session_state`, demo only).
  *Done when:* superseded by Step 2.7.
- [x] **2.7 Rework Trace a Complaint into Search → Transactions → Money trail.**
  - **Stage 1 — Search:** opens EMPTY (no default values, no graph). One required field `"Victim account ID"` (placeholder `"e.g. ACC004128"`, strip & uppercase). Collapsed `"Optional filters"` expander: Date from / Date to, Minimum / Maximum amount (₹), Direction (`All` / `Sent` / `Received`). Green `"Trace"` button inside `st.form` (Enter submits). Remove old transaction ID, amount lost, and date inputs.
  - **Stage 2 — Transactions:** validate account (unknown → `"Account not found in the data. Check the ID and try again."` and nothing else). Otherwise heading `"Transactions for ACC######"`, row count, newest-first table (`txn_id`, date and time, direction, counterparty account, amount in ₹ Indian format, channel, counterparty risk badge `HIGH` / `MEDIUM` / `LOW`), hint `"Select a transaction to see its money trail."`, `st.dataframe` with `on_select="rerun"`, `selection_mode="single-row"`.
  - **Stage 3 — Money trail (only after a row is selected):** state `"Trail starts from the receiving account ACC######"`. Render pyvis graph (physics off, hierarchical LR, max 40 nodes, inline resources), timeline of hops, and `"Why this was flagged"` panel with selectbox `"Inspect an account in this trail"` (defaults to highest-risk account). If no onward transfers, show `"Money stayed in this account. No onward transfers found."` with a single-node graph.
  - **State rules:** keep searched account, filters, result table, and selected `txn_id` in `st.session_state`. Pressing Trace resets selected transaction and removes old graph. All cached functions include all inputs as arguments. Never render a graph from a hardcoded/default transaction ID. Support one-time prefill from another page and clear after use.
  *Done when:* (1) fresh page is empty with no graph, (2) unknown account shows error and no table, (3) two different valid accounts give two different tables, (4) selecting two different transactions of the same account gives two different graphs (covered by pytest), (5) optional filters work and can be left empty, (6) Enter submits Trace, (7) tested with a flagged account and one of its senders (no `labels.csv`), (8) `pytest` passes and `check_secrets.py` is clean.
- [x] **2.4 Account Review page (superseded by Step 2.8).** Two accounts side by side (default: a top flagged account and a busy shop that is not flagged), signal-strength comparison chart (plotly), last 8 transactions with minutes-until-forwarded column. Account picker for any account.
  *Done when:* superseded by Step 2.8.
- [x] **2.8 Rework Account Review into account search + all transactions + money trail.**
  - Remove side-by-side comparison, signal-comparison chart, and all-accounts dropdown.
  - Coming from Alerts `"Review"` opens Account Review directly for that account via `st.session_state` (`review_prefill_account` popped once after use) + `st.switch_page`.
  - Opening by hand starts EMPTY: one `"Account ID"` text box (placeholder `"e.g. ACC004128"`, strip & uppercase) + green `"Review"` button inside `st.form` (Enter submits). Unknown account → `"Account not found in the data. Check the ID and try again."` and nothing else.
  - Valid account shows: (1) heading `"Account ACC######"`, (2) compact summary card (final score, risk band badge color + text, flagged yes/no, top 3 plain-language reasons), (3) `"All transactions"` table (newest first, same columns as Trace, row count, single-row select, no filters), (4) hint `"Select a transaction to see its money trail."`, (5) money trail only after selecting a row (reusing shared `src/muletrace/ui/transaction_trail.py`).
  - Page-specific `st.session_state` keys (`review_account`, `review_selected_txn`, etc.); Trace a Complaint refactored to share `transaction_trail.py` with no regression.
  *Done when:* (1) Alerts → Review opens that exact account with transactions already shown, (2) opening from sidebar is empty with single text box and no dropdown, (3) typing account ID + Enter shows summary and all transactions, (4) selecting two different transactions yields two different graphs (pytest), (5) unknown account shows error only, (6) Trace a Complaint still works identically, (7) `pytest` passes and `check_secrets.py` is clean.
- [x] **2.9 Remove global top-bar account search.**
  - Remove the top-bar `"Search account ID"` box and its layout space, unused `search_key` / `global_account_search` / `alerts_search` / `trace_search` / `review_search` / `perf_search` parameters and keys.
  - Keep `"Demo: synthetic data"` right-aligned in the top bar cleanly with no empty gap.
  - Keep the search-by-account-ID filter inside the **Alerts** page filter bar.
  *Done when:* (1) no page shows a search box in the top bar (all 4 pages checked), (2) top bar cleanly shows `"Demo: synthetic data"` on all pages, (3) Alerts filter bar account ID search works, (4) Trace a Complaint and Account Review forms still work, (5) Alerts → Review handoff still works, (6) grep confirms removed keys/params are gone, (7) `pytest` passes and `check_secrets.py` is clean, (8) nothing else changed.
- [x] **2.10 Sidebar cleanup, brand at top, and eye-catching transaction hint.**
  - Move the MuleTrace brand block (icon, `"MuleTrace"`, `"Fraud operations"`) to the very top of the sidebar above the 4 navigation links using `st.navigation(..., position="hidden")` + `st.page_link` items so routing and active-page highlight work reliably.
  - Remove the `"Open alerts 139"` counter and `"Team HyperNode / INCURSION 2027 · FZ-2"` text from the sidebar (and delete their dead code/CSS). Keep the `"Open alerts"` stat card on the Alerts page.
  - Add reusable `hint_banner(kind, title, subtitle)` in `src/muletrace/ui/components.py` with icon + text (not color alone), bold 16–18px text, thick left accent bar, rounded corners, and a single subtle pulse animation disabled under `prefers-reduced-motion`.
  - In shared `src/muletrace/ui/transaction_trail.py`, place the banner above the transactions table (`st.empty()` slot directly under the heading):
    * Unselected: `"Check the box next to a transaction to see its money trail."` + `"Each row is one payment. The trail shows where that money went next."`
    * Selected: green success banner `"Showing money trail for TXN..."` with the real selected ID.
  *Done when:* (1) all 4 pages show brand at top + exact 4 links only with active highlight, (2) no `"Open alerts"` counter or `"Team HyperNode"` text in sidebar (Alerts stat card kept), (3) Account review & Trace a complaint show callout above table with exact wording, (4) selecting a row switches banner to green success with real `txn_id` and draws graph (updating when another row is selected), (5) Alerts → Review handoff still works, (6) narrow width looks clean, (7) `pytest` passes and `check_secrets.py` is clean, (8) no scoring/data/other page behaviour changed.
- [x] **2.5 Model Performance page.** Metric cards (precision, recall, false-alert rate, F1) from `metrics.json` (TEST split), confusion matrix, rules-only vs rules+ML comparison, per-pattern recall, hard-negative table, footnote about synthetic data and the test split.
  *Done when:* every number on the page comes from `metrics.json`; none are hardcoded.
- [x] **2.6 Polish.** Empty states, loading spinners, `st.cache_data` for all loaders, wording rule audit (search the code for forbidden words), responsive layout, consistent footer, readable on a projector (large fonts).
  *Done when:* clean walkthrough of all 4 pages with no errors in the terminal.

### Phase 2B: Re-skin to the new design (appearance only; behaviour stays as in Phase 2)

- [x] **2.11a Read the new design and rewrite `DESIGN_NOTES.md` (no code).** Confirm all 10 folders in `design/` contain `code.html` and `screen.png`, extract tokens, audit display-rule violations, document PLAN.md differences, and list Streamlit limitations.
  *Done when:* `DESIGN_NOTES.md` covers all 10 folders, tokens, rules audit, differences, and Streamlit constraints.
- [x] **2.11b Foundations.** Self-host Manrope (400, 500, 600) and Geist Mono (400, 500) woff2 in `static/fonts/` (`enableStaticServing = true`), update `.streamlit/config.toml` dark theme (`#181818` / `#1F1F1F` / `#F5F5F5` / `#3AA6A0`), define all colors/spacings/radii as CSS variables in `ui/theme.py`, add named text style classes (`heading 3/5/6`, `title 2/3/4`, `body 4/5/6`, `button md/sm`, `caption 3/5`), add label & date mapping (`"18 Feb 2025, 13:42"`, no hyphens) in `ui/formatting.py`, and note font licences in `README.md`.
- [x] **2.11c App shell.** Sidebar `#000000` (brand at top + 4 links only, no footer/counter), top bar chip (`"Demo: synthetic data"` only), Rule 7 footer.
- [x] **2.11d Shared components.** Stat card, risk badge (icon + word + semantic color), score bar, buttons (all states), inputs (all states), `hint_banner` (2 states, full 1px border, filled icon square, NO left-only bar), empty state, error state, skeleton loader, reason list.
- [x] **2.11e Alerts page + loading skeleton.** Match `alerts` and `alerts_loading` layouts.
- [x] **2.11f Trace a complaint page.** 3 stages (`trace_a_complaint`, `trace_a_complaint_transactions`, `trace_a_complaint_money_trail`) + empty state.
- [x] **2.11g Account review page.** 3 states (`account_review`, `account_review_empty`, `account_review_not_found`).
- [x] **2.11h Model performance page.** Match `model_performance` layout using `artifacts/metrics.json` only: 4 KPI cards (Precision, Recall, False alert rate, F1 score), 2×2 confusion matrix, 3-group `Rules only vs rules plus ML` chart (Precision, Recall, F1 score) with `"PR AUC on the test split: 0.xx"` caption-5 line inside that card, `Recall by pattern` bars, `Hard cases handled correctly` table.
- [x] **2.11i Graph and charts restyle.** Pyvis graph (`#131209` canvas, teal victim, risk nodes, grey shared-device square, mono edge labels) and flat dark Plotly charts.
- [x] **2.11j Design QA audit and final check.** Create and run `scripts/audit_ui.py` (must exit 0), visually check all pages against `screen.png`, verify all flows, `pytest`, and `check_secrets.py`.

### Phase 3: Quality and security

- [x] **3.1 Tests.** Add tests for feature edge cases, rules, trace, and **label isolation** (a test that fails if any module except `model.py` and `evaluate.py` references `labels.csv` or `load_labels`). Run `pytest`.
  *Done when:* all tests pass.
- [x] **3.2 Secret scan.** Write `scripts/check_secrets.py` (Section 6) and run it. Confirm `git check-ignore .env` prints `.env`. Review `git ls-files` for anything that should not be public.
  *Done when:* the scan reports no findings and ignored files are confirmed.
- [x] **3.3 Documentation.** `README.md`: problem, solution, architecture diagram (text or mermaid), how to run (PowerShell commands), dataset description and limitations (copy from the dataset README), metrics honesty note, team HyperNode.
  *Done when:* a new person can run the app from the README alone.

### Phase 4: Deployment

- [x] **4.1 Fresh-install test.** Create a new venv, install only from `requirements.txt`, run `scripts/precompute.py` and the app.
  *Done when:* it works from scratch with no missing packages.
- [x] **4.2 GitHub.** User creates a **public** GitHub repo. Agent runs `check_secrets.py`, then commits and gives the push commands. Confirm `data/` and `artifacts/` are included and `.env` is not.
  *Done when:* repo visible on GitHub with no secrets.
- [x] **4.3 Deploy.** User deploys on Streamlit Community Cloud (main file `app.py`, Python 3.11). Agent provides the settings to paste. Smoke test all 4 pages **and verify `static/fonts/` static serving** on the live URL (if blocked, fall back to cached base64 `@font-face` woff2 embedding — no Google Fonts).
  *Done when:* the public URL loads and every page works.
- [x] **4.4 Demo script.** Write `DEMO_SCRIPT.md`: a 3-minute walkthrough (Alerts, then Trace a Complaint with a specific real transaction ID from the data, then Account Review flagged vs shop, then Model Performance), with the exact IDs to type.
  *Done when:* the walkthrough runs end to end on the live site.

### Phase 5: Bonus (only if the user asks, in this order)

- [x] **5.1 Fund-flow replay:** a time slider on the Trace page that reveals transfers in order.
- [x] **5.2 Investigator case summary:** a template-based text summary (no LLM, no API key) and a "Download case summary" button.
- [x] **5.3 Graph export:** download the traced network as GraphML or CSV.

---

## 8. Final checklist before submission

- [x] All 4 pages work on the live URL
- [x] No number on screen is hardcoded
- [x] Footer wording present on every page; no forbidden words
- [x] `metrics.json` is from the TEST split and the UI says so
- [x] README explains the synthetic data and limitations
- [x] `check_secrets.py` clean; `.env` ignored; no keys anywhere
- [x] Demo script rehearsed with real IDs

---

## 9. Deviations (agent writes here and asks the user before proceeding)

_None yet._ (Resolved: installed Python 3.11.9 via `winget` per user instruction and built `.venv` with it.)

## 10. Progress Log (agent appends one row per completed step)

| Date | Step | Files created / changed | How verified | Result |
|---|---|---|---|---|
| 2026-12-27 | 0.1 | `PLAN.md` (Rule 13, OOF threshold, frozen weights, Alerts/pyvis updates), `DESIGN_NOTES.md` | Inspected all 4 `screen.png`, `code.html`, and `muletrace_design_system.md`; verified all 4 screens & global tokens documented | Pass |
| 2026-12-27 | 0.2 | `.gitignore`, `.env.example`, `README.md`, `.streamlit/config.toml`, `app.py`, `requirements.txt`, folder scaffold, `.venv` (Python 3.11.9) | `python --version` = 3.11.9; all Section 2 imports OK; `git check-ignore .env .venv` verified; stub `app.py` smoke-tested | Pass |
| 2026-12-27 | 0.3 | `src/muletrace/config.py`, `src/muletrace/data_loader.py`, `tests/test_data_loader.py` | `pytest tests/test_data_loader.py` (6/6 passed); `load_transactions()` loaded 110,711 rows in 0.231s (<2s) | Pass |
| 2026-12-27 | 1.1 | `src/muletrace/features.py`, `tests/test_features.py` | `pytest tests/test_features.py` (1/1 passed); full dataset shape `(8000, 18)` in 0.59s, 0 NaNs | Pass |
| 2026-12-27 | 1.2 | `src/muletrace/features.py`, `tests/test_features.py` | `pytest tests/test_features.py` (3/3 passed); full dataset `(8000, 3)` in 46.64s (<60s), `in_cycle==1`: 296 | Pass |
| 2026-12-27 | 1.3 | `src/muletrace/rules.py`, `tests/test_rules.py` | `pytest tests/test_rules.py` (3/3 passed): busy shop LOW, fast pass-through chain HIGH, payroll dampener verified | Pass |
| 2026-12-27 | 1.4 | `src/muletrace/explain.py` | Verified 5 sample accounts (3 HIGH, 2 LOW) with real feature values; natural wording, no forbidden terms | Pass |
| 2026-12-27 | 1.5 | `src/muletrace/scoring.py`, `src/muletrace/model.py`, `artifacts/model.joblib`, `artifacts/config.json` | 14 train / 6 test rings (`5604` / `2396` accts); 5-fold `GroupKFold` OOF threshold=`34` (F1=`0.8627`, FAR=`0.13%`); frozen before Step 1.6 | Pass |
| 2026-12-27 | 1.6 | `src/muletrace/evaluate.py`, `artifacts/metrics.json` | Single held-out TEST eval: P=`89.66%`, R=`65.00%`, FAR=`0.13%`, F1=`0.7536`, PR-AUC=`0.8036` (vs rule-only F1=`0.5208`); 0.087s latency | Pass |
| 2026-12-27 | 1.7 | `src/muletrace/trace.py`, `tests/test_trace.py` | `pytest tests/test_trace.py` (2/2 passed): chronological timeline, `gap_minutes`, end-of-trail, shared devices, 40-node cap | Pass |
| 2026-12-27 | 1.8 | `scripts/precompute.py`, `artifacts/*` (6 files) | Full end-to-end run completed in `63.19s` (<3 min); all 6 artifacts generated cleanly | Pass |
| 2026-12-27 | 2.1 | `src/muletrace/ui/{theme,components,formatting,data_cache}.py`, `app.py`, `pages/1..4_*.py` | INR formatter assertions passed; `streamlit run app.py` health probe returned `200 ok` with no errors | Pass |
| 2026-12-27 | 2.2 | `pages/1_Alerts.py` | Syntax verified; counts match `scores.csv` (`8000` total, `139` flagged, `52` HIGH, `76` MEDIUM, `11` LOW at threshold `34`); filters, CSV export, Review nav wired | Pass |
| 2026-12-27 | 2.3 | `src/muletrace/ui/graph_view.py`, `pages/2_Trace_a_Complaint.py` | Traced real txn `TXN000009712` (`12` nodes, `26` edges) + built offline pyvis HTML in `0.345s` (<3s); stripped leftover Bootstrap CDN tags (`external_cdn: False`) | Pass |
| 2026-12-27 | 2.4 | `pages/3_Account_Review.py` | Syntax verified; dynamic default pair matches `features.csv` (`ACC001600`: 100 HIGH, 17.6m hold vs `ACC007329`: 13 LOW shopkeeper, 4226.4m hold) | Pass |
| 2026-12-27 | 2.5 | `pages/4_Model_Performance.py` | Syntax verified; 4 KPI cards (incl. F1), 2×2 confusion matrix, rules-only vs rules+ML, per-pattern recall, hard-neg table, latency; 0 hardcoded metrics | Pass |
| 2026-12-27 | 2.6 | `pages/1..4_*.py` (replaced `use_container_width` with `width="stretch"`) | Wording audit: 0 forbidden words; 4/4 footers; 8 `@st.cache_data` loaders; `AppTest` walkthrough: 4/4 pages `exceptions=0 OK` | Pass |
| 2026-12-27 | 3.1 | `tests/test_label_isolation.py`, `tests/test_edge_cases.py`, `src/muletrace/features.py` (empty-txns dtype fix) | `.venv\Scripts\pytest.exe -v` → `22 passed in 1.73s` (incl. AST label isolation & Rule 7 wording tests) | Pass |
| 2026-12-27 | 3.2 | `scripts/check_secrets.py` | `SECRET SCAN PASSED: 0 findings`; `git check-ignore` confirmed `.env`, `.env.local`, `.streamlit/secrets.toml`, `.venv`; `git ls-files` reviewed clean | Pass |
| 2026-12-27 | 3.3 | `README.md` | Verified complete problem, solution, mermaid diagram, PowerShell setup, dataset details/limitations, honest TEST metrics note, team HyperNode | Pass |
| 2026-12-27 | 2.7 | `PLAN.md`, `DESIGN_NOTES.md`, `src/muletrace/trace.py`, `pages/2_Trace_a_Complaint.py`, `tests/test_trace.py` | `pytest -v` (`24 passed in 1.99s`), `check_secrets.py` (`0 findings`), all 6 real-data `AppTest` / filter checks passed (no `labels.csv`) | Pass |
| 2026-12-27 | 2.8 | `PLAN.md`, `DESIGN_NOTES.md`, `src/muletrace/ui/transaction_trail.py`, `pages/{1_Alerts,2_Trace_a_Complaint,3_Account_Review}.py` | All 6 `AppTest` / real-data checks passed (no `labels.csv`); `pytest -v` (`24 passed`) and `check_secrets.py` (`0 findings`); score band report logged | Pass |
| 2026-12-27 | 2.9 | `PLAN.md`, `DESIGN_NOTES.md`, `src/muletrace/ui/{components,theme}.py`, `pages/1..4_*.py` | Grep confirmed 0 old top-bar search keys; all 4 pages passed `AppTest` (`demo_tag=True`, only page-owned inputs); `pytest -v` (`24 passed`), `check_secrets.py` (`0 findings`) | Pass |
| 2026-12-27 | 2.10 | `PLAN.md`, `DESIGN_NOTES.md`, `app.py`, `src/muletrace/ui/{theme,components,transaction_trail}.py`, `pages/{2_Trace_a_Complaint,3_Account_Review}.py` | Grep confirmed 0 sidebar clutter refs; `hint_banner` (info + success), `app.py` hidden nav + top brand + 4 `page_link`s, Alerts handoff, `pytest -v` (`24 passed`), `check_secrets.py` (`0 findings`) | Pass |
| 2026-12-28 | 2.11a | `PLAN.md`, `DESIGN_NOTES.md` | Confirmed all 10 new Stitch folders have both `code.html` and `screen.png`; audited HTML rules; rewrote `DESIGN_NOTES.md` (no code changed) | Pass |
| 2026-12-28 | 2.11b | `static/fonts/*.woff2`, `.streamlit/config.toml`, `src/muletrace/ui/{theme,formatting}.py`, `README.md` | Local static font probe HTTP `200` (`14404` bytes); formatting assertions OK; `pytest -q` (`24 passed in 1.78s`); `check_secrets.py` clean | Pass |
| 2026-12-28 | 2.11c | `src/muletrace/ui/components.py` | `AppTest` confirmed `app.py` + 4/4 pages OK with `mt-demo-chip` and Rule 7 footer; `pytest -q` (`24 passed in 2.58s`); `check_secrets.py` clean | Pass |
| 2026-12-28 | 2.11d–2.11i | `src/muletrace/ui/{components,graph_view,transaction_trail}.py`, `pages/1..4_*.py` | Restyled shared components (Phosphor SVGs, full-border `hint_banner`, empty/error/skeleton states), all 4 pages, dark `#131209` pyvis graph with base64 Geist Mono, flat dark Plotly charts | Pass |
| 2026-12-28 | 2.11j | `scripts/audit_ui.py`, `PLAN.md` | `audit_ui.py` (`0 findings`), `check_secrets.py` (`0 findings`), `pytest -q` (`24 passed in 2.01s`), all `AppTest` flows + offline graph HTML (`707.7 KB`) verified | Pass |
| 2026-12-28 | UI Fix | `src/muletrace/ui/{theme,components}.py`, `pages/4_Model_Performance.py` | Fixed centering (1184px), top chip clipping, Manrope/Geist Mono `!important`, 24/32 title & 36/40 KPI sizes, borderless 256px sidebar + 4 Phosphor SVG mask icons, equal-height matrix + pure HTML bar chart card, 7-pattern honest test-split list, 48px hard-case rows (left-aligned Result); `audit_ui.py` (`0 findings`), `AppTest` OK | Pass |
| 2026-12-29 | 4.1 | `README.md`, `tests/test_rules.py`, `PLAN.md` | Updated `README.md` (`labels.csv` synthetic note + 4 absent test-split patterns note); added 4 handmade absent-pattern rule tests (`7/7` pass in `test_rules.py`); fresh Python 3.11.9 venv (`tmp\fresh_venv`) installed `requirements.txt` cleanly, `precompute.py` (76.05s), `pytest` (28/28 passed), `audit_ui.py` (`0 findings`), `streamlit run app.py` (`/_stcore/health` `200 ok`, `/app/static/fonts/manrope-400.woff2` `200`), `check_secrets.py` (`0 findings`) | Pass |
| 2026-12-29 | 4.2 | `PLAN.md` | `check_secrets.py` (`0 findings`), `git check-ignore .env` (`.env`), `git ls-files` confirmed `data/`, `artifacts/`, `static/fonts/`, `.streamlit/config.toml` tracked and `.env` excluded; user pushed `master` (`e0da089`) to `https://github.com/Pratik-ovhal/MuleTrace.git` | Pass |
| 2026-12-29 | 4.3 | `src/muletrace/ui/theme.py`, `PLAN.md` | Live URL `https://muletrace-incursion.streamlit.app/` smoke-tested across all 4 pages; `/app/static/fonts/` failed on Cloud (OTS HTML fallback), so switched to cached base64 `@font-face` woff2 embedding (`_build_font_face_css`); re-verified live URL after hard reload with 0 OTS/font errors and all 4 pages OK | Pass |
| 2026-12-29 | 4.4 | `DEMO_SCRIPT.md`, `PLAN.md` | Verified all demo IDs (`ACC001600`, `ACC007329`, `ACC005273`, `TXN000093898`) and test-split `metrics.json` numbers against artifacts and `AppTest`; `pytest -q` (`28 passed`), `check_secrets.py` (`0 findings`); ticked Phase 4 & Section 8 final checklist | Pass |
| 2026-12-29 | 5.1–5.3 | `src/muletrace/exports.py`, `src/muletrace/ui/transaction_trail.py`, `tests/test_bonus_exports.py`, `PLAN.md` | Implemented chronological fund-flow replay slider, deterministic template case summary + preview + download button, and CSV + GraphML network exports; `pytest -v` (`32 passed in 6.15s`), `audit_ui.py` (`0 findings`), `check_secrets.py` (`0 findings`) | Pass |
