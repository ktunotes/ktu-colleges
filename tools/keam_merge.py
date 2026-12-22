"""Rebuild data/keam.json from the CEE last-rank dumps and link each row to a college.

Rows keep the CEE code in "code" and get "cid" (the college id in colleges.json).
Run from the site folder: python3 tools/keam_merge.py <dump> [<dump> ...]
"""
import json, re, sys

COLS = ["sm", "ez", "mu", "la", "dv", "vk", "bh", "bx", "kn", "ku", "sc", "st", "ew"]
TIDY = {
    "B.Tech. (Agricultural Engg.)": "Agricultural Engineering",
    "B.Tech Agriculture Engineering": "Agriculture Engineering",
    "Bio Technology and Biochemical Engg.": "Biotechnology and Biochemical Engineering",
    "Mechanical Engg. (Automobile)": "Mechanical Engineering (Automobile)",
}

# CEE code -> college id, where the CEE code differs from the code in colleges.json
CEE_TO_ID = json.load(open("data/cee-codes.json", encoding="utf-8"))


def read_dump(path):
    courses, rows = {}, []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("#COURSES"):
            for part in line[9:].split(" ;; "):
                i, name = part.split("=", 1)
                name = TIDY.get(name.strip(), name.strip()).rstrip(".")
                courses[int(i)] = name
            continue
        if not line or line.startswith("#"):
            continue
        code, typ, ci, vals = line.split(" ", 3)
        r = {"code": code, "type": typ, "course": courses[int(ci)]}
        for k, v in zip(COLS, vals.split(",")):
            if v:
                r[k] = int(v)
        rows.append(r)
    return rows


def main():
    colleges = json.load(open("data/colleges.json", encoding="utf-8"))
    ids = {c["id"] for c in colleges}
    taken = set(CEE_TO_ID.values())
    by_code = {}
    for c in colleges:
        if c["code"] and c["id"] not in taken and c["code"] not in CEE_TO_ID:
            by_code[c["code"]] = c["id"]
    bad = [v for v in CEE_TO_ID.values() if v not in ids]
    if bad:
        sys.exit(f"unknown ids: {bad}")

    seen, rows = set(), []
    for path in sys.argv[1:]:
        for r in read_dump(path):
            key = (r["code"], r["type"], r["course"])
            if key in seen:
                continue
            seen.add(key)
            cid = CEE_TO_ID.get(r["code"]) or by_code.get(r["code"])
            if not cid or not r.get("sm") and len(r) <= 3:
                continue
            r["cid"] = cid
            rows.append(r)
    rows.sort(key=lambda r: (r["cid"], r["course"]))
    old = json.load(open("data/keam.json", encoding="utf-8"))
    old["rows"] = rows
    json.dump(old, open("data/keam.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    have = {r["cid"] for r in rows}
    print("rows", len(rows), "colleges with data", len(have), "of", len(colleges))
    print("no data:", ", ".join(sorted(c["id"] for c in colleges if c["id"] not in have)))


main()
