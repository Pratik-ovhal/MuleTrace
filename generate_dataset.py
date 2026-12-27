#!/usr/bin/env python3
"""
MuleTrace synthetic dataset generator (UPI-style payments, India).

Produces four CSVs in ./data:
  accounts.csv      account_id, account_type, created_date, city
  transactions.csv  txn_id, from_account, to_account, amount_inr, timestamp, channel
  devices.csv       account_id, device_id
  labels.csv        account_id, is_mule, ring_id, pattern_type   (EVALUATION ONLY)

All data is synthetic. No real person, account or transaction is represented.
Change the CONFIG block to change sizes. Same seed => identical files.
"""
import os
import numpy as np
import pandas as pd

# ------------------------------------------------------------------ CONFIG
CONFIG = dict(
    seed=42,
    start="2025-01-05",          # first day of the data window
    n_days=45,
    n_accounts_target=8000,      # total incl. mules (normal count is derived)
    n_corporate=40,              # large employers (legit payroll fan-out)
    n_small_business=330,
    n_shopkeeper=600,
    n_landlord=400,
    n_student=1500,
    # salaried accounts = whatever is left
    everyday_scale=1.3,          # raise/lower to change total transaction count
    n_busy_shop_hard_neg=60,     # busiest shops get labelled hard negatives
    n_family_device_pairs=30,
    out_dir="data",
)

# (pattern, number of rings)
RING_PLAN = [("fan_in", 4), ("fan_out", 3), ("rapid_pass_through", 3),
             ("layering", 4), ("ring", 2), ("shared_device", 2),
             ("new_account_burst", 2)]
N_STEALTH_RINGS = 3     # rings whose mules behave almost normally (slow, keep more)
N_NIGHT_RINGS = 4       # rings that operate mostly between 00:00 and 05:00

CITIES = ["Pune", "Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai", "Kolkata",
          "Ahmedabad", "Jaipur", "Lucknow", "Nagpur", "Surat", "Indore", "Patna", "Kochi"]
CITY_W = np.array([14, 16, 14, 13, 9, 8, 7, 5, 4, 3, 2, 2, 1.5, 1, 1.5])
CITY_W = CITY_W / CITY_W.sum()

HOUR_W = np.array([0.5, 0.4, 0.3, 0.3, 0.3, 0.5, 1.2, 2.5, 4.5, 6, 7, 7.5,
                   7.5, 7, 6, 5.5, 5.5, 6.5, 8, 8, 7, 5, 2.5, 1.0])
HOUR_W = HOUR_W / HOUR_W.sum()

rng = np.random.default_rng(CONFIG["seed"])
DAY = 86400
N_DAYS = CONFIG["n_days"]
END_SEC = N_DAYS * DAY - 1


# ------------------------------------------------------------------ helpers
def finalize(x, round_prob, round_to=100):
    """Turn raw amounts into realistic ones: some round, most not."""
    x = np.clip(np.asarray(x, dtype=float), 1.0, None)
    n = len(x)
    rnd = (rng.random(n) < round_prob) & (x >= 3 * round_to)
    xr = np.maximum(np.round(x / round_to) * round_to, round_to)
    integer = rng.random(n) < 0.5
    xn = np.where(integer, np.round(x), np.round(x, 2))
    xn = np.maximum(xn, 1.0)
    bad = (~rnd) & (np.isclose(xn % 100, 0))
    xn = np.where(bad, xn + rng.integers(1, 99, n), xn)
    return np.where(rnd, xr, xn)


def sample_secs(n, day_low=0, day_high=N_DAYS):
    """Random timestamps (seconds from start) following a daytime curve."""
    days = rng.integers(day_low, day_high, n)
    hours = rng.choice(24, n, p=HOUR_W)
    return days * DAY + hours * 3600 + rng.integers(0, 3600, n)


def pareto_w(n, a=1.5, cap=25):
    w = rng.pareto(a, n) + 1.0
    w = np.minimum(w, cap)
    return w / w.sum()


# ------------------------------------------------------------------ rings (structure)
def build_ring_specs():
    specs = []
    rid = 0
    for pattern, count in RING_PLAN:
        for _ in range(count):
            rid += 1
            if pattern == "fan_in":
                tiers = [rng.integers(1, 3), rng.integers(2, 4), rng.integers(1, 3)]
                spec = dict(victims=(12, 30), splits=[2, 2])
            elif pattern == "fan_out":
                tiers = [1, rng.integers(5, 10), rng.integers(1, 3)]
                spec = dict(victims=(3, 6), splits=[99, 1])
            elif pattern == "rapid_pass_through":
                tiers = [rng.integers(1, 3) for _ in range(4)]
                spec = dict(victims=(4, 8), splits=[1, 1, 1])
            elif pattern == "layering":
                base = [2, 3, 3, 2, 1]
                tiers = [max(1, b + int(rng.integers(-1, 2))) for b in base[:-1]] + [1]
                spec = dict(victims=(6, 12), splits=[2, 2, 2, 2])
            elif pattern == "ring":
                tiers = [int(rng.integers(3, 5)), 1]     # cycle members, exit mule
                spec = dict(victims=(4, 8), splits=[1], laps=(2, 4))
            elif pattern == "shared_device":
                tiers = [2, 3, 2]
                spec = dict(victims=(6, 12), splits=[2, 2])
            else:  # new_account_burst
                tiers = [2, 2, 1]
                spec = dict(victims=(8, 15), splits=[2, 2])
            spec.update(ring_id=f"RING-{rid:02d}", pattern=pattern,
                        tier_sizes=[int(t) for t in tiers])
            specs.append(spec)
    return specs


ring_specs = build_ring_specs()
N_MULES = sum(sum(s["tier_sizes"]) for s in ring_specs)

# ------------------------------------------------------------------ accounts
cfg = CONFIG
n_other = (cfg["n_corporate"] + cfg["n_small_business"] + cfg["n_shopkeeper"]
           + cfg["n_landlord"] + cfg["n_student"])
n_salaried = cfg["n_accounts_target"] - N_MULES - n_other
types = (["corporate"] * cfg["n_corporate"] + ["small_business"] * cfg["n_small_business"]
         + ["shopkeeper"] * cfg["n_shopkeeper"] + ["landlord"] * cfg["n_landlord"]
         + ["student"] * cfg["n_student"] + ["salaried"] * n_salaried
         + ["mule"] * N_MULES)
N = len(types)
perm = rng.permutation(N)                      # shuffle so IDs leak nothing
types = np.array(types)[perm]
acc_ids = np.array([f"ACC{i:06d}" for i in range(1, N + 1)])
idx = {t: np.where(types == t)[0] for t in set(types)}
mule_idx = idx["mule"]
mule_set = set(mule_idx.tolist())

# assign mules to rings
rng.shuffle(mule_idx)
ptr = 0
for s in ring_specs:
    tiers = []
    for size in s["tier_sizes"]:
        tiers.append(mule_idx[ptr:ptr + size].tolist())
        ptr += size
    s["tiers"] = tiers
    s["members"] = [m for t in tiers for m in t]

stealth_rings = set(rng.choice(len(ring_specs), N_STEALTH_RINGS, replace=False).tolist())
night_rings = set(rng.choice(len(ring_specs), N_NIGHT_RINGS, replace=False).tolist())

# ------------------------------------------------------------------ everyday payments
person_pool = np.array([i for i in range(N) if types[i] != "corporate"])
merchants = np.concatenate([idx["shopkeeper"], idx["small_business"]])
merch_w = pareto_w(len(merchants), a=1.3, cap=30)

LAM = {"salaried": 11, "student": 8, "landlord": 7, "shopkeeper": 7,
       "small_business": 9, "mule": 6, "corporate": 0}
rows_f, rows_t, rows_a, rows_s = [], [], [], []


def add_block(f, t, a, s):
    rows_f.append(np.asarray(f)); rows_t.append(np.asarray(t))
    rows_a.append(np.asarray(a, dtype=float)); rows_s.append(np.asarray(s, dtype=np.int64))


# mules created after window start cannot make everyday payments (decided below)
payers_list = []
for i in range(N):
    lam = LAM[types[i]] * cfg["everyday_scale"]
    payers_list.append((i, lam))
payer_idx = np.array([p for p, _ in payers_list])
payer_lam = np.array([l for _, l in payers_list])
counts = rng.poisson(payer_lam * (N_DAYS / 45))
ev_payer = np.repeat(payer_idx, counts)
n_ev = len(ev_payer)
to_merchant = rng.random(n_ev) < 0.55
ev_recv = np.where(to_merchant, rng.choice(merchants, n_ev, p=merch_w),
                   rng.choice(person_pool, n_ev))
same = ev_recv == ev_payer
while same.any():
    ev_recv[same] = rng.choice(person_pool, same.sum())
    same = ev_recv == ev_payer
small = np.exp(rng.normal(np.log(450), 1.25, n_ev))
large = np.exp(rng.normal(np.log(12000), 0.6, n_ev))
raw = np.where(rng.random(n_ev) < 0.025, large, small)
ev_amt = finalize(raw, 0.10, 100)
ev_sec = sample_secs(n_ev)
add_block(ev_payer, ev_recv, ev_amt, ev_sec)

# ------------------------------------------------------------------ salaries (one payday inside window)
payday = (pd.Timestamp("2025-02-01") - pd.Timestamp(cfg["start"])).days
salaried = idx["salaried"]
employed = salaried[rng.random(len(salaried)) < 0.95]
by_corp = rng.random(len(employed)) < 0.60
corp_emp = employed[by_corp]
sb_emp = employed[~by_corp]
corp_ids = idx["corporate"]
sb_ids = idx["small_business"]
employer_of = {}
for e in corp_emp:
    employer_of[e] = rng.choice(corp_ids)
sb_w = pareto_w(len(sb_ids), a=1.2, cap=20)
for e in sb_emp:
    employer_of[e] = rng.choice(sb_ids, p=sb_w)
emp_start = {}
sal_f, sal_t, sal_a, sal_s = [], [], [], []
for e, er in employer_of.items():
    if er not in emp_start:
        emp_start[er] = payday * DAY + int(rng.integers(9 * 3600, 11 * 3600))
    sal_f.append(er); sal_t.append(e)
    sal_s.append(emp_start[er] + int(rng.integers(0, 25 * 60)))
sal_a = finalize(np.clip(np.exp(rng.normal(np.log(30000), 0.45, len(sal_f))), 10000, 150000), 0.9, 500)
add_block(sal_f, sal_t, sal_a, sal_s)
employee_count = pd.Series(list(employer_of.values())).value_counts()

# ------------------------------------------------------------------ rent + landlord forwards
tenants = rng.choice(np.concatenate([salaried, idx["student"]]), 600, replace=False)
landlords = idx["landlord"]
ll_w = pareto_w(len(landlords), a=1.4, cap=15)
tenant_ll = rng.choice(landlords, len(tenants), p=ll_w)
rent = finalize(np.exp(rng.normal(np.log(11000), 0.5, len(tenants))), 0.9, 500)
fwd_landlords = set(rng.choice(landlords, int(0.35 * len(landlords)), replace=False).tolist())
forwarders_used = set()
rent_f, rent_t, rent_a, rent_s = [], [], [], []
fwd_f, fwd_t, fwd_a, fwd_s = [], [], [], []
for k, tn in enumerate(tenants):
    for lo, hi, p in [(0, 3, 0.5), (27, 34, 1.0)]:
        if rng.random() > p:
            continue
        day = int(rng.integers(lo, hi))
        sec = int(day * DAY + rng.choice(24, p=HOUR_W) * 3600 + rng.integers(0, 3600))
        rent_f.append(tn); rent_t.append(tenant_ll[k]); rent_a.append(rent[k]); rent_s.append(sec)
        ll = tenant_ll[k]
        if ll in fwd_landlords and rng.random() < 0.7:
            fwd_f.append(ll); fwd_t.append(rng.choice(salaried))
            fwd_a.append(rent[k] * rng.uniform(0.7, 0.95))
            fwd_s.append(sec + int(rng.integers(20, 180)) * 60)
            forwarders_used.add(int(ll))
add_block(rent_f, rent_t, rent_a, rent_s)
if fwd_f:
    add_block(fwd_f, fwd_t, finalize(np.array(fwd_a), 0.6, 100), fwd_s)

# ------------------------------------------------------------------ shop restocking
sk = idx["shopkeeper"]
n_rs = len(sk) * 3
rs_f = np.repeat(sk, 3)
rs_t = rng.choice(sb_ids, n_rs, p=sb_w)
rs_a = finalize(np.exp(rng.normal(np.log(6000), 0.7, n_rs)), 0.30, 100)
add_block(rs_f, rs_t, rs_a, sample_secs(n_rs))

# ------------------------------------------------------------------ mule campaigns
def forward_batches(inc):
    inc = sorted(inc)
    batches, cur = [], [inc[0]]
    for it in inc[1:]:
        if it[0] - cur[0][0] <= WINDOW:
            cur.append(it)
        else:
            batches.append(cur); cur = [it]
    batches.append(cur)
    return batches


victim_pool = np.concatenate([idx["salaried"], idx["student"], idx["landlord"]])
mule_first_day = {}
camp_f, camp_t, camp_a, camp_s = [], [], [], []


def add_txn(f, t, a, s):
    if 0 <= s <= END_SEC and f != t:
        camp_f.append(f); camp_t.append(t); camp_a.append(a); camp_s.append(int(s))


def make_amount(a):
    if a >= 500:
        return float(finalize(np.array([a]), 0.60, 100)[0])
    return round(float(a), 2)


for ri, spec in enumerate(ring_specs):
    stealth_ring = ri in stealth_rings
    night_ring = ri in night_rings
    n_waves = int(rng.integers(2, 5))
    days = np.sort(rng.choice(np.arange(3, N_DAYS - 2), n_waves, replace=False))
    spec["first_day"] = int(days[0])
    for day in days:
        stealth = stealth_ring if stealth_ring else rng.random() < 0.08
        if stealth:
            dmin, dmax, kmin, kmax, WINDOW = 30, 360, 0.10, 0.30, 120 * 60
        else:
            dmin, dmax, kmin, kmax, WINDOW = 2, 20, 0.03, 0.10, 25 * 60
        if night_ring:
            start = day * DAY + int(rng.integers(0, 5)) * 3600 + int(rng.integers(0, 3600))
        else:
            start = day * DAY + int(rng.choice(24, p=HOUR_W)) * 3600 + int(rng.integers(0, 3600))
        tiers = spec["tiers"]
        inc = {m: [] for t in tiers for m in t}
        nv = int(rng.integers(spec["victims"][0], spec["victims"][1] + 1))
        victims = rng.choice(victim_pool, nv, replace=False)
        spread = (90 if spec["pattern"] == "fan_in" else 40) * 60
        vamt = finalize(np.clip(np.exp(rng.normal(np.log(20000), 0.8, nv)), 1500, 300000), 0.55, 500)
        for v, a in zip(victims, vamt):
            t0 = start + int(min(rng.exponential(spread), 6 * 3600))
            k = 2 if (len(tiers[0]) > 1 and rng.random() < 0.3) else 1
            tgt = rng.choice(tiers[0], k, replace=False)
            parts = [a] if k == 1 else [a * 0.6, a * 0.4]
            for m, pa in zip(tgt, parts):
                amt = make_amount(pa)
                add_txn(int(v), int(m), amt, t0)
                inc[int(m)].append((t0, amt))
        if spec["pattern"] == "ring":
            cyc, exit_m = tiers[0], tiers[1][0]
            total_in = sum(a for m in cyc for _, a in inc[m])
            tcur = max(t for m in cyc for t, _ in inc[m])
            cur = total_in
            laps = int(rng.integers(*spec["laps"]))
            order = list(cyc)
            for lap in range(laps):
                for i, src in enumerate(order):
                    dst = order[(i + 1) % len(order)]
                    tcur += int(rng.uniform(dmin + 1, dmax)) * 60
                    cur *= (1 - rng.uniform(0.02, 0.05))
                    add_txn(src, dst, make_amount(cur), tcur)
            tcur += int(rng.uniform(dmin, dmax)) * 60
            add_txn(order[0], exit_m, make_amount(cur * 0.95), tcur)
        else:
            for ti in range(len(tiers) - 1):
                nxt = tiers[ti + 1]
                for m in tiers[ti]:
                    if not inc[m]:
                        continue
                    for batch in forward_batches(inc[m]):
                        tsum = sum(a for _, a in batch)
                        last_t = max(t for t, _ in batch)
                        fwd_t = last_t + int(rng.uniform(dmin, dmax) * 60)
                        total = tsum * (1 - rng.uniform(kmin, kmax))
                        k = min(len(nxt), int(rng.integers(1, spec["splits"][ti] + 1)))
                        recips = rng.choice(nxt, k, replace=False)
                        shares = rng.dirichlet(np.ones(k) * 2) * total
                        for r, a in zip(recips, shares):
                            amt = make_amount(a)
                            tt = fwd_t + int(rng.integers(0, 90))
                            add_txn(m, int(r), amt, tt)
                            inc[int(r)].append((tt, amt))
add_block(camp_f, camp_t, camp_a, camp_s)

# ------------------------------------------------------------------ assemble transactions
F = np.concatenate(rows_f).astype(int); T = np.concatenate(rows_t).astype(int)
A = np.concatenate(rows_a); S = np.concatenate(rows_s)
keep = (S >= 0) & (S <= END_SEC) & (F != T)
F, T, A, S = F[keep], T[keep], np.round(A[keep], 2), S[keep]
order = np.lexsort((T, F, S))
F, T, A, S = F[order], T[order], A[order], S[order]
u = rng.random(len(A))
channel = np.where(A > 100000, np.where(u < 0.5, "IMPS", "NEFT"),
                   np.where(u < 0.82, "UPI", np.where(u < 0.94, "IMPS", "NEFT")))
start_ts = pd.Timestamp(cfg["start"])
txn = pd.DataFrame({
    "txn_id": [f"TXN{i:09d}" for i in range(1, len(A) + 1)],
    "from_account": acc_ids[F], "to_account": acc_ids[T],
    "amount_inr": A,
    "timestamp": (start_ts + pd.to_timedelta(S, unit="s")).strftime("%Y-%m-%d %H:%M:%S"),
    "channel": channel})

# ------------------------------------------------------------------ account table
created = np.empty(N, dtype=object)
for i in range(N):
    if types[i] == "mule":
        continue
    if rng.random() < 0.04:
        off = int(rng.integers(5, 45))           # genuinely new legit customers
    else:
        off = int(rng.integers(60, 3000))
    created[i] = (start_ts - pd.Timedelta(days=off)).strftime("%Y-%m-%d")
for s in ring_specs:
    first = s["first_day"]
    for m in s["members"]:
        if s["pattern"] == "new_account_burst":
            d = first - int(rng.integers(1, 10))
        elif rng.random() < 0.5:
            d = -int(rng.integers(10, 90)) + first
        else:
            d = -int(rng.integers(100, 1500))
        created[m] = (start_ts + pd.Timedelta(days=int(d))).strftime("%Y-%m-%d")
disguise = {}
for m in mule_idx:
    disguise[m] = rng.choice(["salaried", "student", "small_business"], p=[0.55, 0.30, 0.15])
acc_type_shown = np.array([disguise[i] if types[i] == "mule" else types[i] for i in range(N)])
accounts = pd.DataFrame({"account_id": acc_ids, "account_type": acc_type_shown,
                         "created_date": created,
                         "city": rng.choice(CITIES, N, p=CITY_W)})

# ------------------------------------------------------------------ devices
dev_rows = []
dev_counter = 0
def new_dev():
    global dev_counter
    dev_counter += 1
    return f"DEV{dev_counter:06d}"
own = {i: new_dev() for i in range(N)}
for i in range(N):
    dev_rows.append((acc_ids[i], own[i]))
    if rng.random() < 0.15:
        dev_rows.append((acc_ids[i], new_dev()))
# family shared devices (legit)
normal_people = np.array([i for i in np.concatenate([idx["salaried"], idx["student"]])])
fam = rng.choice(normal_people, cfg["n_family_device_pairs"] * 2, replace=False)
family_accounts = set()
for k in range(cfg["n_family_device_pairs"]):
    a, b = int(fam[2 * k]), int(fam[2 * k + 1])
    dev_rows.append((acc_ids[b], own[a])); family_accounts.update([a, b])
# mule shared devices
for s in ring_specs:
    mem = s["members"]
    if s["pattern"] == "shared_device":
        pool = [new_dev(), new_dev()]
        for m in mem:
            dev_rows.append((acc_ids[m], pool[int(rng.integers(0, 2))]))
    elif rng.random() < 0.35 and len(mem) >= 2:
        a, b = rng.choice(mem, 2, replace=False)
        dev_rows.append((acc_ids[int(b)], own[int(a)]))
devices = pd.DataFrame(dev_rows, columns=["account_id", "device_id"]).drop_duplicates()

# ------------------------------------------------------------------ labels
label_pat = np.array(["normal"] * N, dtype=object)
ring_of = np.array([""] * N, dtype=object)
is_mule = np.zeros(N, dtype=int)
for s in ring_specs:
    for m in s["members"]:
        label_pat[m] = s["pattern"]; ring_of[m] = s["ring_id"]; is_mule[m] = 1
uniq_senders = txn.groupby("to_account")["from_account"].nunique()
shop_ids = acc_ids[idx["shopkeeper"]]
top_shops = uniq_senders.reindex(shop_ids).fillna(0).sort_values(ascending=False).head(cfg["n_busy_shop_hard_neg"]).index
id2i = {a: i for i, a in enumerate(acc_ids)}
for a in top_shops:
    label_pat[id2i[a]] = "hard_negative_busy_shop"
for er, cnt in employee_count.items():
    if types[er] == "corporate" or cnt >= 8:
        label_pat[er] = "hard_negative_payroll"
for ll in forwarders_used:
    label_pat[ll] = "hard_negative_landlord_forward"
for fa in family_accounts:
    label_pat[fa] = "hard_negative_family_device"
labels = pd.DataFrame({"account_id": acc_ids, "is_mule": is_mule,
                       "ring_id": ring_of, "pattern_type": label_pat})

# ------------------------------------------------------------------ write
os.makedirs(cfg["out_dir"], exist_ok=True)
accounts.to_csv(f"{cfg['out_dir']}/accounts.csv", index=False)
txn.to_csv(f"{cfg['out_dir']}/transactions.csv", index=False)
devices.to_csv(f"{cfg['out_dir']}/devices.csv", index=False)
labels.to_csv(f"{cfg['out_dir']}/labels.csv", index=False)

# ------------------------------------------------------------------ summary
t = txn.copy()
t["ts"] = pd.to_datetime(t["timestamp"])
mset = set(acc_ids[mule_idx])
inv = t.from_account.isin(mset) | t.to_account.isin(mset)
print("=== SUMMARY ===")
print(f"accounts: {len(accounts)} | mules: {is_mule.sum()} ({is_mule.mean():.1%}) | rings: {len(ring_specs)}")
print(f"transactions: {len(t)} | mule-involved: {inv.sum()} ({inv.mean():.1%})")
print("hard negatives:", labels.pattern_type.str.startswith("hard_negative").sum(),
      labels[labels.pattern_type.str.startswith('hard')].pattern_type.value_counts().to_dict())
print("mule patterns (accounts):", labels[labels.is_mule == 1].pattern_type.value_counts().to_dict())
def stats(df, name):
    a = df.amount_inr
    print(f"[{name}] n={len(df)} p50={a.quantile(.5):.0f} p75={a.quantile(.75):.0f} "
          f"p90={a.quantile(.9):.0f} p99={a.quantile(.99):.0f} | <2000: {(a<2000).mean():.0%} | "
          f"multiple of 100: {(a % 100 == 0).mean():.0%} | 00-05h: {(df.ts.dt.hour < 5).mean():.1%}")
stats(t[~inv], "normal"); stats(t[inv], "mule-involved")
mi = t[t.to_account.isin(mset) & t.from_account.isin(mset)]
stats(mi, "mule-to-mule hops")
# pass-through delay: minutes from an incoming payment to the account's next outgoing payment
ins = t[["to_account", "ts"]].rename(columns={"to_account": "acct", "ts": "t_in"}).sort_values("t_in")
outs = t[["from_account", "ts"]].rename(columns={"from_account": "acct", "ts": "t_out"}).sort_values("t_out")
mg = pd.merge_asof(ins, outs, left_on="t_in", right_on="t_out", by="acct", direction="forward").dropna()
mg["mins"] = (mg.t_out - mg.t_in).dt.total_seconds() / 60
per = mg.groupby("acct")["mins"].median()
isM = per.index.isin(mset)
print(f"median pass-through delay (min): mules={per[isM].median():.0f} | normal={per[~isM].median():.0f}")
print(f"share of accounts with median delay < 30 min: mules={(per[isM]<30).mean():.0%} | normal={(per[~isM]<30).mean():.0%}")
for f in ["accounts", "transactions", "devices", "labels"]:
    print(f"{f}.csv  {os.path.getsize(f'{cfg['out_dir']}/{f}.csv')/1e6:.2f} MB")
