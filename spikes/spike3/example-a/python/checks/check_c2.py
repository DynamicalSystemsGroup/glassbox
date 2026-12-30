"""Experimentation: compare the user's input with the reflection on sample points."""
from inputs.claim_c2 import CLAIM, n
from reflections import c2 as refl

def run(points=range(0, 50)):
    gaps = []
    for k in points:
        user = bool(CLAIM.lhs.subs(n, k).doit() == CLAIM.rhs.subs(n, k).doit())  # evaluate, then compare values
        premise = all(bool(p.subs(n, k)) for p in refl.PREMISES)
        lean = bool(refl.CONCLUSION.subs(n, k))
        if premise and user != lean:
            gaps.append(k)
    return {"points": len(list(points)), "gaps_where_premises_hold": gaps,
            "outside_premises": [k for k in points if not all(bool(p.subs(n, k)) for p in refl.PREMISES)]}

if __name__ == "__main__":
    import json; print(json.dumps(run()))
