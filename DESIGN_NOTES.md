# MuleTrace — Design Notes (New Dark Design System)

> Rewritten in **Step 2.11a** from the replaced `design/` folder (10 screen folders + `muletrace_design_system.md`).
> **Conflict rule:** The new design decides **appearance** (colours, fonts, spacing, radius, layout, component states). `PLAN.md` decides **behaviour** (data, logic, scoring, flows, wording rules, scope, security).
> **Missing component files note:** `design/muletrace_design_system.md` mentions `@components/*.html`, which are not present in `design/`. Styles are taken directly from `design/component_states/` and each screen's `code.html` / `screen.png`.

---

## 1. Design Folder → App Page / State Mapping

All 10 folders were verified to contain both `code.html` and `screen.png`:

| Design folder | Files present | App page / state |
|---|---|---|
| `design/alerts/` | `code.html`, `screen.png` | `pages/1_Alerts.py` — loaded state (4 KPI cards, filter row, alert queue table, `Alerts by pattern` horizontal bars) |
| `design/alerts_loading/` | `code.html`, `screen.png` | `pages/1_Alerts.py` — loading skeleton state (flat `#272727` placeholder bars) |
| `design/trace_a_complaint/` | `code.html`, `screen.png` | `pages/2_Trace_a_Complaint.py` — Stage 1 empty first view (search form + `"No account traced yet"` 3-step empty card) |
| `design/trace_a_complaint_transactions/` | `code.html`, `screen.png` | `pages/2_Trace_a_Complaint.py` — Stage 2 account traced, optional filters expanded, `info` hint banner, selectable transactions table |
| `design/trace_a_complaint_money_trail/` | `code.html`, `screen.png` | `pages/2_Trace_a_Complaint.py` — Stage 3 transaction selected, `success` hint banner, graph (`#131209`), inspection panel, hop timeline |
| `design/account_review/` | `code.html`, `screen.png` | `pages/3_Account_Review.py` — valid account reviewed (summary card with 3 reason tiles, `info` hint banner, all transactions table) |
| `design/account_review_empty/` | `code.html`, `screen.png` | `pages/3_Account_Review.py` — empty first view (single Account ID form + `"Choose an account to review"` empty card) |
| `design/account_review_not_found/` | `code.html`, `screen.png` | `pages/3_Account_Review.py` — error state (`#FF6B6B` input border + inline `"Account not found in the data. Check the ID and try again."`) |
| `design/model_performance/` | `code.html`, `screen.png` | `pages/4_Model_Performance.py` — 4 KPI cards, 2×2 confusion matrix, `Rules only vs rules plus ML` vertical bar chart, `Recall by pattern` bars, `Hard cases handled correctly` table |
| `design/component_states/` | `code.html`, `screen.png` | Reference sheet for buttons (primary/secondary × 5 states), inputs (4 states), table rows (default/hover/selected), hint banners (2 states), risk badges, checkboxes |

---

## 2. Extracted Design Tokens

### Colours (flat dark theme, zero gradients)
| Role / CSS token | Hex | Usage |
|---|---|---|
| `primary` | `#3AA6A0` | Primary buttons (`Trace`, `Review`, `Mark for investigation`), victim graph node, chart bars, hint banner icon square & border, selected checkbox |
| `on-primary` | `#000000` | Text/icons on `#3AA6A0` fills |
| `accent-text` | `#6CCFC8` | Active sidebar nav link text & icon, victim account ID in timeline |
| `surface-sidebar` | `#000000` | Left navigation rail (256 px desktop) |
| `surface` | `#181818` | Main page background |
| `surface-card` | `#1F1F1F` | Cards, form panels, tables, chart containers |
| `surface-raised` | `#272727` | Hover states, selected rows, text inputs, active nav row, skeleton bars |
| `surface-chip` | `#313131` | Chips, chart bar tracks, subtle pills |
| `surface-graph` | `#131209` | Money trail network graph canvas |
| `border-card` | `#313131` | Full-perimeter 1 px card borders |
| `border-input` | `#4A4A4A` | Full-perimeter 1 px input & secondary button borders |
| `ink-primary` | `#F5F5F5` | Headings, primary text, IDs, amounts |
| `ink-secondary` | `#C8C8C8` | Body copy, inactive nav labels, secondary values |
| `ink-subtle` | `#8F8F8F` | Captions, table column headers, muted metadata, footer |
| `risk-high` | `#FF6B6B` | High risk badge/icon/bar, error input border & message |
| `risk-medium` | `#F5B544` | Medium risk badge/icon/bar |
| `risk-low` | `#5FD3A0` | Low risk badge/icon/bar, success hint banner border & icon square, cleared checkmarks |

### Typography (self-hosted woff2 in `static/fonts/`, no Google Fonts at runtime)
- **Primary font:** `Manrope` (weights `400`, `500`, `600`) — all UI text, headings, tables, buttons, labels.
- **Monospace font:** `Geist Mono` (weights `400`, `500`) — ONLY for account IDs (`ACC004128`), transaction IDs (`TXN000044643`), monetary amounts (`₹1,38,420`), score figures, and graph edge labels.
- **Fallbacks:** `system-ui, sans-serif` and `ui-monospace, monospace`.
- **Forbidden:** `Inter`, `Roboto`, `Arial`, `Helvetica`, `Open Sans`, italics, weights above `600` (`bold`/`extrabold`/`black`).
- **Named text styles:**
  - `heading-3`: 36 / 40, weight 600 (mobile 32 / 36)
  - `heading-5`: 24 / 32, weight 600
  - `heading-6`: 20 / 28, weight 600
  - `title-2`: 18 / 28, weight 500
  - `title-3`: 16 / 24, weight 500
  - `title-4`: 14 / 20, weight 500
  - `body-4`: 14 / 20, weight 600
  - `body-5`: 14 / 20, weight 500
  - `body-6`: 14 / 20, weight 400
  - `button-md`: 16 / 24, weight 600
  - `button-sm`: 14 / 20, weight 600
  - `caption-3`: 12 / 16, weight 600
  - `caption-5`: 12 / 16, weight 400

### Spacing, Radius & Motion
- **Strict spacing scale:** `0, 2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96` px.
  - Sidebar width: `256 px`
  - Page padding: `32 px`
  - Card padding: `24 px`, card gaps: `16 px` or `24 px`, section gaps: `32 px`
  - Main buttons: `8 px` vertical, `12 px` horizontal
  - Table rows: `48 px` tall
- **Corner radius:** Tailwind values only (`0, 2, 4, 6, 8, 12, 16, 24, full`).
  - Cards & hint banners: `16 px` (`rounded-2xl`)
  - Inputs, buttons, chips, icon squares: `8 px` (`rounded-lg`)
  - Risk badges: `full` (`9999px`)
- **Icons:** Phosphor only, single stroke weight (`1.5`), always paired with text for risk states.
- **Motion:** `cubic-bezier(0.22, 1, 0.36, 1)` — `300 ms` color/opacity, `500 ms` position, `scale(0.98)` pressed, respects `prefers-reduced-motion`.

### Display Formatting Rules (UI only; internal data unchanged)
- **No hyphens in visible UI text:**
  - `rapid_pass_through` → `Rapid pass through`
  - `fan_in` → `Fan in`
  - `fan_out` → `Fan out`
  - `ring` → `Money loop`
  - `new_account_burst` → `New account burst`
  - `shared_device` → `Shared device`
  - `layering` → `Layering`
  - `False-alert rate` → `False alert rate`
- **Dates:** `"18 Feb 2025, 13:42"` (display only).
- **Mandatory footer (PLAN.md Rule 7):** `"Alerts indicate potential risk for human review, not proof of wrongdoing."`

---

## 3. Display-Rule Audit of the Generated Design HTML

| Finding | Where found | Proposed fix |
|---|---|---|
| One-sided borders (`border-b`, `border-t`, `border-r`) | All 10 `code.html` files (80 occurrences total across sidebar, header, footer, table dividers) | Replace with full-perimeter `1 px` borders (`#313131`) or standalone `1 px` filled divider bars (`<div class="mt-rule"></div>`) — never `border-left/right/top/bottom` on cards |
| Google Fonts `<link>` tags | All 10 `code.html` files (2 links each) | Do NOT call Google Fonts at runtime; self-host `Manrope` (400/500/600) and `Geist Mono` (400/500) woff2 files in `static/fonts/` with `enableStaticServing = true` |
| Arbitrary pixel classes (`w-[256px]`, `h-[420px]`, `w-[180px]`, etc.) | Multiple `code.html` files (mainly skeleton widths in `alerts_loading`) | Replace with `%` widths or strict scale values (`0, 2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96`) |
| Gradients / Material icons / banned fonts / weights > 600 / italics / extra hexes / visible hyphens | Checked across all 10 `code.html` files | **0 violations found** — generated HTML is already clean on all of these |

---

## 4. Differences (New Design vs. PLAN.md Behaviour — Decided)

| # | Area | New Stitch Design | PLAN.md / Display Rule | Decided Choice |
|---|---|---|---|---|
| 1 | Alerts — `Risk score` format | Shows `0.94` (0–1 float) | Integer `0–100` (`final_score`) per Section 4.4 | **Decided:** keep integer `0` to `100` (`final_score`). Never show `0.94`. |
| 2 | Alerts — `Last activity` format | Date only (`18 Feb 2025`) | Display rule specifies `"18 Feb 2025, 13:42"` | **Decided:** use full timestamp `"18 Feb 2025, 13:42"`. |
| 3 | Model Performance — metrics numbers | Mock placeholders (`0.94`, `0.83`, `0.88`, `0.8%`, `121`) | Rule 8: never hardcode metrics | **Decided:** always read from `artifacts/metrics.json` (TEST split). |
| 4 | Model Performance — `Rules only vs rules plus ML` bars | Shows 3 groups (`Precision`, `Recall`, `F1 score`), 4 KPI cards | Section 4.6 also tracks `PR AUC` | **Decided:** keep 4 KPI cards (`Precision`, `Recall`, `False alert rate`, `F1 score`) + 3-group comparison chart; show `"PR AUC on the test split: 0.xx"` (no hyphen) as one small `caption-5` line inside the comparison card. |
| 5 | Hint banner styling | Full 1 px border (`#3AA6A0` / `#5FD3A0`), filled icon square, **NO left-only bar** | Replaces Step 2.10's left-bar look | **Decided:** adopt new banner look; keep Step 2.10 wording. |
| 6 | Account not found wording | `"Account not found in the data. Check the ID and try again."` | Updated in PLAN.md Steps 2.7 & 2.8 | **Decided:** adopt `"Account not found in the data. Check the ID and try again."` |
| 7 | One-sided borders in generated HTML | 80 `border-t`/`border-b`/`border-r` occurrences | No single-side borders on cards | **Decided:** replace with full-perimeter `1 px` borders or standalone `1 px` filled divider bars (`.mt-rule`). |
| 8 | Google Fonts `<link>` tags in HTML | 2 external links per HTML file | Self-host, zero Google Fonts at runtime | **Decided:** serve `Manrope` (400/500/600) & `Geist Mono` (400/500) woff2 from `static/fonts/` with `enableStaticServing = true`; verify on Cloud in Step 4.3 (pre-approved fallback: cached base64 `@font-face` embedding). |
| 9 | Arbitrary pixel classes in HTML | `w-[256px]`, `h-[420px]`, skeleton widths | Strict spacing scale only | **Decided:** replace with `%` widths or strict scale tokens (`0, 2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96`). |

---

## 5. Streamlit Limitations & Alternatives

| Design feature | Streamlit limitation | Alternative used |
|---|---|---|
| Custom-styled selectable table rows (exact font, pill badges, checkbox tint, row hover `#272727`) | `st.dataframe` renders inside a canvas element; CSS cannot target individual cells, hover fills, or custom pill badges inside it | Keep `st.dataframe(on_select="rerun", selection_mode="single-row")` for checkbox selection on **Trace a complaint** and **Account review**; configure theme colors via `.streamlit/config.toml` and clean labels/widths via `st.column_config`. Use custom flat HTML table only on **Alerts** (where row checkboxes are not needed) |
| Exact Phosphor icon font inside `st.page_link` / native buttons | `st.page_link` and `st.button` accept only built-in Material icon strings or emoji | Render clean inline SVG Phosphor icons inside custom HTML cards/banners/badges/brand, and keep `st.page_link` text-only (no Material icons) |
| Native `border-left` / focus ring overrides on `st.date_input` & `st.number_input` | Streamlit wraps BaseWeb widgets in shadow/nested containers | Style outer inputs cleanly via `.streamlit/config.toml` dark theme + targeted CSS variable overrides |
| `pyvis` graph canvas loading `Geist Mono` inside iframe | `components.v1.html` runs in an isolated iframe | Use `"Geist Mono, ui-monospace, monospace"` fallback in `vis.js` edge labels; keep `cdn_resources="in_line"` and strip leftover CDN tags |
| `static/fonts/` static serving on Streamlit Community Cloud | Must be verified after deployment | Test `enableStaticServing = true` locally first; if Cloud blocks it, **stop and ask** before using any Google Fonts fallback |
