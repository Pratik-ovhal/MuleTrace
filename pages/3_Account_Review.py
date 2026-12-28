"""Account Review page — 3 states in dark theme (Phase 2B, Step 2.11g).

States:
  1. Empty first view ("Choose an account to review")
  2. Not found error ("Account not found in the data. Check the ID and try again.")
  3. Valid account reviewed (summary card + 3 reason tiles + all transactions + trail)
"""

from __future__ import annotations

import html

import streamlit as st

from muletrace.ui.components import (
    render_empty_state,
    render_footer,
    render_inline_error,
    render_page_header,
    render_reason_tiles,
    render_top_bar,
    risk_badge_html,
    score_bar_html,
)
from muletrace.ui.data_cache import get_accounts, get_reasons, get_scores
from muletrace.ui.transaction_trail import (
    cached_account_transactions,
    render_money_trail_panel,
    render_transactions_table,
)

render_top_bar()

accounts_df = get_accounts()
scores_df = get_scores()
reasons_map = get_reasons()

valid_accounts = set(accounts_df["account_id"].astype(str).str.upper().tolist())
score_lookup = scores_df.set_index(scores_df["account_id"].astype(str))

# Page specific session state (strictly empty on fresh manual open)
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


# One time handoff from Alerts "Review" button (or Trace "Open account review")
prefill_account = st.session_state.pop("review_prefill_account", None)
if prefill_account is not None:
    prefill_clean = str(prefill_account).strip().upper()
    st.session_state["review_account_input"] = prefill_clean
    _run_review(prefill_clean)

render_page_header(
    "Account review",
    "Look up one account, see every transaction, then follow any payment.",
)

# Search form (Enter submits, teal primary Review button)
with st.form("review_search_form", clear_on_submit=False):
    s_col, b_col = st.columns([6.5, 1.5], vertical_alignment="bottom")
    with s_col:
        account_raw = st.text_input(
            "Account ID",
            placeholder="For example ACC004128",
            key="review_account_input",
        )
    with b_col:
        review_submitted = st.form_submit_button("Review", width="stretch")

if review_submitted:
    if not str(account_raw or "").strip():
        _run_review("")
        st.warning("Enter an account ID to review.")
    else:
        _run_review(account_raw)

reviewed_acc = st.session_state.get("review_account", "")
not_found = bool(st.session_state.get("review_account_not_found", False))
txns_df = st.session_state.get("review_txns_df")

# State 1: Empty first view
if not reviewed_acc:
    render_empty_state(
        title="Choose an account to review",
        subtitle="Enter an account ID to see its risk score, the reasons behind it, and every payment it made or received.",
        icon="account",
    )
    render_footer()
    st.stop()

# State 2: Not found error
if not_found:
    render_inline_error("Account not found in the data. Check the ID and try again.")
    render_footer()
    st.stop()

# State 3: Valid account reviewed
if reviewed_acc in score_lookup.index:
    s_row = score_lookup.loc[reviewed_acc]
    final_score = int(s_row["final_score"])
    band = str(s_row["band"])
    flagged_txt = "Flagged for review" if int(s_row["flagged"]) == 1 else "Not flagged"
    top_reasons = list((reasons_map.get(reviewed_acc, {}).get("reasons") or [])[:3])

    st.markdown(
        f'<div class="mt-card">'
        f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:16px;margin-bottom:16px;">'
        f'<div style="display:flex;flex-wrap:wrap;align-items:center;gap:12px;">'
        f'<span class="mt-mono heading-5" style="color:var(--mt-ink-primary);">{html.escape(reviewed_acc)}</span>'
        f'{risk_badge_html(band)}'
        f'<span class="mt-chip">{html.escape(flagged_txt)}</span>'
        f'</div>'
        f'<div style="display:flex;align-items:center;gap:12px;">'
        f'<span class="caption-5" style="color:var(--mt-ink-subtle);">Risk score</span>'
        f'{score_bar_html(final_score, band)}'
        f'</div>'
        f'</div>'
        f'<div class="mt-rule" style="margin-bottom:16px;"></div>'
        f'<div class="caption-5" style="color:var(--mt-ink-subtle);margin-bottom:8px;">Top reasons</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    if top_reasons:
        render_reason_tiles(top_reasons, band=band)
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

table_key = f"review_txn_table_{st.session_state['review_table_version']}"
selected_txn_id = render_transactions_table(
    txns_df=txns_df,
    heading="All transactions",
    table_key=table_key,
    empty_message="No transactions found for this account.",
)
st.session_state["review_selected_txn"] = selected_txn_id

if txns_df is None or txns_df.empty or not selected_txn_id:
    render_footer()
    st.stop()

render_money_trail_panel(
    selected_txn_id=selected_txn_id,
    state_prefix="review",
    show_open_review_button=False,
)

render_footer()
