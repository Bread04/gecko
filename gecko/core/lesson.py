"""The lesson map and the teaching cycle, held in code (SPEC §8.1, R3a).

    broken_map(args, previous, progress, notes) -> str | None   why a map cannot be shown (notes: the notes text)
    notes_lines(notes)                          -> list[str]      the notes lines, numbered from 1 for Gecko and the app
    card_out_of_order(args, cycle, plan, shown) -> str | None    why a teacher card breaks the cycle
    after_card(cycle, args)                     -> dict           the cycle once the card is shown
    after_answer(cycle, progress, ev)           -> dict | None    the cycle once code has marked the answer
    after_confusion(cycle)                      -> dict | None    the cycle once the student says they are lost
    bad_teaching(args, cycle)                   -> str | None     why a teaching say is sent back (its approach)
    owes_step_back(cycle)                       -> bool           a third miss: a prerequisite must join the map
    missing_step_back(args, previous, cycle)    -> str | None     why a map does not step back far enough

Decision rules (hardened design): a first miss is repaired with a smaller step; a second miss, or a student
who says they don't understand, needs a different way of teaching; a third miss steps back to a prerequisite.
A right pick that the student says was a guess counts as a miss, never as a pass.

A map idea holds several reasoning steps. Each step runs predict -> teach -> check. An idea turns
`taught` only when every step on it has passed its check and the last passed check was a transfer
question. `known` is what the probe found: an idea cannot become known once the map is shown.
"""
from __future__ import annotations

from gecko.core.cards import CHECK_KINDS


def notes_lines(notes: str) -> list[str]:
    """The lines of the notes that hold text. Gecko and the app number them the same way, from 1."""
    return [line.strip() for line in (notes or "").split("\n") if line.strip()]


def broken_map(args: dict, previous: dict | None, progress: dict, notes: str) -> str | None:
    nodes, edges = args["nodes"], args["edges"]
    ids = [n["id"] for n in nodes]
    if not ids:
        return "the map has no ideas"
    if len(set(ids)) != len(ids):
        return "two ideas share an id"
    undecided = [n["idea"] for n in nodes if not isinstance(n.get("skipped"), bool)]
    if notes and undecided:  # flagging what the notes leave out is the point of reading them
        return ("this map is for lecture notes, so set skipped true or false on every idea: true when the notes "
                f"need the idea but never write it down. Undecided: {'; '.join(undecided)}")
    count = len(notes_lines(notes))
    off_page = [n["idea"] for n in nodes if not (isinstance(n.get("line"), int) and 1 <= n["line"] <= count)]
    if notes and off_page:  # each page of the lesson points back at the line of the notes it explains
        return (f"this map is for lecture notes, so set line on every idea: the number (1 to {count}) of the notes "
                f"line it explains, or for a skipped idea the line where the notes skip it. Missing or wrong: "
                f"{'; '.join(off_page)}")
    for e in edges:
        for end in (e["from"], e["to"]):
            if end not in ids:
                return f"an edge points to '{end}', which is not an idea on the map"
    goals = [n["id"] for n in nodes if n["status"] == "goal"]
    if len(goals) != 1:
        return f"the map needs exactly one goal idea (it has {len(goals)})"
    after = {i: [] for i in ids}
    before = {i: [] for i in ids}
    for e in edges:
        after[e["from"]].append(e["to"])
        before[e["to"]].append(e["from"])
    if _has_loop(ids, after):
        return "the map has a loop: an idea cannot need itself, even through other ideas"
    reaches = _reaching(goals[0], before)
    off = [n["idea"] for n in nodes if n["id"] not in reaches]
    if off:
        return f"these ideas are not on a path to the goal, so leave them off the map: {'; '.join(off)}"
    status = {n["id"]: n["status"] for n in nodes}
    byid = {n["id"]: n for n in nodes}
    for n in nodes:
        if n["status"] == "known" and any(status[p] not in ("known",) for p in before[n["id"]]):
            return (f"'{n['idea']}' is known, but it needs an idea that is not known. Known ideas sit only at "
                    "the bottom of the map")
    nows = [n for n in nodes if n["status"] == "now"]
    if len(nows) > 1:
        return "mark only one idea now: the one you teach next. The other ideas still to learn stay gap"
    if not nows and any(n["status"] == "gap" for n in nodes):
        return ("mark the idea you teach next as now (exactly one), so the student sees where they are. The other "
                "ideas still to learn stay gap")
    for n in nows:
        missing = [byid[p]["idea"] for p in before[n["id"]] if status[p] not in ("known", "taught")]
        if missing:
            return (f"'{n['idea']}' is marked now, but its foundations are not held yet: {'; '.join(missing)}. "
                    "Mark now an idea whose prerequisites are all known or taught")
    if previous:
        was = {n["id"]: n["status"] for n in previous["nodes"]}
        for n in nodes:
            if n["status"] == "known" and was.get(n["id"], "known") != "known":
                return (f"'{n['idea']}' was not known when the map was shown, so it cannot become known now. "
                        "Teach it, and mark it taught once its checks pass")
    for n in nodes:
        if n["status"] == "taught" and not is_taught(progress.get(n["id"])):
            return (f"'{n['idea']}' cannot be marked taught yet: every step on it must pass its check card, and "
                    "the last passed check must be a transfer question (transfer: true)")
    if previous is None and not str(args.get("story") or "").strip():  # the route first, so the ideas link up
        return ("give the map a story: two or three sentences that tell the route from what the student holds to "
                "the goal, each idea answering the question the one before it leaves open, and name one running "
                "example you will come back to in every idea")
    no_why = [n["idea"] for n in nodes if n["status"] != "known" and not str(n.get("why") or "").strip()]
    if no_why:
        return ("set why on every idea still to learn: the question it answers on the way to the goal, which the "
                f"idea before it leaves open. Missing: {'; '.join(no_why)}")
    return None


def _has_loop(ids: list[str], after: dict) -> bool:
    state = {}

    def visit(i: str) -> bool:
        state[i] = 1
        for j in after[i]:
            if state.get(j) == 1 or (j not in state and visit(j)):
                return True
        state[i] = 2
        return False

    return any(i not in state and visit(i) for i in ids)


def _reaching(goal: str, before: dict) -> set[str]:
    seen, todo = {goal}, [goal]
    while todo:
        for p in before[todo.pop()]:
            if p not in seen:
                seen.add(p)
                todo.append(p)
    return seen


def is_taught(p: dict | None) -> bool:
    return bool(p and p.get("passed", 0) >= 1 and not p.get("open") and p.get("last_transfer"))


def card_out_of_order(args: dict, cycle: dict | None, plan: dict | None, shown: list,
                      progress: dict | None = None) -> str | None:
    """A teacher card must fit the step it belongs to. Returns the reason it is sent back, or None."""
    if not plan:
        return "show the lesson map with plan before teaching"
    node = args.get("node", "")
    ideas = {n["id"]: n for n in plan["nodes"]}
    if node not in ideas:
        return f"'node' must be the id of an idea on the map ({', '.join(ideas)})"
    if ideas[node]["status"] == "known":
        return f"'{ideas[node]['idea']}' is already known: teach the ideas that are gaps"
    stage = cycle["stage"] if cycle else None
    if args["kind"] == "predict":
        if stage:
            return ("this step is still open: it needs its check card before a new step starts. Teach the step "
                    "with say, then ask a check card")
        now = next((i for i, n in ideas.items() if n["status"] == "now"), None)
        target = now or next((i for i, n in ideas.items() if n["status"] == "goal"), node)
        if node != target:
            return (f"a new step opens on the idea learning now: '{ideas[target]['idea']}' (node {target}). If you "
                    "want to move on, first mark the idea taught and the next one now with plan")
        return None
    if args["kind"] in CHECK_KINDS:
        passed = (progress or {}).get(node, {}).get("passed", 0)
        if not stage and args.get("transfer") and passed:
            return None  # a transfer check on an idea whose steps have passed: no new step, so no predict
        if not stage:
            return "a step starts with a predict card: ask the student to predict before you teach and check"
        if cycle["node"] != node:
            return f"the open step is on '{ideas[cycle['node']]['idea']}': check that step first"
        if not any(name == "say" for name, _ in shown):
            return "teach the step with say first, then ask the check card"
        return None
    return f"while teaching, ask predict or check cards (or recall / explain), not {args['kind']}"


APPROACHES = ["worked numbers", "algebra", "picture", "contrast", "analogy", "plain words"]
SWITCH_AFTER = 2  # misses on one step before it must be taught a different way
STEP_BACK_AFTER = 3  # misses on one step before a prerequisite joins the map


def _step(node: str, stage: str, cycle: dict | None) -> dict:
    """The open step, keeping what it has learned about this student (misses, ways tried) while on one idea."""
    keep = cycle if cycle and cycle.get("node") == node else {}
    return {"node": node, "stage": stage, "misses": keep.get("misses", 0),
            "approaches": list(keep.get("approaches", [])), "switch": keep.get("switch", False)}


def after_card(cycle: dict | None, args: dict) -> dict:
    if args["kind"] == "predict":
        return _step(args["node"], "predicted", cycle)
    return _step(args["node"], "checking", cycle)  # a transfer check may open a step at this stage


def after_answer(cycle: dict | None, progress: dict, ev: dict) -> dict | None:
    """Code moves the step on: a passed check closes it, a miss (or a guess) keeps it open for a repair."""
    if not cycle or cycle["stage"] != "checking" or ev["kind"] not in CHECK_KINDS:
        return cycle
    p = progress.setdefault(cycle["node"], {"passed": 0, "open": False, "last_transfer": False})
    if ev["correct"] is True and not ev.get("guessed"):
        p.update(passed=p["passed"] + 1, open=False, last_transfer=bool(ev["transfer"]))
        return None
    if ev["correct"] is False or ev.get("guessed"):
        p["open"] = True
        step = _step(cycle["node"], "repair", cycle)
        step["misses"] += 1
        step["switch"] = step["switch"] or step["misses"] >= SWITCH_AFTER
        return step
    return cycle  # a free answer not judged yet: the grade tool moves it on


def after_confusion(cycle: dict | None) -> dict | None:
    """The student says they are lost inside a step: teach it again, a different way."""
    if not cycle:
        return cycle
    stage = "repair" if cycle["stage"] == "checking" else cycle["stage"]
    step = _step(cycle["node"], stage, cycle)
    step["switch"] = True
    return step


def owes_step_back(cycle: dict | None) -> bool:
    return bool(cycle) and cycle.get("misses", 0) >= STEP_BACK_AFTER


def bad_teaching(args: dict, cycle: dict | None) -> str | None:
    """Teaching inside an open step names its approach; after a second miss it must be a new one."""
    if not cycle or cycle["stage"] not in ("predicted", "repair") or owes_step_back(cycle):
        return None
    approach = args.get("approach")
    if approach not in APPROACHES:
        return ("teaching inside a step names its approach: set approach to one of "
                f"{', '.join(APPROACHES)}, so a step the student misses can be taught a different way")
    if cycle.get("switch") and approach in cycle["approaches"]:
        return ("the student has not got this step the way you taught it, so teach it a different way. Already "
                f"tried: {', '.join(cycle['approaches'])}. Choose another approach from {', '.join(APPROACHES)}")
    return None


def after_teaching(cycle: dict, args: dict) -> dict:
    step = _step(cycle["node"], cycle["stage"], cycle)
    if args.get("approach") in APPROACHES and args["approach"] not in step["approaches"]:
        step["approaches"].append(args["approach"])
        step["switch"] = False
    return step


def missing_step_back(args: dict, previous: dict | None, cycle: dict | None) -> str | None:
    """After a third miss, the map gains a prerequisite of the stuck idea, and teaching starts there."""
    if not owes_step_back(cycle):
        return None
    old = {n["id"] for n in (previous or {}).get("nodes", [])}
    status = {n["id"]: n["status"] for n in args["nodes"]}
    new = {e["from"] for e in args["edges"] if e["to"] == cycle["node"] and e["from"] not in old}
    if not any(status.get(i) == "now" for i in new):
        return ("the student missed this step three times, so step back: add a new prerequisite idea with an "
                f"edge into '{cycle['node']}', mark it now, and mark '{cycle['node']}' gap")
    return None
