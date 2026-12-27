# MuleTrace — Design Notes

> Reference extracted from the Google Stitch exports in `design/` for Step 0.1.
> **Missing component files note:** `design/muletrace_design_system.md` references `@components/badge.html`, `@components/button.html`, `@components/card.html`, and `@components/table.html`, which are not present in `design/`. As decided, we will **not** create those files; all styles are taken directly from each screen's `code.html` and `screen.png`.

---

## 1. File-to-Screen Mapping

| File | Screen / Purpose |
|---|---|
| `design/muletrace_design_system.md` | Global design system (palette, typography, spacing, radii, voice rules) |
| `design/muletrace_alerts/code.html` & `screen.png` | **Alerts** — proactive alert queue, 4 KPI cards, filters, pattern bar chart |
| `design/muletrace_trace_a_complaint/code.html` & `screen.png` | **Trace a Complaint** (hero screen) — complaint form, money trail network graph, transfer timeline, flag explanation panel |
| `design/muletrace_account_review/code.html` & `screen.png` | **Account Review** — side-by-side comparison (flagged vs. local shop), signal strength chart, last 8 transactions table |
| `design/muletrace_model_performance/code.html` & `screen.png` | **Model Performance** — evaluation metric cards, 2×2 confusion matrix, Rules-only vs. Rules+ML comparison, hard-cases table |

---

## 2. Global Style Tokens

### Colors
| Token | Hex | Usage |
|---|---|---|
| `navy` | `#12172B` | Persistent left sidebar, headings, primary dark button |
| `on-navy` | `#FFFFFF` | Sidebar title, active nav text |
| `sidebar-active` | `#2B2F45` | Active nav pill, logo box background, sidebar dividers |
| `sidebar-muted` | `#A6AAC4` | Inactive nav links, subtitle text |
| `action-green` | `#1F8A3F` | Primary CTA buttons, LOW risk borders/bars, synthetic badge dot |
| `on-action-green` | `#090909` | Design token text on action-green (check contrast in Streamlit) |
| `safe-container` | `#E6F5EA` | LOW risk badge & confusion matrix safe cells |
| `on-safe-container` | `#003913` | Text inside safe containers |
| `gold` | `#C9A227` | Active nav icons, brand icon, warning accents |
| `gold-container` | `#FFEFCE` | Sidebar alert count pill, info pill background |
| `on-gold-container` | `#3D2E00` | Text inside gold containers |
| `risk-high` | `#D9402B` | HIGH risk border, bars, icons |
| `risk-high-container` | `#FFEDEA` | HIGH risk badge & missed-mule cell fill |
| `on-risk-high-container` | `#690005` | Text inside HIGH risk containers |
| `risk-medium` | `#E8A33D` | MEDIUM risk border, bars |
| `risk-medium-container` | `#FFF4DF` | MEDIUM risk badge & false-alert cell fill |
| `on-risk-medium-container` | `#3D2E00` | Text inside MEDIUM risk containers |
| `light-background` | `#F4F5F8` | Main app workspace canvas |
| `light-surface` | `#FFFFFF` | Cards, top bar, footer, inputs |
| `light-surface-variant` | `#F0F1F4` | Table headers, pill backgrounds, bar tracks |
| `light-on-surface-variant` | `#44474A` | Secondary body copy, table headers, subtitles |
| `light-outline` | `#75777A` | Normal node stroke, rule-only bar color |
| `light-outline-variant` | `#E1E2E5` | Card borders, dividers, input borders |

**Graph-specific colors (from Trace a Complaint SVG):**
- Victim node: fill `#DBEAFE`, stroke `#2563EB`, text `#1E3A8A`
- Shared device node (square): fill `#CCFBF1`, stroke `#0D9488`, text `#115E59` / `#0F766E`, dashed teal link `#0D9488` (`stroke-dasharray: 5,4`)
- High-risk node: fill `#FFEDEA`, stroke `#D9402B`, text `#690005`
- Medium-risk node: fill `#FFF4DF`, stroke `#E8A33D`, text `#3D2E00`
- Normal / Low-risk node: fill `#F0F1F4`, stroke `#75777A`, text `#12172B`

### Typography
- **Primary font:** `Inter` (weights 400, 600, 700), with `tabular-nums` for numbers.
- **Monospace font:** `Source Code Pro` (weight 500) for account IDs (`ACC004128`), transaction IDs, timestamps, and risk scores.
- **Scale:**
  - `display-lg`: 36px / 42px, bold, -0.5px tracking (KPI numbers)
  - `headline-lg`: 24px / 30px, semibold, -0.25px tracking (page titles)
  - `headline-md`: 18px / 24px, semibold (card/section titles)
  - `title-md`: 15px / 22px, semibold
  - `body-md`: 14px / 20px, regular
  - `body-sm`: 13px / 18px, regular
  - `label-lg`: 14px / 20px, semibold
  - `label-md`: 12px / 16px, semibold, 0.2px tracking
  - `label-sm`: 12px / 14px, semibold, 0.4px tracking
  - `mono-md`: 13px / 18px, medium
- *Note on fonts at runtime:* PLAN.md Rule 6 specifies no network calls at runtime. Google Fonts `<link>` tags are in the Stitch HTML; in Streamlit we should use `Inter, system-ui, -apple-system, sans-serif` and `'Source Code Pro', ui-monospace, monospace` fallback stack (no external CDN dependency required).

### Layout, Spacing & Corner Radius
- **Shell:** Fixed `240px` (`w-60`) left navy sidebar + fluid main area with sticky `64px` top bar (`#FFFFFF`, `1px` bottom border `#E1E2E5`).
- **Spacing scale:** `4px` (`xs`), `8px` (`sm`), `16px` (`md`), `24px` (`lg`, page margin), `32px` (`xl`).
- **Corner radius:** `4px` (`sm`, compact badges/buttons), `8px` (`DEFAULT`/`md`, cards, inputs, panels), `12px` (`lg`), `9999px` (`full`, pills, dot indicators, progress tracks).
- **Elevation:** `1px solid #E1E2E5` border + subtle shadow `0 1px 2px rgba(18, 23, 43, 0.04)`. No gradients, glassmorphism, or heavy drop shadows.
- **Motion:** `100ms ease-out` for hover/state changes; `200ms cubic-bezier(0.2, 0, 0, 1)` for surface enter.

### Global Shell Elements
- **Sidebar brand:** Gold `hub` icon in `#2B2F45` square + `MuleTrace` / `Fraud Operations`.
- **Sidebar navigation items (4):**
  1. `Alerts` (with numeric badge pill in `#FFEFCE` showing live open alert count)
  2. `Trace a Complaint`
  3. `Account Review`
  4. `Model Performance`
- **Sidebar footer:** `Regional Desk · Mumbai` / `R. Deshmukh (Analyst)`.
- **Top bar:** Search box (`Search Account ID (e.g. ACC004128)`) on left; pill badge on right with green dot + `Demo: synthetic data`.
- **Page footer (mandatory wording per PLAN.md Rule 7):**
  - Left: `"Alerts indicate potential risk for human review, not proof of wrongdoing."`
  - Right: `"Synthetic dataset · Amounts in INR (₹)"`

---

## 3. Per-Screen Component Lists & Wording

### Screen 1: Alerts (`design/muletrace_alerts/`)
- **Heading:** `Alerts — Potential Mule Activity`
- **Subtitle:** `Accounts flagged for review by pass-through velocity and linked-hop patterns.`
- **Header actions:** `Export Queue` button (CSV download of filtered queue), `Trace a Complaint` primary green CTA button.
- **4 KPI cards:**
  1. `ACCOUNTS MONITORED` — total accounts (`Active retail & MSME A/Cs`)
  2. `OPEN ALERTS` — flagged count (`Flagged for human review`)
  3. `HIGH RISK` — high-risk count (`Score 70–100 · Priority triage` — see Differences)
  4. `CLEARED TODAY` — count from `st.session_state`, starting at `0` (`Reviewed & marked not flagged`)
- **Filter bar:** `Risk level` dropdown, `Pattern` (detected top signal) dropdown, search by Account ID (note: `Date range` and `Detection mode` removed per decision).
- **Alert Queue table:** Header shows `Showing X of Y alerts · Sorted by risk score`. Columns: `Account ID`, `Risk score` (number + horizontal bar), `Risk level` (badge `HIGH · 94/100`), `Pattern detected` (pill), `Top reason`, `Connected`, `Last activity`, `Action` (`Review` button).
- **Bottom card:** `Alerts by pattern` horizontal bar breakdown across detected top signals.

### Screen 2: Trace a Complaint (`design/muletrace_trace_a_complaint/`)
- **Heading:** `Trace a Complaint`
- **Subtitle:** `Follow reported funds across connected accounts and shared device links for human review.`
- **Top-right badge (mockup):** `Complaint Ref: CMP-2026-0891`
- **3-column workspace (`3 / 6 / 3` grid):**
  - **Left column:**
    - `Victim complaint` form: `Victim account ID`, `Transaction ID`, `Amount lost`, `Date and time`, green button `Trace the money`.
    - `Accounts in the trail` list with count badge; each row shows `account_id`, role/hop label, and risk badge (`HIGH 91`, `MED 68`, `LOW 22`).
  - **Center column:**
    - `Money Trail Network` card: subtitle `Click any account node to inspect flag reasons`, zoom controls (`-`, `100%`, `+`, `Reset`), interactive graph (implemented with `pyvis`, physics off, hierarchical left-to-right, `cdn_resources="in_line"`, max 40 nodes), legend strip (`Victim`, `High risk`, `Medium risk`, `Normal`, `Shared device (dashed link)`).
    - `Transfer Timeline` strip: header + elapsed summary (`Total elapsed: X min across Y hops`), horizontal hop cards with timestamp, INR amount + `(+Xm)`, and `From → To`.
  - **Right column:**
    - `Why this was flagged` card: selected `account_id`, status pill (`Flagged for review` / `Not flagged`), score box (`91/100` + `HIGH` badge), bulleted plain-language reasons with icons, and two buttons: `Mark for investigation` (dark navy) and `Mark as cleared` (outlined secondary). Both stored in `st.session_state`.

### Screen 3: Account Review (`design/muletrace_account_review/`)
- **Heading:** `Account Review`
- **Subtitle:** `Compare a flagged pass-through account against a normal high-volume merchant account.`
- **Top-right pill:** `Illustrative example on synthetic data`
- **Side-by-side comparison cards (2 columns):**
  - Left: default top flagged account (`Flagged for review`, `score/100 · HIGH`, account ID, age/type, summary sentence, 3 mini metrics: `Median hold`, `Unique senders`, `Shared devices`).
  - Right: default busy shop that is not flagged (`Not flagged`, `score/100 · LOW`, account ID, age/type, summary sentence, 3 mini metrics).
  - Account pickers to compare any account ID from the dataset.
- **Signal Strength Comparison card:** Grouped horizontal bar chart comparing the two accounts across signals (rendered via `plotly`), legend showing both accounts and scores.
- **Last 8 Transactions card:** Toggle/tabs between the two compared accounts; table columns: `Time`, `Amount`, `Direction`, `Counterparty`, `Minutes until moved onward`.

### Screen 4: Model Performance (`design/muletrace_model_performance/`)
- **Heading:** `Model Performance`
- **Subtitle:** `Evaluation metrics for flagging potential mule accounts while minimising false alerts on normal activity.`
- **Top KPI row:** **4 cards** (per PLAN.md Step 2.5): `PRECISION`, `RECALL`, `FALSE-ALERT RATE`, and `F1` — all from `artifacts/metrics.json` (TEST split).
- **Middle 2-column split:**
  - Left: `Confusion Matrix (2×2)` (`Predicted: Flagged` / `Predicted: Cleared` vs `Actual: Mule` / `Actual: Normal`), with tinted cells (`True mule`, `Missed mule`, `False alert`, `Correctly cleared`).
  - Right: `Rule-based only vs Rules + ML model` grouped horizontal comparison bars for Precision, Recall, and False-alert rate (plus F1/PR-AUC if useful).
- **Bottom table:** `Hard cases handled correctly` (`Category`, `Why not flagged`, `Flagged / Total`) for busy shops, payroll employers, landlords forwarding rent, and family shared devices — all from `metrics.json`.
- **Per-pattern recall:** Included per PLAN.md Step 2.5 (from `metrics.json`).
- **Footnote:** Evaluated on synthetic labelled dataset (TEST split only). Not real UPI data.

---

## 4. Differences (PLAN.md vs. Stitch Design)

| # | Area | Stitch Design | PLAN.md | Status / Choice |
|---|---|---|---|---|
| 1 | Global footer text | `"Alerts indicate potential risk for human review."` | `"Alerts indicate potential risk for human review, not proof of wrongdoing."` (Rule 7) | **Decided:** follow PLAN.md Rule 7 (full sentence). |
| 2 | Missing `@components/*.html` | Referenced in `muletrace_design_system.md` | Not mentioned | **Decided:** do not create; use styles from screen HTML/PNGs. |
| 3 | Alerts — `Cleared today` KPI | Hardcoded `7` | `st.session_state` demo disposition | **Decided:** real count from `st.session_state`, starting at `0`. |
| 4 | Alerts — `Date range` & `Detection mode` | Present in filter bar | Only risk level, pattern, search | **Decided:** skip both (Alerts is proactive view). |
| 5 | Alerts — `Export Queue` button | Present in header | Not listed originally | **Decided:** keep as `st.download_button` exporting filtered alerts CSV. |
| 6 | Model Performance — KPI card count | 3 cards (no F1) | 4 cards (includes F1) | **Decided:** 4 cards including F1. |
| 7 | Risk band thresholds | Alerts HTML says `HIGH (80–100)`, `MEDIUM (50–79)`, `LOW (0–49)` | `HIGH >= 70`, `MEDIUM 40–69`, `LOW < 40` (Section 4.4) | **Follow PLAN.md** (70 / 40 cutoffs). |
| 8 | Alerts — `Complaint Ref` badge | Trace page shows static `CMP-2026-0891` | No complaint ref column in data | **Propose:** omit or derive dynamically from the traced `txn_id` (ask before Step 2.3). |
| 9 | Sidebar analyst identity | `Regional Desk · Mumbai` / `R. Deshmukh (Analyst)` | Not specified | **Propose:** keep as static UI label or replace with `Team HyperNode · Demo Desk` (ask before Step 2.1). |
| 10 | Model Performance — `Per-pattern recall` & `Latency` | Not shown in Stitch PNG | Required by PLAN.md Section 4.6 & Step 2.5 | **Follow PLAN.md:** add compact cards/table matching Stitch card styling. |
| 11 | Alerts table — `Last activity` column | Shows relative time (`12 min ago`) | Data is fixed (5 Jan – 18 Feb 2025) | **Propose:** show actual latest timestamp string from data (e.g. `18 Feb 2025, 14:32`) since synthetic dates are static. |
| 12 | External Google Fonts / Tailwind CDN | Linked via `https://fonts.googleapis.com` & `cdn.tailwindcss.com` | Rule 6: no network calls at runtime | **Follow PLAN.md:** use local CSS with safe system font fallbacks; `pyvis` uses `cdn_resources="in_line"`. |
| 13 | Hardcoded example IDs (`ACC004128`, `ACC001905`, etc.) | Placeholder IDs in HTML | Rule 8: never hardcode results | **Follow PLAN.md:** all IDs, scores, counts, and timestamps loaded dynamically from `data/` and `artifacts/`. |
| 14 | Trace a Complaint — input flow | Left sidebar form with `Transaction ID`, `Amount lost`, and `Date and time` pre-filled | Step 2.7 replaces it with a 3-stage flow: **Search** (`Victim account ID` + collapsed `Optional filters`) → **Transactions** (selectable table) → **Money trail** (graph only after selecting a row) | **Decided:** follow Step 2.7 flow; keep Stitch look (colours, cards, fonts, graph styling). |
| 15 | Account Review — layout & flow | Side-by-side comparison of two accounts, signal-strength chart, and last 8 transactions | Step 2.8 replaces it with single-account search (or direct handoff from Alerts `Review`) → compact summary card → all transactions table → money trail on row selection (no second account, no chart, no all-accounts dropdown) | **Decided:** follow Step 2.8 flow; keep Stitch look (colours, cards, fonts, graph styling). |
| 16 | Top bar — global account search | Stitch shows a global `"Search Account ID"` input in the top bar on every screen | Intentionally removed in Step 2.9 (Trace a Complaint and Account Review each have their own field; Alerts keeps its account ID filter inside the filter bar) | **Decided:** top bar shows only the right-aligned `"Demo: synthetic data"` indicator. |
| 17 | Sidebar layout & transaction hint banner | Stitch shows an alert count pill and analyst footer in the sidebar, and subtle inline hints | Step 2.10 moves the MuleTrace brand to the very top above the 4 links (`position="hidden"` + `st.page_link`), removes the sidebar alert counter and team text, and adds an eye-catching `hint_banner()` callout above the transactions table (swaps to a green success banner on row selection) | **Decided:** follow Step 2.10; keep Stitch colors/accents (`#0F766E` / `#166534`). |
