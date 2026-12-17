"""AP duplicate-invoice and bank-change screen, run inside a Floo sandbox.

Phase 1 (seed + screen): writes 240 simulated invoice files to /work/inbox,
screens them, writes /work/approval_queue.json, and exits. The sandbox then
sits idle while a human approves. Phase 2 (release): reads the persisted
queue plus /work/approvals.json (copied in after approval), releases clean
invoices, holds flagged ones, and scores itself against the planted truth.

Simulated data only, seeded. Zero model calls: structured files do not need
a model, they need a filesystem and three rules.
"""
import collections, hashlib, json, os, random, sys, time

WORK = "/work"
INBOX = os.path.join(WORK, "inbox")

def seed():
    rng = random.Random(20261217)
    os.makedirs(INBOX, exist_ok=True)
    vendors = [(f"Vendor {i:02d} Supply Co", f"{1000 + i * 37}") for i in range(30)]
    invoices, truth = [], {}
    n = 0
    def emit(vendor, bank, inv_no, date, amount, kind):
        nonlocal n
        n += 1
        fname = f"inv-{n:04d}.json"
        rec = {"file": fname, "vendor": vendor, "bank_last4": bank,
               "invoice_no": inv_no, "date": date, "amount": round(amount, 2)}
        with open(os.path.join(INBOX, fname), "w") as f:
            json.dump(rec, f)
        invoices.append(rec)
        truth[fname] = kind
        return rec
    base = []
    for i in range(210):
        vendor, bank = vendors[i % 30]
        # Unique amounts per vendor keep clean invoices collision-free.
        amount = 500 + i * 13.73 + rng.uniform(0, 5)
        rec = emit(vendor, bank, f"INV-{7000 + i}", f"2026-11-{1 + i % 28:02d}", amount, "clean")
        base.append(rec)
    for rec in base[:12]:  # exact duplicates: same vendor, number, amount
        emit(rec["vendor"], rec["bank_last4"], rec["invoice_no"], rec["date"], rec["amount"], "exact_duplicate")
    for j, rec in enumerate(base[20:30]):  # resubmissions: new number, same amount, near date
        emit(rec["vendor"], rec["bank_last4"], f"INV-{9000 + j}", rec["date"], rec["amount"], "resubmission")
    for j in range(8):  # bank-detail changes: known vendor, unknown bank, large amount
        vendor, bank = vendors[j]
        emit(vendor, "9999", f"INV-{9500 + j}", "2026-11-27", 18000 + j * 2111.0, "bank_change")
    json.dump(truth, open(os.path.join(WORK, "truth.json"), "w"))
    return len(invoices)

def screen():
    t0 = time.time()
    files = sorted(os.listdir(INBOX))
    recs = [json.load(open(os.path.join(INBOX, f))) for f in files]
    bank_by_vendor = {}
    counts = collections.defaultdict(collections.Counter)
    for r in recs:
        counts[r["vendor"]][r["bank_last4"]] += 1
    for vendor, c in counts.items():
        bank_by_vendor[vendor] = c.most_common(1)[0][0]
    seen_number, seen_amount, flagged = {}, {}, {}
    for r in recs:  # sorted by file name: originals land before planted copies
        reasons = []
        key = (r["vendor"], r["invoice_no"])
        if key in seen_number:
            reasons.append("exact_duplicate_of:" + seen_number[key])
        akey = (r["vendor"], r["amount"])
        if akey in seen_amount and seen_amount[akey] != r["file"] and key not in seen_number:
            reasons.append("same_vendor_amount_as:" + seen_amount[akey])
        if r["bank_last4"] != bank_by_vendor[r["vendor"]]:
            reasons.append("bank_change_from:" + bank_by_vendor[r["vendor"]])
        if reasons:
            flagged[r["file"]] = {"amount": r["amount"], "vendor": r["vendor"], "reasons": reasons}
        seen_number.setdefault(key, r["file"])
        seen_amount.setdefault(akey, r["file"])
    queue = {"screened": len(recs), "flagged": flagged,
             "clean": [r["file"] for r in recs if r["file"] not in flagged],
             "held_dollars": round(sum(v["amount"] for v in flagged.values()), 2),
             "screen_seconds": round(time.time() - t0, 4)}
    json.dump(queue, open(os.path.join(WORK, "approval_queue.json"), "w"), indent=2)
    return queue

def release():
    t0 = time.time()
    queue = json.load(open(os.path.join(WORK, "approval_queue.json")))
    approvals = json.load(open(os.path.join(WORK, "approvals.json")))
    truth = json.load(open(os.path.join(WORK, "truth.json")))
    assert approvals["decision"] == "release_clean_hold_flagged"
    flagged = set(queue["flagged"])
    bad = {f for f, k in truth.items() if k != "clean"}
    by_kind = collections.Counter(truth[f] for f in flagged & bad)
    out = {"released": len(queue["clean"]), "held": len(flagged),
           "held_dollars": queue["held_dollars"],
           "released_dollars": None,
           "true_positives": len(flagged & bad), "false_positives": len(flagged - bad),
           "false_negatives": len(bad - flagged), "caught_by_kind": dict(by_kind),
           "queue_sha256": hashlib.sha256(open(os.path.join(WORK, "approval_queue.json"), "rb").read()).hexdigest()[:16],
           "release_seconds": round(time.time() - t0, 4)}
    total = 0.0
    for f in queue["clean"]:
        total += json.load(open(os.path.join(INBOX, f)))["amount"]
    out["released_dollars"] = round(total, 2)
    json.dump(out, open(os.path.join(WORK, "release_report.json"), "w"), indent=2)
    return out

if __name__ == "__main__":
    phase = sys.argv[1]
    if phase == "phase1":
        seeded = seed()
        q = screen()
        print(json.dumps({"seeded": seeded, "screened": q["screened"],
                          "flagged": len(q["flagged"]), "held_dollars": q["held_dollars"],
                          "screen_seconds": q["screen_seconds"]}))
    elif phase == "phase2":
        print(json.dumps(release()))
