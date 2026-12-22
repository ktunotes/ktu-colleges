"""Build data/seats.json: branches, seats and government-seat fees for each college.

Seats: KEAM 2026 Prospectus, Annexure II (1)(a)  ->  data/seats-2026.txt
Fees:  CEE notification "Centralised Allotment Process for Engineering courses - Options invited"
       (02-07-2026), fee structure for 2026-27. Fees are per year for seats allotted by CEE.
Run from the site folder: python3 tools/seats_fees.py
"""
import json

BRANCH = {
    "AD": "Artificial Intelligence and Data Science", "AE": "Applied Electronics & Instrumentation",
    "AG": "Agricultural Engineering", "AH": "Artificial Intelligence and Machine Learning", "AI": "Artificial Intelligence",
    "AJ": "Agriculture Engineering", "AO": "Aeronautical Engineering", "AR": "Architecture", "AU": "Automobile Engineering",
    "BB": "Biotechnology and Biochemical Engineering", "BE": "Computer Science and Engineering and Business Systems",
    "BM": "Bio Medical Engineering", "BR": "Biomedical & Robotic Engineering", "BT": "Bio Technology",
    "CB": "Cyber Physical Systems", "CE": "Civil Engineering", "CG": "Computer Science & Design", "CH": "Chemical Engineering",
    "CK": "Civil Engineering with Computer Application",
    "CL": "Computer Science and Engineering (Artificial Intelligence and Machine Learning)",
    "CO": "Computer Science & Engineering (Data Science)", "CS": "Computer Science and Engineering",
    "CT": "Computer Science and Engineering (Artificial Intelligence)", "CU": "Computer Science and Business Systems",
    "CV": "Civil and Environmental Engineering", "CY": "Computer Science and Engineering (Cyber Security)",
    "DS": "Dairy Technology", "EB": "Electronics & Biomedical Engineering", "EC": "Electronics and Communication Engineering",
    "EE": "Electrical and Electronics Engineering", "EI": "Electronics & Instrumentation", "EL": "Electrical and Computer Engineering",
    "EP": "Electronics and Computer Science", "ES": "Electronics and Computer Engineering",
    "EV": "Electronics Engineering (VLSI Design & Technology)", "FS": "Safety & Fire Engineering", "FT": "Food Technology",
    "IB": "Computer Science & Engineering (Internet of Things & Cyber Security including Block Chain)",
    "IC": "Instrumentation & Control Engineering",
    "ID": "Computer Science and Engineering (Artificial Intelligence and Data Science)", "IE": "Industrial Engineering",
    "IN": "Internet of Things", "IT": "Information Technology", "MA": "Mechanical Engineering (Automobile)",
    "ME": "Mechanical Engineering", "MG": "Metallurgical and Materials Engineering",
    "MN": "Mechanical Engineering (Industry Integrated)", "MR": "Mechatronics Engineering", "PE": "Production Engineering",
    "PO": "Polymer Engineering", "PT": "Printing Technology", "RA": "Robotics and Artificial Intelligence",
    "RB": "Robotics & Automation", "SB": "Naval Architecture & Ship Building Engineering",
}
CS_ALLIED = {"CS", "CL", "CO", "CT", "CU", "CY", "AD", "ID", "IB", "CG", "AH", "AI", "BE"}

GOVT = {"IDK", "KKE", "KNR", "KTE", "PKD", "TCR", "TRV", "TVE", "WYD", "NSS", "MAC", "TKM"}
IHRD_A = {"MDL", "CHN"}
IHRD_B = {"ADR", "CEC", "PTA", "KNP", "CEA", "CEK", "PJR"}
LBS = {"KSD", "LBT"}
CATHOLIC_AUTO = {"AIK", "BJK", "CMA", "JEC", "LMC", "MCE", "VJC", "AJC", "CCE", "SHR", "SJC", "VML", "MBT", "RET",
                 "JCE", "MGP", "NCE", "SBC", "FIT", "KME", "MUT", "RIE", "STC", "UKP"}
UNSURE = {"DMC"}  # listed separately in the CEE notification; fee not stated there

# Labels for the two fee columns, by group
LABELS = {
    "govt": ("Govt / aided seat", None),
    "cost": ("Merit, lower fee", "Merit, full fee"),
    "kcec": ("Govt seat (50%)", None),
    "ksf": ("Govt seat, lower-income", "Govt seat, others"),
}


def fee(code, b):
    """(group, lower, full) per year for a branch; None when not stated."""
    if code in GOVT:
        return "govt", 8650, None
    if code in IHRD_A:
        return ("cost", 49613, 82688) if b in CS_ALLIED or b == "EC" else ("cost", 44100, 77175)
    if code in IHRD_B:
        return "cost", 44100, 71663
    if code == "MNR":
        return ("cost", 35000, 65000) if b in ("CS", "ME") else ("cost", 35000, None)
    if code in LBS:
        return "cost", 49650, 82700
    if code == "CEM":
        return ("cost", 55000, None) if b == "CS" else ("cost", 45000, None)
    if code == "KGR":
        return ("cost", 55000, 65000) if b == "CS" else ("cost", 50000, None) if b == "EC" else ("cost", 45000, None)
    if code in ("PRN", "TLY"):
        return ("cost", 60000, 80000) if b == "CS" else ("cost", 60000, None)
    if code in ("PRP", "PEC", "AEC"):
        return "cost", 45000, None
    if code == "VDA":
        return ("cost", 60000, 80000) if b == "CS" else ("cost", 55000, None) if b in ("EC", "IT") else ("cost", 50000, None)
    if code == "TKR":
        if b == "CS":
            return "cost", 60000, 65000
        if b in ("CT", "CO"):
            return "cost", 60000, None
        return ("cost", 55000, None) if b == "EC" else ("cost", 50000, None)
    if code == "SCT":
        if b in ("ME", "MA", "BB"):
            return "cost", 46920, 87140
        if b in ("CS", "CL"):
            return "cost", 46920, 105530
        if b == "EC":
            return "cost", 46920, 91290
        return "cost", None, None
    if code in CATHOLIC_AUTO:
        return "kcec", 100500, None
    if code in UNSURE:
        return None, None, None
    return "ksf", 70355, 105531  # tuition 70,355 (+ special fee 35,176 for the "others" half)


def main():
    colleges = json.load(open("data/colleges.json", encoding="utf-8"))
    cee = json.load(open("data/cee-codes.json", encoding="utf-8"))
    taken = set(cee.values())
    by_code = {c["code"]: c["id"] for c in colleges if c["code"] and c["id"] not in taken and c["code"] not in cee}
    out = {}
    for line in open("data/seats-2026.txt", encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        code, rest = line.split("|")
        cid = cee.get(code) or by_code.get(code)
        if not cid:
            continue
        rows, group = [], None
        for part in rest.split(","):
            b, n = part.split("-")
            if b == "AR":  # B.Arch, not B.Tech
                continue
            g, lo, hi = fee(code, b)
            group = group or g
            rows.append({"b": b, "name": BRANCH.get(b, b), "seats": int(n), "fee": lo, "fee2": hi})
        out[cid] = {"cee": code, "group": group, "total": sum(r["seats"] for r in rows), "branches": rows}
    json.dump({"source_seats": "KEAM 2026 Prospectus, Annexure II (1)(a)",
               "source_fees": "CEE Kerala notification, 02-07-2026: fee structure for engineering courses 2026-27",
               "labels": LABELS, "colleges": out},
              open("data/seats.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    missing = [c["id"] for c in colleges if c["id"] not in out]
    print("colleges with seats:", len(out), "of", len(colleges), "| missing:", ", ".join(missing))


main()
