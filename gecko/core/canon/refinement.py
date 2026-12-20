"""Read-only second pass. The comparison draft is never an input to refinement."""
from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations
import re

from gecko.core.canon import curriculum, resolve, store
from gecko.core.model import SentenceEncoder

ACTIONS = {
    "Verify": "check verify test diagnose detect",
    "Apply": "apply use execute compute calculate evaluate solve estimate perform demonstrate",
    "Justify": "derive prove justify show",
    "Compare": "distinguish contrast compare classify",
    "Identify": "name identify recognise recognize state define describe",
    "Explain": "explain interpret outline",
}
ACTION = {word: action for action, words in ACTIONS.items() for word in words.split()}
CRITERIA = {
    "Verify": "Check a new example independently, identify any error and justify the verdict.",
    "Apply": "Choose a method for a new case, show the steps and check the result.",
    "Justify": "Start from the stated premises and justify each step without a hint.",
    "Compare": "Give a distinguishing feature and use it to classify a new example.",
    "Identify": "Identify the relevant feature in a new example and explain the choice.",
    "Explain": "Explain the connection in your own words and illustrate it with a new example.",
}
SUPPORT = {"EXAMPLE", "MISCONCEPTION", "CONDITION", "EXCEPTION", "INTUITION", "EVIDENCE"}


def _action(row):
    verb = (row["original_objective"] or " ").partition(" ")[0].casefold()
    return ACTION.get(verb, {"PROCEDURE": "Apply", "APPLICATION": "Apply", "DISTINCTION": "Compare",
                             "DEFINITION": "Identify"}.get(row["role"], "Explain"))


def _terms(text):
    tokens = set(re.findall(r"\w{3,}", text.casefold())) - resolve.STOP - ACTION.keys()
    return {t[:-1] if len(t) > 4 and t.endswith("s") else t for t in tokens}


def _profile(data, row):
    idea = data["ideas"][row["id"]]
    labels, topics = set(), set()
    for c in idea.get("concepts", []):
        concept = data["concepts"][c]
        labels.update(title.strip().casefold() for title in [concept["title"], *concept.get("aliases", [])]
                      if title.strip())
        topics.update(concept.get("topics", []))
    terms = _terms(" ".join([row["title"], row["original_objective"], *idea.get("aliases", [])]))
    return labels, topics, terms, _action(row)


def _affinities(data, rows, owners, similarities):
    sizes = Counter(owners.values())
    profiles = {k: _profile(data, row) for k, row in rows.items()}
    links = defaultdict(set)
    for r in data.get("relations", {}).values():
        if r.get("status") not in ("archived", "flagged"):
            pair = frozenset(store.resolve(data, r[k]) for k in ("source", "target"))
            links[pair].add(r["type"])
    primary = {k: _terms(row["title"] + " " + row["original_objective"]) for k, row in rows.items()}
    weights = {}
    for a, b in combinations(sorted(rows), 2):
        x, y = rows[a], rows[b]
        if x["subject"] != y["subject"]:
            continue
        cx, tx, wx, ax = profiles[a]
        cy, ty, wy, ay = profiles[b]
        link = links.get(frozenset((a, b)), set())
        same = bool(cx & cy)
        shared = len(wx & wy) / max(1, len(wx | wy))
        support = x["role"] in SUPPORT or y["role"] in SUPPORT
        # A prerequisite is evidence of ordering, not equivalence of learning tasks.
        complementary = bool(link & {"EXPLAINS", "APPLIES_TO", "CONTRASTS_WITH"})
        strength = .31 * (owners[a] == owners[b]) + .39 * same + .07 * bool(tx & ty)
        strength += .13 * (ax == ay) + .07 * support + .8 * shared + .25 * complementary
        context = _terms(" ".join(cx & cy))
        agreement = primary[a] & primary[b]
        similarity = similarities.get((a, b))
        if similarity is not None:
            # Similarity measures relatedness only. Preserve boundaries for different tasks.
            strength = .48 * strength + .84 * similarity
            if owners[a] == owners[b]:
                strength += .08
            elif min(sizes[owners[a]], sizes[owners[b]]) > 1:
                # Two established groups need more evidence than a stray fragment.
                strength -= .10 if ax == ay else .16
            elif (cx or cy) and not same and not complementary:
                strength -= .08
            if not cx and not cy:
                strength += .20
            if "EQUIVALENT_TO" in link:
                strength += .6
        if similarity is None and owners[a] != owners[b] and not complementary and not agreement and "EQUIVALENT_TO" not in link:
            continue
        if similarity is None and owners[a] != owners[b] and not complementary and (shared < .10 or not (wx & wy) - context
                                                             or len(agreement) < 2 and shared < .2):
            strength -= .23
        if not same and not complementary and shared < .18 and (similarity is None or similarity < .48):
            strength -= .18
        if {ax, ay} == {"Justify", "Apply"} and not support:
            strength -= .4
        if "EQUIVALENT_TO" in link:
            strength += .85
        if strength > 0:
            weights[a, b] = strength
    return weights


def _memberships(rows, weights):
    """Reconsider weak links, then attach isolated ideas to the closest coherent group."""
    sets = [members for members, _ in curriculum._cluster(rows, weights, ())]
    clusters = {key: members for members in sets for key in members}

    def score(a, b):
        return weights.get(tuple(sorted((a, b))), 0)

    for k in sorted(rows):
        if len(clusters[k]) > 1:
            continue
        candidates = []
        for group in sets:
            if not group or k in group:
                continue
            links = [score(k, p) for p in group]
            affinity = .6 * max(links) + .4 * sum(links) / len(links)
            if affinity >= .55 + .022 * (len(group) - 1):
                candidates.append((affinity, group))
        if candidates:
            best = max(candidates)[1]
            clusters[k].clear()
            best.append(k)
            clusters[k] = best
    return [members for members in sets if members]


def _wording(group, row):
    objective = group["objective"].split(" · ", 1)[-1]
    action = _action(row)
    if objective.startswith("Compare interpretations"):
        action = "Compare"
    # Keep whole phrases. In particular never split on commas or "by" inside notation.
    short = objective
    head = re.match(r"^(Check|Verify|Compute|Calculate|Derive|Solve|Estimate|Identify|Evaluate) (.+?) (?:using|by applying|by substituting|by differentiating|without) ", objective)
    if head and not re.search(r"\b(a|the|of|at|to|in|an)$", head[2]):
        short = head[1] + " " + head[2]
    if len(short.split()) > 9 or len(short) > 68 or "$" in short or " — " in short:
        short = row["title"]
        if len(group["ideas"]) > 1 and group["concepts"]:
            topic = group["concepts"][0]
            if len(topic.split()) <= 7:
                short = topic + " · " + {
                    "Apply": "Method", "Verify": "Checking a result", "Identify": "Key features",
                    "Justify": "Reasoning", "Compare": "Distinctions", "Explain": "How it works",
                }[action]
    group["display_title"] = short.rstrip(".")
    group["objective"] = objective
    criterion = CRITERIA[action]
    if objective.startswith("Compare interpretations"):
        criterion = "Attribute each account, cite supporting evidence and explain where the accounts disagree."
    if any(i["assumptions"] or i["role"] == "CONDITION" for i in group["ideas"]):
        criterion += " State which conditions must hold."
    if len(group["ideas"]) > 1 and not objective.startswith("Compare interpretations"):
        peer = next(i for i in group["ideas"] if i["id"] != row["id"])
        criterion += " Explain whether this related idea applies — “" + peer["title"] + "”."
    group["criterion"] = criterion
    group["action"] = action


def _dependencies(data, groups, rows):
    """Validate each route independently. Keep the reason for withholding a route."""
    owners = {i["id"]: n for n, g in enumerate(groups) for i in g["ideas"]}
    _, needs = curriculum._links(data, data["ideas"].keys())
    for step in data.get("steps", {}).values():
        if step.get("status") not in ("archived", "flagged") and not set(step["premises"]) <= data["ideas"].keys():
            needs.append((store.resolve(data, step["conclusion"]), step["premises"], "Route"))
    for rel in data.get("relations", {}).values():
        if (rel.get("status") not in ("archived", "flagged") and rel["type"] in {"REQUIRES", "DERIVED_FROM"}
                and rel["target"] not in data["ideas"]):
            needs.append((store.resolve(data, rel["source"]), [rel["target"]], rel["type"]))
    for key, row in rows.items():
        match = re.search(r"\b(?:requires prior knowledge of|first learn|prerequisite is)\s+(.+?)[.!?]?$",
                          row["claim"], re.I)
        if match:
            ids = [k for k, other in rows.items() if k != key and other["subject"] == row["subject"]
                   and other["title"].casefold() == match[1].casefold()]
            if len(ids) == 1:
                needs.append((key, ids, "Explicit wording"))
    edges = defaultdict(set)

    def cycles(start, goal):
        stack, visited = [start], set()
        while stack:
            n = stack.pop()
            if n == goal:
                return True
            if n not in visited:
                visited.add(n)
                stack.extend(edges[n])
        return False

    # Prefer direct requirements to individual, alternative reasoning steps.
    for a, premises, kind in sorted(needs, key=lambda item: (item[2] == "Route", item[0], item[1])):
        if a not in owners:
            continue
        n = owners[a]
        group = groups[n]
        before = sorted({owners[b] for b in premises if b in owners} - {n})
        route = dict(groups=before, kind=kind, conclusion=a, premises=premises)
        if not set(premises) <= owners.keys():
            reason = "Premise outside the visible map"
        elif any(cycles(p, n) for p in before):
            reason = "Cycle between objectives"
        elif a in premises:
            reason = "Self-reference"
        else:
            edges[n].update(before)
            if (before or kind == "Route") and route not in group["routes"]:
                group["routes"].append(route)
            continue
        group["withheld"].append(dict(**route, reason=reason))
        if reason not in group["checks"]:
            group["checks"].append(reason)


def refine(data, initial, encoder: SentenceEncoder | None = None):
    """Refine a fresh automatic pass without modifying its labels, memberships or routes."""
    owners = {i["id"]: n for n, g in enumerate(initial) for i in g["ideas"]}
    rows = {i["id"]: deepcopy(i) for g in initial for i in g["ideas"]}
    similarities = {}
    if encoder is not None:
        keys = sorted(rows)
        texts = [". ".join(dict.fromkeys(t for t in (rows[k]["title"], rows[k]["claim"],
                                                       rows[k]["original_objective"]) if t)) for k in keys]
        matrix = encoder.similarities(texts)
        similarities = {(keys[i], keys[j]): round(matrix[i][j], 5) for i, j in combinations(range(len(keys)), 2)}
    weights = _affinities(data, rows, owners, similarities)
    groups = []
    for ids in _memberships(rows, weights):
        objective, anchor = curriculum._objective(data, rows, ids, weights)
        items = [rows[k] for k in ids]
        shared = Counter(c for item in items for c in item["concepts"])
        common = [c for c, count in shared.most_common() if count > 1]
        checks = []
        if len(ids) > 1 and not common:
            checks.append("Check the connection across concepts")
        if len(ids) > 6:
            checks.append("Check that one task covers the full objective")
        if len({tuple(i["assumptions"]) for i in items}) > 1:
            checks.append("Different assumptions · retain the scope of each claim")
        if sum(i["role"] == "INTERPRETATION" for i in items) > 1:
            checks.append("Check attribution of the different interpretations")
        group = dict(subject=rows[anchor]["subject"], ideas=items, anchor=anchor, objective=objective,
                     concepts=common, checks=checks, routes=[], withheld=[], evidence={})
        if similarities and len(ids) > 1:
            scores = [similarities[tuple(sorted(pair))] for pair in combinations(ids, 2)]
            group["similarity"] = round(sum(scores) / len(scores), 2)
            if min(scores) < .15:
                checks.append("Weak semantic link · review scope")
        _wording(group, rows[anchor])
        groups.append(group)
    labels = Counter(g["display_title"] for g in groups)
    for group in groups:
        if labels[group["display_title"]] > 1:
            group["display_title"] = rows[group["anchor"]]["title"]
    _dependencies(data, groups, rows)
    return groups
