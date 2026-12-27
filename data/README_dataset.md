# MuleTrace synthetic dataset

All data is **synthetic**. No real person, bank account or transaction is represented.
It is a simulation built for a hackathon prototype, not a copy of real UPI traffic.
Regenerate with `python generate_dataset.py` (seed 42 gives identical files every time).

## Files (in `data/`)
| File | Columns | Notes |
|---|---|---|
| accounts.csv | account_id, account_type, created_date, city | Mules are shown with a normal-looking type (salaried / student / small_business), so the type does not reveal them |
| transactions.csv | txn_id, from_account, to_account, amount_inr, timestamp, channel | Sorted by time. 5 Jan to 18 Feb 2025 (45 days) |
| devices.csv | account_id, device_id | Some accounts have 2 devices. Some devices are shared |
| labels.csv | account_id, is_mule, ring_id, pattern_type | **Evaluation only. Never feed this to the detector** |

## Size (seed 42)
- 8,000 accounts, 149 mules (1.9%) in 20 rings
- 110,711 transactions, of which 3,875 (3.5%) involve a mule
- 319 hard-negative accounts (legitimate, but look suspicious)

## How normal behaviour was generated
- Account types: salaried, student, shopkeeper, landlord, small_business, corporate
- Everyday payments: log-normal amounts (median about INR 530), 80% under INR 2,000, only about 11% round (multiples of 100), mostly daytime, about 2% between 00:00 and 05:00
- 55% of everyday payments go to merchants (shops and small businesses), chosen with a skewed popularity so some shops get very many senders
- Salaries paid once (1 Feb) by small businesses and corporates, in a 25-minute batch per employer
- Monthly rent from about 600 tenants to landlords. About 35% of landlords sometimes forward most of the rent within 20 to 180 minutes
- Shopkeepers pay suppliers about 3 times each
- UPI payments above INR 1 lakh are sent as IMPS or NEFT

## How mule activity was injected (20 rings, 2 to 4 waves each)
| Pattern | Rings | What it looks like |
|---|---|---|
| fan_in | 4 | 12 to 30 victims pay 1 to 2 collector mules, who pass money onward |
| fan_out | 3 | A collector splits money to 5 to 9 mules, then 1 to 2 cash-out mules |
| rapid_pass_through | 3 | A chain of mules forwarding within minutes, keeping a small cut |
| layering | 4 | 4 to 5 tiers, with money splitting and merging |
| ring | 2 | 3 to 4 mules passing money in a cycle for several laps, then an exit mule |
| shared_device | 2 | Mules in the ring share 1 to 2 devices |
| new_account_burst | 2 | Accounts created 1 to 9 days before heavy activity |

Mule behaviour: hops forwarded 2 to 20 minutes after receipt, keeping 3 to 10%, about 56% round amounts on mule-to-mule hops, and 4 rings operate mostly between 00:00 and 05:00. Mules also make a few ordinary payments to blend in.

## Noise and hard cases (so detection is not trivial)
- 3 "stealth" rings forward slowly (30 min to 6 hours) and keep 10 to 30%
- Hard negatives (label `hard_negative_*`, `is_mule = 0`):
  busy shops (60), employers paying many salaries at once (110), landlords who forward rent (89), family members sharing a device (60)
- About 4% of legitimate accounts are genuinely new customers

## Known limitations (state these in your submission)
- Simulated, not real bank data. Results show the method works on this simulation, not on real UPI traffic
- Patterns are generic mule typologies. Real fraud is messier and changes over time
- No external accounts or cash withdrawals. The last tier of a ring simply holds the money
- Mule transactions are rare by design, so accuracy alone is a poor metric. Report precision, recall and false-alert rate
