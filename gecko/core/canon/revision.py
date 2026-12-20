"""Review a frozen curriculum for scope, contextual references and observable performance."""
from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations
from statistics import mean
import re

from gecko.core.canon import curriculum, refinement

# A pack or a curator can supply extra (pattern, success criteria) pairs to revise().
RUBRICS = {
    "Argument": (r"write an essay|assess evidence|argue|interpret|critique|evaluate competing|defend|analyse|analyze",
                 "State a defensible claim. Cite relevant evidence and address a competing interpretation."),
    "Derivation": (r"derive|prove|justify|show that",
                   "Name the assumptions. Justify each inference and check that the conclusion follows."),
    "Practical": (r"perform|demonstrate|build|assemble|construct|implement|execute|play|produce|design|apply|trace|record|update|recover",
                  "Demonstrate the procedure on a new task. Show the result and check it against a stated constraint."),
    "Calculation": (r"simplify|calculate|compute|estimate|evaluate|solve|differentiate|integrate|convert|measure",
                    "Choose appropriate inputs and show the calculation. Check the result independently."),
    "Comparison": (r"compare|distinguish|contrast|classify",
                   "State a deciding feature. Use it to distinguish two unfamiliar cases and justify each choice."),
    "Verification": (r"determine|choose|verify|check|test|detect|diagnose|validate",
                     "Apply a stated test to a fresh case. Explain the verdict and locate any failed step."),
    "Explanation": (r"explain|describe|outline|predict",
                    "Explain the relationship in your own words. Use it to account for a new example."),
    "Communication": (r"present|speak|translate|pronounce|discuss|converse",
                      "Respond to an unfamiliar prompt. Convey the intended meaning and adapt to a follow-up question."),
    "Recognition": (r"identify|recognise|recognize|define|state|name",
                    "Give the defining feature and use it to identify a fresh example and a near miss."),
}
FOUNDATIONS = {"CONDITION", "EXAMPLE", "INTUITION", "MISCONCEPTION", "EXCEPTION"}


def _task(text, rubrics):
    for name, (pattern, _) in rubrics.items():
        if re.match(r"(?:" + pattern + r")\b", text.strip(), re.I):
            return name
    return None


def _partition(old, rubrics):
    """Split only with multiple independently evidenced tasks. Keep weak cues for review."""
    pools, context = defaultdict(list), []
    for item in old["ideas"]:
        action = _task(item["original_objective"], rubrics)
        if action and item["role"] not in FOUNDATIONS:
            pools[action].append(item)
        else:
            context.append(item)
    strong = {k: v[:] for k, v in pools.items() if len(v) >= 2}
    if len(strong) < 2:
        return [(old["ideas"], old["objective"], old["display_title"])]
    context.extend(i for k, items in pools.items() if k not in strong for i in items)
    terms = {k: refinement._terms(" ".join(i["title"] + " " + i["claim"] for i in items))
             for k, items in strong.items()}
    for item in context:
        words = refinement._terms(item["title"] + " " + item["claim"])
        scores = Counter({k: len(words & w) for k, w in terms.items()})
        best, second = scores.most_common(2)
        if best[1] == second[1]:
            return [(old["ideas"], old["objective"], old["display_title"])]
        strong[best[0]].append(item)
    return [(items, items[0]["original_objective"], items[0]["title"]) for items in strong.values()]


def _semantic_parts(items, encoder, rubrics):
    """Compare cohesion within two candidate skills against similarity across them."""
    count = len(items)
    if count < 7 or encoder is None:
        return None
    texts = [i["title"] + ". " + (i["original_objective"] or i["claim"]) for i in items]
    matrix = encoder.similarities(texts)
    kinds = [_task(i["original_objective"], rubrics) for i in items]

    def similarity(a, b):
        bonus = .08 if kinds[a] and kinds[a] == kinds[b] else 0
        return matrix[a][b] + bonus

    def cohesion(indices):
        return mean(similarity(i, j) for i, j in combinations(indices, 2))

    # Candidate boundaries come from contrasting exemplars, not a desired group count.
    pairs = sorted(combinations(range(count), 2), key=lambda pair: similarity(*pair))
    best = None
    best_gain = .06
    for a, b in pairs[:48]:
        left = [i for i in range(count) if similarity(i, a) >= similarity(i, b)]
        right = [i for i in range(count) if i not in left]
        if min(len(left), len(right)) < 2:
            continue
        across = mean(similarity(i, j) for i in left for j in right)
        gain = min(cohesion(left), cohesion(right)) - across
        if gain > best_gain:
            best, best_gain = (left, right), gain
    if best is None:
        return None
    parts = []
    for indices in best:
        anchor = max(indices, key=lambda k: (bool(items[k]["original_objective"]),
                                             sum(similarity(i, k) for i in indices)))
        row = items[anchor]
        parts.append(([items[i] for i in indices], row["original_objective"] or "Explain " + row["title"],
                      row["title"]))
    return parts


def _automatic(baseline, rubrics, encoder):
    for old in baseline:
        semantic = _semantic_parts(old["ideas"], encoder, rubrics)
        parts = semantic or _partition(old, rubrics)
        for items, objective, title in parts:
            yield dict(ids=[i["id"] for i in items], objective=objective, title=title,
                       reason="Review two distinct clusters of related ideas" if semantic else
                       "Separate independently repeated tasks" if len(parts) > 1 else "Retain membership")


def revise(data, graph, baseline, plan=None, extra_rubrics=None, encoder=None):
    """Produce an independent review. A plan supplies explicit ID-based curator decisions."""
    rubrics = {**(extra_rubrics or {}), **RUBRICS}
    originals = {i["id"]: i for group in baseline for i in group["ideas"]}
    if len(originals) != sum(len(g["ideas"]) for g in baseline):
        raise ValueError("Repeated baseline member")
    related, _ = curriculum._links(data, data["ideas"].keys())
    live = curriculum._records(data, graph, related)
    if live.keys() != originals.keys():
        raise ValueError("The baseline no longer covers the active map")
    for key, item in originals.items():
        if any(live[key][field] != item[field] for field in
               ("title", "claim", "role", "assumptions", "formula", "original_objective", "homes", "concepts")):
            raise ValueError(f"Stale baseline member {key}")
    specs = list(_automatic(baseline, rubrics, encoder)) if plan is None else plan
    if Counter(k for spec in specs for k in spec["ids"]) != Counter(originals.keys()):
        raise ValueError("Every idea needs exactly one placement")
    groups = []
    for spec in specs:
        ids = spec["ids"]
        if not ids or not spec["title"].strip() or not spec["objective"].strip():
            raise ValueError("Missing task or members")
        items = [deepcopy(originals[k]) for k in ids]
        if len({i["subject"] for i in items}) != 1:
            raise ValueError("Use links for cross-subject support")
        objective = spec["objective"].strip().rstrip(".")
        kind = spec.get("format") or _task(objective, rubrics)
        checks = list(spec.get("checks", []))
        if not kind:
            kind = "Explanation"
            checks.append("Check assessment format")
        criterion = spec.get("criterion") or (
            f"Demonstrate this task independently — {objective}. " + rubrics[kind][1])
        if not spec.get("criterion") and any(i["assumptions"] or i["role"] == "CONDITION" for i in items):
            criterion += " State the conditions under which your response applies."
        if len(items) > 6:
            checks.append("Check whether one assessment covers all members")
        if len({tuple(i["assumptions"]) for i in items}) > 1:
            checks.append("Check the scope of each assumption")
        if not spec.get("criterion"):
            if any(i["role"] in {"INTERPRETATION", "EVIDENCE"} for i in items) and kind != "Argument":
                criterion += " Attribute the evidence and distinguish the source's view from your own."
            checks.append("Review proposed rubric against source material")
        groups.append(dict(subject=items[0]["subject"], ideas=items, anchor=ids[0], objective=objective,
                           display_title=spec["title"], criterion=criterion, format=kind, checks=checks,
                           reason=spec["reason"], routes=[], withheld=[], used_by=[], support=[]))
    refinement._dependencies(data, groups, live)
    owner = {i["id"]: n for n, g in enumerate(groups) for i in g["ideas"]}
    for n, (spec, group) in enumerate(zip(specs, groups, strict=True)):
        targets = sorted({p for p, g in enumerate(groups) for r in g["routes"] if n in r["groups"]})
        group["used_by"] = targets
        if "support_for" in spec:
            if not set(spec["support_for"]) <= owner.keys():
                raise ValueError("Unknown contextual destination")
            support = sorted({owner[key] for key in spec["support_for"]})
            if not support or n in support:
                raise ValueError("Invalid contextual placement")
        elif plan is None and len(group["ideas"]) == 1 and (
            group["ideas"][0]["role"] in FOUNDATIONS or
            (len(targets) == 1 and group["ideas"][0]["role"] in {"PRINCIPLE", "DEFINITION"}
             and not group["routes"] and not group["withheld"])
        ):
            support = [p for p in targets if len(groups[p]["ideas"]) > 1]
        else:
            support = []
        if any(p in route["groups"] for p in support for route in group["routes"]):
            raise ValueError("Contextual task depends on its own destination")
        group["support_for"] = support
        for p in support:
            groups[p]["support"].append(n)
    if any(g["support_for"] and g["support"] for g in groups):
        raise ValueError("A contextual item needs a standalone destination")
    return groups
