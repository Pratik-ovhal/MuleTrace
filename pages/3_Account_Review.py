"""Account Review page — single-account search, summary, transactions, and trail (PLAN.md Step 2.8)."""

from __future__ import annotations

import html

import streamlit as st

from muletrace.ui.components import (
    render_footer,
    render_page_header,
    render_reason_list,
    render_top_bar,
    risk_badge_html,
)
from muletrace.ui.data_cache import get_accounts, get_reasons, get_scores
from muletrace.ui.theme import COLORS
from muletrace.ui.transaction_trail import (
    cached_account_transactions,
    inject_green_form_button_css,
    render_money_trail_panel,
    render_transactions_table,
)

inject_green_form_button_css()
render_top_bar(search_key="review_search")

accounts_df = get_accounts()
scores_df = get_scores()
reasons_map = get_reasons()

valid_accounts = set(accounts_df["account_id"].astype(str).str.upper().tolist())
score_lookup = scores_df.set_index(scores_df["account_id"].astype(str))

# Initialize page-specific session state (strictly empty on fresh manual open)
state_defaults = {
    "review_account": "",
    "review_account_not_found": False,
    "review_txns_df": None,
    "review_selected_txn": None,
    "review_table_version": 0,
}
for key, val in state_defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val


def _run_review(raw_account_id: str) -> None:
    cleaned = str(raw_account_id or "").strip().upper()
    st.session_state["review_selected_txn"] = None
    st.session_state["review_table_version"] += 1

    if not cleaned:
        st.session_state["review_account"] = ""
        st.session_state["review_account_not_found"] = False
        st.session_state["review_txns_df"] = None
        return

    if cleaned not in valid_accounts:
        st.session_state["review_account"] = cleaned
        st.session_state["review_account_not_found"] = True
        st.session_state["review_txns_df"] = None
        return

    st.session_state["review_account"] = cleaned
    st.session_state["review_account_not_found"] = False
    st.session_state["review_txns_df"] = cached_account_transactions(
        account_id=cleaned,
        date_from_str="",
        date_to_str="",
        min_amount=None,
        max_amount=None,
        direction="All",
    )


# One-time handoff from Alerts "Review" button (or Trace "Open account review")
prefill_account = st.session_state.pop("review_prefill_account", None)
if prefill_account is not None:
    prefill_clean = str(prefill_account).strip().upper()
    st.session_state["review_account_input"] = prefill_clean
    _run_review(prefill_clean)

render_page_header(
    "Account review",
    "Review one account's risk summary, transaction history, and money trail",
)

# Search form (Enter submits, green "Review" button)
with st.form("review_search_form", clear_on_submit=False):
    s_col, b_col = st.columns([6.5, 1.5], vertical_alignment="bottom")
    with s_col:
        account_raw = st.text_input(
            "Account ID",
            placeholder="e.g. ACC004128",
            key="review_account_input",
        )
    with b_col:
        review_submitted = st.form_submit_button("Review", width="stretch")

if review_submitted:
    if not str(account_raw or "").strip():
        _run_review("")
        st.warning("Enter an account ID to review")
    else:
        _run_review(account_raw)

# Display state
reviewed_acc = st.session_state.get("review_account", "")
not_found = bool(st.session_state.get("review_account_not_found", False))
txns_df = st.session_state.get("review_txns_df")

if not reviewed_acc:
    st.info("Enter an account ID above and press Review to inspect it")
    render_footer()
    st.stop()

if not_found:
    st.error("Account not found in the data")
    render_footer()
    st.stop()

# 1. Heading
st.markdown(
    f'<h2 style="font-size:20px;font-weight:500;color:{COLORS["text_primary"]};margin:16px 0 12px 0;">'
    f'Account <span class="mt-mono">{html.escape(reviewed_acc)}</span></h2>',
    unsafe_allow_html=True,
)

# 2. Compact summary card (final score, risk band badge, flagged yes/no, top 3 reasons)
if reviewed_acc in score_lookup.index:
    s_row = score_lookup.loc[reviewed_acc]
    final_score = int(s_row["final_score"])
    band = str(s_row["band"])
    flagged_txt = "Yes" if int(s_row["flagged"]) == 1 else "No"
    top_reasons = list((reasons_map.get(reviewed_acc, {}).get("reasons") or [])[:3])

    card_html = (
        f'<div class="mt-card">'
        f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;'
        f'padding-bottom:12px;margin-bottom:12px;border-bottom:1px solid {COLORS["hairline"]};">'
        f'<div style="display:flex;align-items:baseline;gap:16px;">'
        f'<div><div style="font-size:12px;color:{COLORS["text_muted"]};">Final score</div>'
        f'<div class="mt-mono" style="font-size:28px;font-weight:500;color:{COLORS["text_primary"]};line-height:1.15;">{final_score} / 100</div></div>'
        f'<div><div style="font-size:12px;color:{COLORS["text_muted"]};">Flagged</div>'
        f'<div style="font-size:15px;font-weight:500;color:{COLORS["text_primary"]};margin-top:4px;">{flagged_txt}</div></div>'
        f'</div>'
        f'{risk_badge_html(band)}'
        f'</div>'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)
    if top_reasons:
        render_reason_list(top_reasons, band=band)
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

# 3. All transactions table (newest first, no filters, single-row selection)
table_key = f"review_txn_table_{st.session_state['review_table_version']}"
selected_txn_id = render_transactions_table(
    txns_df=txns_df,
    heading="All transactions",
    table_key=table_key,
    empty_message="No transactions found for this account",
)
st.session_state["review_selected_txn"] = selected_txn_id

if txns_df is None or txns_df.empty:
    render_footer()
    st.stop()

# 4. Hint or 5. Money trail
if not selected_txn_id:
    st.caption("Select a transaction to see its money trail.")
    render_footer()
    st.stop()

render_money_trail_panel(
    selected_txn_id=selected_txn_id,
    state_prefix="review",
    show_open_review_button=False,
)

render_footer()
