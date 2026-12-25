"""One complete session per independent participant. Usage: python analyze.py decimal-*.json"""
import json, random, statistics, sys
from pathlib import Path

from decimal import Decimal, InvalidOperation

def magnitude(row):
    try:
        target=Decimal(row["v"])
        answer=Decimal(row["answer"])
    except InvalidOperation:
        return "unparsed"
    for scale in (10,100):
        if target and (target*scale==answer or answer*scale==target):
            return str(scale)+"x"
    return "other"

sessions = [json.loads(Path(p).read_text()) for p in sys.argv[1:]]
if not sessions or len({(s["protocol"],s["candidate"],s.get("synthetic",False)) for s in sessions}) != 1:
    sys.exit("Supply one cohort with identical protocol and font. Never mix simulations and people.")
if len({s["seed"] for s in sessions}) != len(sessions):
    sys.exit("Duplicate session")
print("SIMULATION" if sessions[0].get("synthetic") else "EXPLORATORY", sessions[0]["candidate"])
print("Sessions",len(sessions))
pairs=[]
for s in sessions:
    rows=[r for r in s["rows"] if r["mode"]!="practice"]
    if len(rows)!=64:
        sys.exit("Incomplete session")
    result=[]
    for arm in (0,1):
        valid=[r for r in rows if r["valid"] and r["arm"]==arm]
        fixed=[r for r in valid if r["mode"]=="fixed"]
        decimal=[r for r in fixed if r["kind"]!="whole"]
        controls=[r for r in fixed if r["kind"]=="whole"]
        adaptive=[r["exposure"] for r in valid if r["mode"]=="adaptive"]
        errors=sum(r["v"]!=r["answer"] for r in decimal)
        print("Fixed trials", [sum(magnitude(r)==m for r in fixed) for m in ("10x","100x","unparsed")],
              "(10x, 100x, malformed)", "median response ms", round(statistics.median(r["rt"] for r in fixed)) if fixed else None)
        print(s["seed"],["Arial","Candidate"][arm], "excluded",32-len(valid),
              "fixed decimal errors",errors,"/",len(decimal),
              "point omitted",sum("." not in r["answer"] for r in decimal),
              "point inserted",sum("." in r["answer"] for r in controls),"/",len(controls),
              "last six adaptive exposures, median ms",round(statistics.median(adaptive[-6:]),2) if len(adaptive)>=6 else None)
        if len(decimal)>=6: result.append(errors/len(decimal))
    if len(result)==2: pairs.append(result[1]-result[0])
if pairs:
    print("Paired sessions with >=6 valid fixed decimals per arm",len(pairs))
    print("Fixed decimal error change in percentage points, candidate minus Arial",round(100*statistics.mean(pairs),2))
if len(pairs)>=20:
    rng=random.Random(101)
    b=sorted(100*statistics.mean(rng.choices(pairs,k=len(pairs))) for _ in range(5000))
    print("Descriptive 95% session bootstrap interval",round(b[125],2),round(b[4874],2))
