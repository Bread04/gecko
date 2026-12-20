"""Offline curriculum proposals over canon records. No model, store or tutor writes."""
from collections import Counter, defaultdict
from itertools import combinations
import re

from gecko.core.canon import resolve, schema, store

# Additional roles belong to proposals only. Preserve canonical types as evidence.
CUES = {
    "INTERPRETATION": r"argues?|interprets?|suggests?|according to|symbolises|symbolizes",
    "EVIDENCE": r"evidence|observations? show|data show|study found|documented",
    "MISCONCEPTION": r"mistaken|misconception|incorrectly|common error|wrongly",
    "EXCEPTION": r"except|exception|unless|counterexample",
    "EXAMPLE": r"for example|for instance|example|case study",
    "CONDITION": r"requires?|provided that|only if|assuming|must",
    "DEFINITION": r"defined as|refers to|means|is called",
    "CAUSE_AND_EFFECT": r"causes?|leads? to|because|results? in",
    "MECHANISM": r"via|through|by means of|process|mechanism",
    "DISTINCTION": r"unlike|differs? from|whereas|versus",
    "PROCEDURE": r"first|next|then|steps?|how to",
    "APPLICATION": r"used to|apply|using",
    "RELATIONSHIP": r"depends? on|related to|associated with|correlates?",
    "PRINCIPLE": r"always|generally|typically",
    "FORMULA": r"equals?|formula",
}
ROLES = set(CUES) | set(schema.IDEA_TYPES) | {"FACT", "UNCLASSIFIED"}


def classify(idea):
    """Prefer supplied labels, otherwise return a tentative role and the reason."""
    if idea.get("type") in ROLES:
        return idea["type"], "Existing classification"
    text = idea.get("claim") or idea.get("title") or ""
    for role, pattern in CUES.items():
        if match := re.search(r"\b(" + pattern + r")\b", text, re.I):
            return role, "Wording · " + match[0]
    if idea.get("formula") or "=" in text:
        return "FORMULA", "Expression"
    if idea.get("claim"):
        return "FACT", "Tentative statement, unverified"
    return "UNCLASSIFIED", "Insufficient context"


def _links(data, keys):
    related, needs = set(), []

    def canonical(key):
        return store.resolve(data, key) if key in keys else key

    for r in data.get("relations", {}).values():
        a, b = canonical(r["source"]), canonical(r["target"])
        if r.get("status") in {"flagged", "archived"} or a not in keys or b not in keys:
            continue
        related.add(frozenset((a, b)))
        if r["type"] in schema.MANDATORY:
            needs.append((a, [b], r["type"]))
    for step in data.get("steps", {}).values():
        a, bs = canonical(step["conclusion"]), [canonical(k) for k in step["premises"]]
        if step.get("status") in {"flagged", "archived"} or a not in keys or not set(bs) <= keys:
            continue
        needs.append((a, bs, "Route"))
        related.update(frozenset((a, b)) for b in bs)
    return related, needs


def _records(data, graph, related):
    rows = {}
    for key, idea in data["ideas"].items():
        if idea.get("status", "active") != "active" or idea.get("role") == "supporting":
            continue
        source = graph["ideas"].get(idea.get("graph_id") or key, {})
        claim = idea.get("claim") or source.get("claim") or ""
        role, reason = classify({**idea, "claim": claim})
        concepts = [data["concepts"][c] for c in idea.get("concepts", [])]
        homes = list(dict.fromkeys(data["subjects"][s]["title"] for c in concepts for s in c["subjects"]))
        rows[key] = dict(id=key, title=idea["title"], claim=claim, role=role, reason=reason,
                         concepts=[c["title"] for c in concepts], homes=homes,
                         assumptions=idea.get("assumptions") or [], formula=idea.get("formula") or "",
                         original_objective=idea.get("objective") or "",
                         subject=homes[0] if homes else "Unassigned", checks=[])
    for key, row in rows.items():
        if not row["homes"]:
            votes = Counter(rows[p]["subject"] for edge in related if key in edge
                            for p in edge if p != key and p in rows and rows[p]["homes"])
            if votes and len([v for v in votes.values() if v == max(votes.values())]) == 1:
                row["subject"] = votes.most_common(1)[0][0]
            row["checks"].append("Missing subject · check placement")
        quality = data["ideas"][key].get("quality") or {}
        if quality.get("outcome") in {"ATTACH_AS_SUPPORTING_MATERIAL", "FLAG_FOR_REVIEW"}:
            row["checks"].append(quality["outcome"].lower().replace("_", " ") + " · " + quality.get("note", ""))
        if len(row["homes"]) > 1:
            row["checks"].append("Shared subject · check primary placement")
        if row["reason"] != "Existing classification":
            row["checks"].append("Review suggested role")
    for review in data.get("reviews", {}).values():
        if review.get("status") == "open" and review["kind"] == "duplicate":
            for k in review["items"]:
                if k in rows:
                    for peer in review["items"]:
                        if peer in rows and peer != k:
                            rows[k]["checks"].append("Open duplicate review · " + rows[peer]["title"])
    return rows


def _features(data, graph, row):
    idea = data["ideas"][row["id"]]
    source = graph["ideas"].get(idea.get("graph_id") or idea.get("parent") or row["id"], {})
    locations = {(s.get("session") or s.get("source"), s.get("message", s.get("notes_line")))
                 for s in source.get("sources", []) if s.get("session") or s.get("source")}
    words = set(re.findall(r"\w{3,}", (row["title"] + " " + row["claim"]).casefold())) - resolve.STOP
    title = set(re.findall(r"\w{3,}", row["title"].casefold())) - resolve.STOP
    return set(idea.get("concepts", [])), locations, words, title


def _scores(data, graph, rows, related):
    """Strong links can bridge concepts. Shared wording alone never merges records."""
    features = {k: _features(data, graph, row) for k, row in rows.items()}
    weights = {}
    for a, b in combinations(sorted(rows), 2):
        ca, la, wa, ta = features[a]
        cb, lb, wb, tb = features[b]
        same, linked = bool(ca & cb), frozenset((a, b)) in related
        shared = any(loc[1] is not None for loc in la & lb)
        nearby = any(x[0] == y[0] for x in la for y in lb)
        overlap = len(wa & wb) / max(1, len(wa | wb))
        if rows[a]["subject"] == rows[b]["subject"] and (same or linked or shared or overlap >= .25):
            weights[a, b] = .43 * same + .39 * linked + .25 * shared + .08 * nearby + overlap
            if not ca and not cb and overlap >= .25:
                weights[a, b] += .4
        left, right = rows[a], rows[b]
        exact = left["claim"].strip() and left["claim"].strip() == right["claim"].strip()
        similar_title = len(ta & tb) >= 2 and len(ta & tb) / len(ta | tb) >= .65
        if exact or overlap >= .63 or similar_title or left["title"].casefold() == right["title"].casefold():
            compatible = (left["role"] == right["role"] and left["role"] not in
                          {"INTERPRETATION", "MISCONCEPTION", "UNCLASSIFIED"} and
                          all(data["ideas"][a].get(f) == data["ideas"][b].get(f)
                              for f in ("assumptions", "formula")))
            label = "Possible duplicate" if exact and compatible else "Compare scope or wording"
            for i, peer in ((left, right), (right, left)):
                i["checks"].append(label + " · " + peer["title"] + " (" + peer["id"] + ")")
    return weights


def _cluster(rows, weights, previous):
    """Join by average affinity, retaining every previous group as an indivisible seed."""
    clusters = {}
    locked = {}
    for g in previous:
        ids = [i["id"] for i in g["ideas"]]
        if not ids or len(set(ids)) != len(ids) or any(k not in rows or k in clusters for k in ids):
            raise ValueError("Invalid or missing previous membership")
        for i in g["ideas"]:
            if "claim" in i and rows[i["id"]]["claim"] != i["claim"]:
                rows[i["id"]]["checks"].append("Claim changed since previous snapshot")
            if rows[i["id"]]["title"] != i["title"]:
                raise ValueError("Previous title changed")
        for k in ids:
            clusters[k] = ids
            locked[k] = g
    for k in rows:
        clusters.setdefault(k, [k])
    for (a, b), score in sorted(weights.items(), key=lambda item: -item[1]):
        if score < .64:
            break
        x, y = clusters[a], clusters[b]
        if x is y or (x[0] in locked and y[0] in locked):
            continue
        affinity = sum(weights.get(tuple(sorted((p, q))), 0) for p in x for q in y) / (len(x)*len(y))
        # Larger groups need stronger internal evidence, without a fixed group size.
        if affinity < .54 + .032 * (len(x) + len(y) - 2):
            continue
        if y[0] in locked:
            x, y = y, x
        merged = x + y
        for k in merged:
            clusters[k] = merged
    return [(ids, locked.get(ids[0])) for key, ids in clusters.items() if key == ids[0]]


def _objective(data, rows, ids, weights):
    """Use the most representative assessable action, keeping the exact source visible."""
    def score(k):
        role = rows[k]["role"]
        goal = data["ideas"][k].get("objective") or ""
        return (sum(weights.get(tuple(sorted((k, j))), 0) for j in ids) / len(ids)
                + .4 * bool(goal) + .18 * (role in ("PROCEDURE", "APPLICATION", "FORMULA"))
                - .35 * (role in ("EXAMPLE", "MISCONCEPTION", "CONDITION")) - len(goal) / 500)

    anchor = max(sorted(ids), key=score)
    row = rows[anchor]
    goal = (data["ideas"][anchor].get("objective") or "").strip().rstrip(".")
    if not goal or re.match(r"^(learn|know|understand)\b", goal, re.I):
        action = {"INTERPRETATION": "Evaluate the interpretation", "EVIDENCE": "Assess the evidence",
                  "PROCEDURE": "Demonstrate the procedure", "DISTINCTION": "Explain the distinction",
                  "FORMULA": "Apply the formula"}.get(row["role"], "Explain")
        goal = f"{action} — {row['title']}"
        row["checks"].append("Draft wording from title")
    # Give source-dependent actions an explicit topic when the group has one.
    concepts = set(row["concepts"])
    for k in ids:
        concepts.intersection_update(rows[k]["concepts"])
    if len(concepts) == 1 and len(ids) > 1:
        topic = next(iter(concepts))
        roles = Counter(rows[k]["role"] for k in ids)
        if roles["INTERPRETATION"] > 1:
            return "Compare interpretations of " + topic, anchor
        if not row["original_objective"]:
            if roles["EVIDENCE"] and roles["INTERPRETATION"]:
                return "Evaluate the evidence for an interpretation of " + topic, anchor
            if roles["DEFINITION"] and roles["EXAMPLE"]:
                return "Identify an example of " + topic + " using its definition", anchor
            if roles["CONDITION"] and roles["DEFINITION"]:
                return "Explain the conditions required for " + topic, anchor
            if roles["PROCEDURE"] > 1:
                return "Demonstrate the steps of " + topic, anchor
            if roles["CAUSE_AND_EFFECT"]:
                return "Explain a cause and its effect in " + topic, anchor
        if topic.casefold() not in goal.casefold():
            goal = topic + " · " + goal
    return goal, anchor


def _routes(groups, needs):
    owner = {i["id"]: n for n, g in enumerate(groups) for i in g["ideas"]}
    edges = defaultdict(set)

    def reaches(start, target):
        stack, seen = [start], set()
        while stack:
            p = stack.pop()
            if p == target:
                return True
            if p not in seen:
                stack.extend(edges[p])
                seen.add(p)
        return False

    for a, bs, kind in needs:
        if a not in owner or not set(bs) <= owner.keys():
            continue
        n = owner[a]
        before = sorted({owner[b] for b in bs} - {n})
        if not before:
            continue
        if any(reaches(p, n) for p in before):
            groups[n]["checks"].append("Conflicting prerequisite route withheld")
            continue
        edges[n].update(before)
        groups[n]["routes"].append(dict(groups=before, kind=kind, conclusion=a, premises=bs))


def generate(data, graph, previous=()):
    """Build a fresh draft, or extend an earlier proposal without combining its groups."""
    related, needs = _links(data, data["ideas"].keys())
    rows = _records(data, graph, related)
    # Only explicit learning requirements, never mere source order.
    for a, row in rows.items():
        clause = re.search(r"\b(?:requires prior knowledge of|first learn|prerequisite is)\s+(.+?)[.!?]?$",
                           row["claim"] or "", re.I)
        if clause:
            matches = [k for k, other in rows.items() if k != a and row["subject"] == other["subject"]
                       and other["title"].casefold() == clause[1].casefold()]
            if len(matches) == 1:
                needs.append((a, matches, "Explicit wording"))
    weights = _scores(data, graph, rows, related)
    known = {i["id"] for g in previous for i in g["ideas"]}
    groups = []
    for ids, seed in _cluster(rows, weights, previous):
        goal, anchor = _objective(data, rows, ids, weights)
        checks = []
        if previous:
            for k in set(ids) - known:
                rows[k]["change"] = "Extend objective" if seed else "Propose new objective"
                if any(note.startswith(("Possible duplicate", "Compare scope", "Open duplicate")) for note in rows[k]["checks"]):
                    rows[k]["change"] = "Review overlap before adding"
        if seed:
            if any(rows[k]["subject"] != seed["subject"] for k in ids):
                checks.append("Review previous subject placement")
            goal = seed["objective"]
            if len(ids) > len(seed["ideas"]):
                checks.append("New material proposed for an existing objective")
        if sum(rows[k]["role"] == "INTERPRETATION" for k in ids) > 1:
            checks.append("Keep distinct interpretations and check their attribution")
        if len(ids) > 5 or len({c for k in ids for c in rows[k]["concepts"]}) > 1:
            checks.append("Check that the representative objective covers every idea")
        evidence = Counter()
        for a, b in combinations(ids, 2):
            if set(rows[a]["concepts"]) & set(rows[b]["concepts"]):
                evidence["shared concept"] += 1
            if frozenset((a, b)) in related:
                evidence["direct link"] += 1
        groups.append(dict(evidence=dict(evidence), subject=seed["subject"] if seed else rows[anchor]["subject"],
                           objective=goal, anchor=anchor, ideas=[rows[k] for k in ids],
                           checks=checks, routes=[]))
    _routes(groups, needs)
    return groups
