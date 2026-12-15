"""Builds the holdout kit: a copy of the kit with every member, phone, merchant, ID and amount changed.
Dates, card use and claim history stay, so a case's story still holds. Returns the old -> new map."""
import json, os, re, shutil

NAMES = ["Morgan Hale", "Anika Rao", "Luis Ortega", "Carmen Vidal", "Peter Novak", "Imani Cole",
         "Walter Briggs", "Greta Olsen", "Sven Halvorsen"]
MERCHANTS = ["Juniper Grocer", "Lakeside Slice", "Meadow Pharmacy", "Volt Depot", "Tallgrass Electric",
             "Gray Wren Cafe", "Cartwell Online", "PumpStop", "Sunrise Bagel", "La Palma", "Forge Gym",
             "Pinewood Lanes", "GadgetHaus", "Bluejay Air", "QuizPass", "StarForge Games"]
ID_SHIFT, AMOUNT_FACTOR = 2100, 1.07


def build(kit_dir, out_dir):
    for part in ("mock", "data"):
        shutil.copytree(os.path.join(kit_dir, part), os.path.join(out_dir, part),
                        ignore=shutil.ignore_patterns("__pycache__"))
    path = lambda name: os.path.join(out_dir, "data", name)
    with open(path("members.json"), encoding="utf-8") as f:
        members = json.load(f)
    with open(path("claims.json"), encoding="utf-8") as f:
        claims = json.load(f)
    swap, merchants = {}, {}
    new_id = lambda old: re.sub(r"\d{4}", lambda m: str(int(m.group()) + ID_SHIFT), old, count=1)
    for i, m in enumerate(members):
        phone = str((int(m["phone_last4"]) * 3 + 1111) % 10000).zfill(4)
        name = NAMES[i] if i < len(NAMES) else f"Member {i + 1}"
        swap.update({m["member_id"]: new_id(m["member_id"]), m["phone_last4"]: phone, m["name"]: name,
                     m["name"].split()[0]: name.split()[0]})
        for ev in m["card"].get("events", []):
            ev["event"] = ev["event"].replace(m["phone_last4"], phone)
        m.update(member_id=swap[m["member_id"]], phone_last4=phone, name=name,
                 email=name.lower().replace(" ", ".") + "@example.com")
        for t in m["transactions"]:
            old = t["merchant_name"]
            if old not in merchants:
                merchants[old] = MERCHANTS[len(merchants)] if len(merchants) < len(MERCHANTS) else f"Merchant {len(merchants) + 1}"
            store = re.search(r"#\d+", t["statement_descriptor"])
            swap[t["id"]] = new_id(t["id"])
            t.update(id=swap[t["id"]], merchant_name=merchants[old], amount=round(t["amount"] * AMOUNT_FACTOR, 2),
                     statement_descriptor=merchants[old].upper()[:18] + (" " + store.group() if store else ""))
    for c in claims:
        c["member_id"] = swap.get(c["member_id"], c["member_id"])
        c["transaction_ids"] = [swap.get(t, t) for t in c["transaction_ids"]]
        c["amount"] = round(c["amount"] * AMOUNT_FACTOR, 2)
    for name, data in (("members.json", members), ("claims.json", claims)):
        with open(path(name), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    swap.update(merchants)
    return swap


def substitute(value, swap):
    """Apply the map to a script or to a case (any JSON value), longest names first."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    for old in sorted(swap, key=len, reverse=True):
        text = text.replace(old, swap[old])
    return text if isinstance(value, str) else json.loads(text)
