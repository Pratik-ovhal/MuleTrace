# MuleTrace — 3-Minute Live Demo Script

**Team:** HyperNode  
**Live App:** https://muletrace-incursion.streamlit.app/  
**Dataset:** Synthetic UPI/IMPS/NEFT banking dataset (`8,000` accounts, `110,711` transactions, `9,231` devices).

> **Framing note:** Never call any account a confirmed criminal. Every flagged account is for analyst review ("Alerts indicate potential risk for human review, not proof of wrongdoing.").

---

## 1. Alerts — Proactive Queue (0:00 – 0:40)

1. Open **Alerts** (`/`).
2. Point out the 4 KPI cards at the top:
   - **Accounts monitored:** `8,000`
   - **Open alerts:** `139` (at frozen threshold `34`)
   - **High risk:** `52`
   - **Cleared today:** `0` (updates live as an analyst clears rows)
3. Show the **Alerts by pattern** breakdown and the filter bar (risk band, pattern, account search, **Export queue** CSV).
4. Locate **`ACC001600`** at the top of the queue (Risk score `100`, `High`, pattern `Rapid pass through`) and click **Review**.

---

## 2. Account Review — Flagged Mule vs. Busy Shop (0:40 – 1:40)

1. **Flagged account (`ACC001600`)** — opens automatically from **Review**:
   - **Risk score:** `100` (`High`, `Flagged for review`)
   - **Top reasons:**
     - Forwarded 89% of incoming money within 30 minutes
     - Part of a circular money loop (3–4 accounts, transfers ≥ ₹2,000)
     - Received money from 9 different senders within 2 hours
   - **All transactions:** `55 transactions` listed newest first.
2. **Legitimate busy shop (`ACC007329`)** — contrast with a high-volume merchant:
   - Type **`ACC007329`** into **Account ID** and press **Enter** (or click **Review**).
   - **Risk score:** `13` (`Low`, `Not flagged`)
   - **Reason:** *Retains 91% of incoming money with no rapid pass-through pattern* — showing how the retention dampener avoids false alerts on genuine shops.

---

## 3. Trace a Complaint — Reactive Money Trail (1:40 – 2:30)

1. Open **Trace a complaint** from the sidebar (starts clean and empty).
2. Type **`ACC005273`** in **Victim account ID** and press **Enter**.
   - Loads **Transactions for ACC005273** (`83 transactions`).
3. Check the box next to transaction **`TXN000093898`** (`11 Feb 2025, 17:16`, `Sent`, `ACC002209`, `₹43,109`, `UPI`, `HIGH · 81`).
4. Walk through the **Money trail**:
   - Trail starts from receiving account **`ACC002209`** (`High · 81`).
   - Show the left-to-right hop graph (`ACC005273` → `ACC002209` `+0m` → `ACC001423` `+5m`) and hop timeline.
   - Use **Inspect an account in this trail** to view `ACC002209`'s score, band, and reasons.

---

## 4. Model Performance — Held-Out Test Split (2:30 – 3:00)

1. Open **Model performance** from the sidebar.
2. Point out that all numbers are measured on `2,396` held-out test accounts across `6` unseen rings:
   - **Precision:** `0.90` (`89.66%`)
   - **Recall:** `0.65` (`65.00%`)
   - **False alert rate:** `0.13%` (only `3` false alerts out of `2,356` normal test accounts)
   - **F1 score:** `0.75` (`PR AUC on the test split: 0.80`)
3. Highlight **Rules only vs rules plus ML**: ML cuts false alerts from `31` down to `3` while raising Precision from `0.45` to `0.90` and F1 from `0.52` to `0.75`.
4. Point out **Hard cases handled correctly** (busy shops, salary payers, landlords, family shared devices) and close with the synthetic-data disclaimer in the footer.
