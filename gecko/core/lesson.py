"""The lesson map and the teaching cycle, held in code (SPEC §8.1, R3a).

    broken_map(args, previous, progress, notes) -> str | None   why a map cannot be shown (notes: the notes text)
    notes_lines(notes)                          -> list[str]      the notes lines, numbered from 1 for Gecko and the app
    bad_page(args, cycle, plan, pages, words)   -> str | None     why a lesson page cannot be shown
    bad_parts(args, idea, repairing, words)     -> str | None     why a part of a page does not do its job
    bad_check(args, cycle, plan)                -> str | None     why a teacher's question card breaks the cycle
    copied(args, page_text)                     -> bool           the right choice is written on the page
    sums_only(args)                             -> bool           a first check whose choices are bare numbers
    after_page(cycle, args)                     -> dict           the cycle once the page is shown
    after_card(cycle, args)                     -> dict           the cycle once the card is shown
    after_answer(cycle, progress, ev)           -> dict | None    the cycle once code has marked the answer
    after_confusion(cycle)                      -> dict | None    the cycle once the student says they are lost
    owes_step_back(cycle)                       -> bool           a prerequisite must join the map first
    missing_step_back(args, previous, cycle)    -> str | None     why a map does not step back far enough

Teach first (ADR 0005): an idea is taught on a page (notes, then a worked example on the running example),
and only then checked with a question about it. Questions test what the page taught; they never teach.

Decision rules (hardened design): a missed check is diagnosed, and the repair page names the mistake.
The mistake decides how it is taught again: a concept mistake gets a picture, an analogy, a contrast or plain
words; a procedure mistake gets worked steps; a slip gets a smaller step; a missing foundation steps back.
A second miss, or a student who says they don't understand, needs a way of teaching not tried yet; a third
miss steps back to a prerequisite. A right pick the student says was a guess counts as a miss.
A passed check is followed by a transfer check (the idea in a new situation). An idea turns `taught` only
when its last passed check was a transfer. `known` is what the probe found: a gap cannot become known.
A premise the probe left untested is marked `check` (ADR 0008): it is neither held nor a gap, so nothing is
built on it until one check card measures it. A pass makes it known; a miss makes it a gap to teach.
"""
from __future__ import annotations

import re

from gecko.core.cards import CHECK_KINDS


MAX_IDEA_WORDS = 6  # an idea's name on the map; a piece of maths counts as one word
MATHS_SPAN = re.compile(r"\$\$.+?\$\$|\$[^$]+\$", re.S)


def _name_words(text: str) -> int:
    return len(MATHS_SPAN.sub(" M ", text or "").split())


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
    long = [n["idea"] for n in nodes if _name_words(n["idea"]) > MAX_IDEA_WORDS]
    if long:  # the map is read at a glance; the full statement goes in 'says' (user feedback, 2026-12-06)
        return (f"each idea's name is at most {MAX_IDEA_WORDS} words, like a textbook heading (for example "
                "'Variance of the sample mean'). Put the full statement in 'says', one sentence, shown at the top "
                f"of its page. Too long: {'; '.join(long)}")
    unsaid = [n["idea"] for n in nodes if n["status"] != "known" and not str(n.get("says") or "").strip()]
    if unsaid:
        return ("set 'says' on every idea still to learn: the idea itself in one sentence, the claim the page "
                f"teaches. Missing: {'; '.join(unsaid)}")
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
        if n["status"] == "check" and any(status[p] not in ("known", "check") for p in before[n["id"]]):
            return (f"'{n['idea']}' is marked check, but it needs an idea still to learn. A premise to check "
                    "rests only on known ideas or other premises to check")
    nows = [n for n in nodes if n["status"] == "now"]
    if len(nows) > 1:
        return "mark only one idea now: the one you teach next. The other ideas still to learn stay gap"
    if not nows and any(n["status"] == "gap" for n in nodes) and not any(n["status"] == "check" for n in nodes):
        return ("mark the idea you teach next as now (exactly one), so the student sees where they are. The other "
                "ideas still to learn stay gap")
    for n in nows:
        missing = [byid[p]["idea"] for p in before[n["id"]] if status[p] not in ("known", "taught")]
        unchecked = [byid[p]["idea"] for p in before[n["id"]] if status[p] == "check"]
        if unchecked:
            return (f"'{n['idea']}' is marked now, but it rests on a premise not checked yet: "
                    f"{'; '.join(unchecked)}. Ask its check card first: nothing is built on an untested premise. "
                    "Ideas that rest on it wait as gap")
        if missing:
            return (f"'{n['idea']}' is marked now, but its foundations are not held yet: {'; '.join(missing)}. "
                    "Mark now an idea whose prerequisites are all known or taught")
    if previous:
        was = {n["id"]: n["status"] for n in previous["nodes"]}
        for n in nodes:
            if n["status"] == "check" and n["id"] in was and was[n["id"]] != "check":
                return (f"'{n['idea']}' is on the map already, so it cannot become check: only an idea new to the "
                        "map, a premise nobody has tested, is marked check")
            if n["status"] != "known" or was.get(n["id"], "known") == "known":
                continue
            if was[n["id"]] == "check":
                if not checked(progress.get(n["id"])):
                    return (f"'{n['idea']}' is still to check: it turns known only once its check card passes. "
                            "A missed check makes it a gap to teach")
                continue
            return (f"'{n['idea']}' was not known when the map was shown, so it cannot become known now. "
                    "Teach it, and mark it taught once its checks pass")
    for n in nodes:
        if n["status"] == "taught" and not is_taught(progress.get(n["id"])):
            return (f"'{n['idea']}' cannot be marked taught yet: its check must pass, and the last passed check "
                    "must be a transfer question (transfer: true)")
    if previous is None and not str(args.get("story") or "").strip():  # the route first, so the ideas link up
        return ("give the map a story: two or three sentences that tell the route from what the student holds to "
                "the goal, each idea answering the question the one before it leaves open")
    if previous is None and not str(args.get("example") or "").strip():  # pinned on screen for the whole lesson
        return ("name the running example in 'example': one concrete problem, written out in full with its "
                "numbers, that every page comes back to. It stays pinned on the student's screen, so a question "
                "can refer to it")
    no_why = [n["idea"] for n in nodes if n["status"] not in ("known", "check") and not str(n.get("why") or "").strip()]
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


HELD = ("known", "taught")


def settle_map(args: dict) -> list[str]:
    """Code settles two things the model kept getting stuck on, before the map's rules are read, and says what
    it changed. A premise to check that rests on an idea still to learn is no premise: it is taught as a gap,
    and its own check card measures it. A premise to check that leads nowhere near the goal is left off.
    When that leaves the idea marked now on foundations not held, now moves to the first idea that can start."""
    nodes, edges = args.get("nodes") or [], args.get("edges") or []
    ids = {n.get("id") for n in nodes}
    if not any(n.get("status") == "goal" for n in nodes) or any(e.get("from") not in ids or e.get("to") not in ids
                                                                 for e in edges):
        return []  # a map broken in other ways gets the usual refusal
    notes = []
    before = {i: [] for i in ids}
    for e in edges:
        before[e["to"]].append(e["from"])
    goal = next(n["id"] for n in nodes if n["status"] == "goal")
    if _has_loop(list(ids), {i: [e["to"] for e in edges if e["from"] == i] for i in ids}):
        return []
    reaches = _reaching(goal, before)
    stray = [n for n in nodes if n["status"] == "check" and n["id"] not in reaches]
    if stray:
        gone = {n["id"] for n in stray}
        args["nodes"] = nodes = [n for n in nodes if n["id"] not in gone]
        args["edges"] = edges = [e for e in edges if e["from"] not in gone and e["to"] not in gone]
        before = {i: [p for p in ps if p not in gone] for i, ps in before.items() if i not in gone}
        notes.append("left off the map, as they lead nowhere near the goal: " + "; ".join(n["idea"] for n in stray))
    status = {n["id"]: n["status"] for n in nodes}
    taught_now = []
    changed = True
    while changed:  # a check resting on a demoted check is demoted too
        changed = False
        for n in nodes:
            if n["status"] == "check" and any(status[p] not in ("known", "check") for p in before[n["id"]]):
                n["status"] = status[n["id"]] = "gap"
                taught_now.append(n["idea"])
                changed = True
    if taught_now:
        notes.append("turned from check into gap, as each rests on an idea still to learn, so it is taught and its "
                     "check card measures it: " + "; ".join(taught_now))
        if not any(s == "check" for s in status.values()):
            for n in nodes:
                if n["status"] == "now" and any(status[p] not in HELD for p in before[n["id"]]):
                    n["status"] = status[n["id"]] = "gap"
            if not any(s == "now" for s in status.values()):
                start = next((n for n in nodes if n["status"] == "gap"
                              and all(status[p] in HELD for p in before[n["id"]])), None)
                if start:
                    start["status"] = status[start["id"]] = "now"
                    notes.append(f"'{start['idea']}' is now the idea taught first")
    return notes


MAX_STAGES = 8  # questions the running example answers on the way to the goal
SLUG = re.compile(r"^[a-z0-9]+(?:[-_][a-z0-9]+)*$")


def finished(track: list | None, done: list) -> list:
    """The stages behind the example: every stage up to the last one finished. A stage passed over (settled by a
    premise check, or simply not needed) is behind the example too, so no page goes back to it."""
    ids = [s["id"] for s in track or []]
    last = max((ids.index(s) for s in done if s in ids), default=-1)
    return ids[:last + 1]


def bad_track(args: dict, previous: dict | None, done: list) -> str | None:
    """The running example's track (ADR 0009): the questions it answers in turn on the way to the goal. A map
    without one keeps the last; a finished stage stays as it was. `previous` is the last map or the chapter."""
    track = args.get("track") or (previous or {}).get("track")
    if not track:
        return ("give the running example a track: 2 to " f"{MAX_STAGES}" " stages, each with an 'id' (a short "
                "slug such as 'joint') and 'asks': the next question the running example answers, in order from "
                "what the student holds to the goal. Every page then develops one stage, so the example grows "
                "instead of being worked out again")
    ids = [str(s.get("id") or "") for s in track]
    if not all(SLUG.match(i) for i in ids):
        return "each stage needs an 'id': a short lowercase slug such as 'joint' or 'all-positives'"
    if len(set(ids)) != len(ids):
        return "a stage id appears twice on the track: give each stage its own id"
    if any(not str(s.get("asks") or "").strip() for s in track):
        return "each stage 'asks' the question the running example answers at that point"
    old = {s["id"]: s for s in (previous or {}).get("track") or []}
    behind = finished((previous or {}).get("track"), done)
    if [s["id"] for s in track[:len(behind)]] != behind or any(
            track[i]["asks"] != old[s]["asks"] for i, s in enumerate(behind)):
        return ("the finished stages stay at the start of the track as they were: "
                + "; ".join(f"{s} ({old[s]['asks']})" for s in behind)
                + ". Change or add only the stages still to come")
    if len(track) == len(behind):
        return ("every stage on this track is finished, so the next page has nowhere to take the example: keep "
                "the stages still to come, or add the next question it answers on the way to the goal")
    if not 2 <= len(track) <= MAX_STAGES:
        return f"the track has {len(track)} stages; give 2 to {MAX_STAGES}, each a step the example takes"
    return None


def bad_stage(args: dict, track: list | None, done: list) -> str | None:
    """A page develops the running example's current stage or the next one: never a finished stage again, and
    never a jump past what the student has seen."""
    if not track:
        return None
    ids = [s["id"] for s in track]
    done = finished(track, done)
    stage = args.get("stage")
    if not stage:
        return (f"name the 'stage' of the running example this page develops: one of {', '.join(ids)}. "
                "Each page takes the example one step further")
    if stage not in ids:
        return f"'{stage}' is not on the track. The stages are: {', '.join(ids)}"
    if stage in done:
        ahead = [i for i in ids if i not in done]
        return (f"the stage '{stage}' is finished: the student has already worked it out on the running example. "
                + (f"Develop the next stage instead ({ahead[0]}: {track[ids.index(ahead[0])]['asks']}). Do not "
                   "work out a finished stage again" if ahead else
                   "Every stage is finished: extend the track with plan before another page"))
    open_ = [i for i in ids if i not in done]
    if not open_:
        return "every stage of the track is finished: extend the track with plan (the next question the example answers)"
    if stage not in open_[:2]:
        return (f"the stage '{stage}' jumps ahead: develop the current stage ({open_[0]}: "
                f"{track[ids.index(open_[0])]['asks']}) or the one after it")
    return None


def checked(p: dict | None) -> bool:
    """A premise to check passed its check card, with no miss since."""
    return bool(p and p.get("passed", 0) >= 1 and not p.get("open"))


def unchecked_premises(args: dict, previous: dict | None, probe: dict | None, settled: bool = False) -> str | None:
    """The first map after a probe that left something untested carries it as a premise to check.
    settled: the map marked premises to check, and code then taught or dropped them (settle_map)."""
    untested = [s["untested"] for s in (probe or {}).get("strands", []) if s.get("untested")]
    if previous is not None or not untested or settled or any(n["status"] == "check" for n in args["nodes"]):
        return None
    return ("the probe left this untested: " + "; ".join(untested) + ". Untested is neither held nor a gap, so "
            "put each untested premise the goal rests on on the map as check (off the path, leave it out), and "
            "check it before building on it")


def is_taught(p: dict | None) -> bool:
    return bool(p and p.get("passed", 0) >= 1 and not p.get("open") and p.get("last_transfer")
                and (not p.get("refined") or p.get("initial_pass")))


APPROACHES = ["worked numbers", "algebra", "picture", "contrast", "analogy", "plain words"]
MISTAKES = {  # the diagnosis on a repair page -> the ways of teaching that fit it (the decision engine)
    "concept": ["picture", "analogy", "contrast", "plain words"],  # cannot explain the idea: build intuition
    "procedure": ["worked numbers", "algebra"],  # holds the idea, cannot carry out the steps: scaffold them
    "slip": APPROACHES,  # a one-off error: a smaller step, any way
    "foundation": [],  # lacks an idea this one rests on: step back on the map
}
SWITCH_AFTER = 2  # misses on one idea before it must be taught a different way
STEP_BACK_AFTER = 3  # misses on one idea before a prerequisite joins the map
MAX_PAGE_WORDS = 260  # one screen of notes; each piece of maths counts as one word
MAX_EXAMPLE_STEPS = 6
MAX_DERIVATION = 8  # lines from a known fact to the result
MAX_MISCONCEPTIONS = 3
NUMBER = re.compile(r"^[-+]?(\d+(\.\d*)?|\.\d+)%?$|^\d+/\d+$")
# Words that only make sense inside the live session: a page is read again days later, so it names what it
# means instead (review of a live page, 2026-12-06: "the notes' formula needs a top", "we already built the rows")
CONTEXT = re.compile(r"\b(?:we|you)(?:'ve| have)? (?:already|just) (?:built|did|done|found|saw|seen|showed|shown|"
                     r"worked|learned|learnt|made|met)\b|\bas (?:we|you) (?:saw|did|found|built|showed)\b|"
                     r"\bas before\b|\b(?:last|previous|earlier) (?:page|idea|lesson|section)\b|"
                     r"\b(?:top|bottom) of the fraction\b|\bthat is exactly what you\b|\bback to (?:the|our)\b|"
                     r"\bfrom before\b|\bon the [\w-]+ page\b|\bthe (?:top|bottom) (?:is|was)\b", re.IGNORECASE)
DISPLAY = re.compile(r"\$\$([^$]+)\$\$")
VAGUE_GAP = 10  # words a gap note needs to say what is missing, not only that something is


def _first_paragraph(notes: str) -> str:
    paras = (re.sub(r"^\s*\*\*[^*]{2,40}\*\*[.:]?\s*", "", p) for p in re.split(r"\n\s*\n", notes or ""))
    return next((p for p in paras if p.strip()), "")  # the first one with words, without its bold label


def _page_text(args: dict) -> list[tuple[str, str]]:
    """The parts of a page that must read on their own (the bridge links back on purpose)."""
    ex = args.get("example") or {}
    parts = [("question", args.get("question", "")), ("notes", args.get("notes", "")),
             ("result", (args.get("result") or {}).get("statement", "")),
             ("worked example", " ".join([ex.get("problem", ""), ex.get("meaning", "")]
                                         + [f"{s.get('step', '')} {s.get('why', '')}" for s in ex.get("steps") or []]))]
    parts += [("derivation", f"{d.get('line', '')} {d.get('why', '')}") for d in args.get("derivation") or []]
    parts += [("misconceptions", f"{m.get('wrong', '')} {m.get('why', '')}") for m in args.get("misconceptions") or []]
    return parts


def bad_parts(args: dict, idea: dict, repairing: bool, words, visual_kinds=("die_mean",)) -> str | None:
    """Each part of a page does its own job (review of a live page, 2026-12-06). Returns why it goes back."""
    question = re.sub(r"[\s$*]+$", "", args.get("question") or "")
    if not question.endswith("?"):
        return ("'question' is the problem this idea answers, asked on the running example, so the student wants "
                "the idea before they meet it: write it as a question, ending in '?'")
    for part, text in _page_text(args):
        said = CONTEXT.search(text or "")
        if said:
            return (f"the {part} says \"{said.group()}\", which only makes sense inside this session. The student "
                    "reads this page again days later: name the thing itself (the numerator, the joint "
                    "probability, the 10 people who have it) instead of pointing back at the conversation")
    wrongs = args.get("misconceptions") or []
    if len(wrongs) > MAX_MISCONCEPTIONS or not all(str(m.get("wrong") or "").strip() and str(m.get("why") or "").strip() for m in wrongs):
        return (f"give at most {MAX_MISCONCEPTIONS} misconceptions: each a wrong idea students really hold about this "
                "idea, and why it fails, shown on the running example")
    visual = args.get("visual")
    if visual is not None and (not isinstance(visual, dict) or visual.get("kind") not in visual_kinds):
        return "the supported visual kinds are: " + ", ".join(visual_kinds)
    tree = args.get("tree")
    if tree:
        p = [tree.get(k) for k in ("p_a", "p_b_given_a", "p_b_given_not_a")]
        if not (0 < p[0] < 1 and all(0 <= x <= 1 for x in p[1:])):
            return "the tree's probabilities must be between 0 and 1 (p_a strictly between): write 10% as 0.1"
    result = args.get("result") or {}
    statement = str(result.get("statement") or "")
    lines = args.get("derivation") or []
    if result.get("kind") == "derived" and not 2 <= len(lines) <= MAX_DERIVATION:
        return (f"the result is derived, so show it: 'derivation' holds 2 to {MAX_DERIVATION} lines from a fact the "
                "student holds (a definition, a rule already taught) to the result, each with its reason. Name any "
                "condition it needs, such as a probability that must not be 0")
    if len(lines) > MAX_DERIVATION:
        return f"the derivation has {len(lines)} lines; keep it to {MAX_DERIVATION}, each a step the student needs"
    shown = _plain(statement).rstrip(".,")
    if len(shown) >= 5 and any(shown == _plain(d).rstrip(".,") for d in DISPLAY.findall(args.get("notes", ""))):
        return ("the notes display the result as well, so the student reads it twice. The result is shown once, in "
                "'result'; the notes build up to it with the concrete case")
    if (statement and "=" in statement and not repairing and args.get("approach") == "worked numbers"
            and not re.search(r"\d", _first_paragraph(args["notes"]))):
        return ("start the notes from a concrete case with numbers (on the running example, or a smaller version of "
                "it), and only then write the general symbols. The student sees where the result comes from "
                "before they meet it")
    if idea.get("skipped") and words(args.get("gap", "")) < VAGUE_GAP:
        return ("the lecture notes skip this idea, so 'gap' says what they leave out: the missing step itself (in "
                "maths), where the notes jump over it, and why the next line needs it. \"Your notes skip this\" "
                "alone does not help")
    return None


def learning_now(plan: dict) -> str | None:
    ideas = plan["nodes"]
    now = next((n["id"] for n in ideas if n["status"] == "now"), None)
    return now or next((n["id"] for n in ideas if n["status"] == "goal"), None)


def _on_map(node: str, plan: dict | None) -> str | None:
    if not plan:
        return "show the lesson map with plan before teaching"
    ideas = {n["id"]: n for n in plan["nodes"]}
    if node not in ideas:
        return f"'node' must be the id of an idea on the map ({', '.join(ideas)})"
    if ideas[node]["status"] == "known":
        return f"'{ideas[node]['idea']}' is already known: teach the ideas that are gaps"
    return None


def _stage(cycle: dict | None, node: str) -> str | None:
    return cycle["stage"] if cycle and cycle.get("node") == node else None


def bad_page(args: dict, cycle: dict | None, plan: dict | None, pages: list, words,
             visual_kinds=("die_mean",)) -> str | None:
    """A lesson page must teach the idea learning now, at the right point of its cycle. `pages` are the pages
    shown so far; `words` counts the words a student reads. Returns why it is sent back, or None."""
    node = args.get("node", "")
    off = _on_map(node, plan)
    if off:
        return off
    ideas = {n["id"]: n for n in plan["nodes"]}
    now = learning_now(plan)
    if node != now:
        return (f"a page teaches the idea learning now: '{ideas[now]['idea']}' (node {now}). To move on, first "
                "mark this one taught and the next one now with plan")
    stage = _stage(cycle, node)
    if stage in ("paged", "checking", "reasoning"):
        return "this idea's page is already shown: ask its check card now, a question on what the page taught"
    if stage == "passed":
        return ("the student passed this idea's check, so it needs no second page: ask a transfer check (the "
                "idea in a new situation), or mark it taught and teach the next idea")
    if words(args.get("notes", "")) > MAX_PAGE_WORDS:
        return (f"the notes are {words(args['notes'])} words; one page holds at most {MAX_PAGE_WORDS}. Keep the "
                "one idea, its reason and its equation, and leave the rest for the next idea")
    steps = (args.get("example") or {}).get("steps") or []
    if args.get("example") is not None and (not steps or len(steps) > MAX_EXAMPLE_STEPS):
        return f"an included worked example needs 1 to {MAX_EXAMPLE_STEPS} steps, each with what is done and why"
    if not str(args.get("notes") or "").strip():
        return "a lesson page needs a focused explanation in notes before its check"
    if stage == "repair":
        mistake = args.get("mistake")
        if mistake not in MISTAKES:
            return ("a repair page names the mistake it repairs: set mistake to concept (they cannot explain the "
                    "idea), procedure (they hold the idea but cannot carry out its steps), slip (a one-off error) "
                    "or foundation (they lack an idea this one rests on). Read their pick and their thinking")
        if mistake == "foundation":
            return None  # not taught again here: the tutor steps back to a prerequisite
        fits = [a for a in MISTAKES[mistake] if not cycle.get("switch") or a not in cycle["approaches"]]
        if cycle.get("switch") and args["approach"] in cycle["approaches"]:
            return ("the student has not got this idea the way you taught it, so teach it a different way. Already "
                    f"tried: {', '.join(cycle['approaches'])}. Choose another approach"
                    + (f" for a {mistake} mistake: {', '.join(fits)}" if fits else
                       ": none that fits this mistake is left, so step back (mistake foundation)"))
        if args["approach"] not in MISTAKES[mistake]:
            return (f"a {mistake} mistake is taught again with {', '.join(MISTAKES[mistake])}, not "
                    f"{args['approach']}: " + ("show what the idea means before any more numbers"
                                               if mistake == "concept" else "walk through the steps one at a time"))
    parts = bad_parts(args, ideas[node], stage == "repair", words, visual_kinds)
    if parts:
        return parts
    first_here = not any(p.get("node") == node for p in pages)
    if first_here and any(p.get("node") != node for p in pages) and not str(args.get("bridge") or "").strip():
        return ("this page opens a new idea, so give it a bridge: two or three sentences on what the last idea "
                "gave the student, what is still missing for the goal, and how this idea fills it, on the running "
                "example")
    return None


def bad_check(args: dict, cycle: dict | None, plan: dict | None, refined: bool = False,
              progress: dict | None = None) -> str | None:
    """A teacher's question tests a page the student has read. Returns why it is sent back, or None."""
    node = args.get("node", "")
    off = _on_map(node, plan)
    if off:
        return off
    idea, status = next((n["idea"], n["status"]) for n in plan["nodes"] if n["id"] == node)
    stage = _stage(cycle, node)
    if stage == "reasoning":
        if args.get("kind") not in ("explain", "recall") or bool(args.get("transfer")) != bool((cycle or {}).get("reasoning_transfer")):
            return "ask an explain card on this same idea and transfer level before moving on"
        return None
    if status == "check":  # a premise the probe left untested: one question measures it, no page teaches it
        if stage == "passed":
            return (f"'{idea}' passed its check, so mark it known with plan and teach the ideas that rest on it")
        if stage == "repair":
            return (f"the student missed the check on '{idea}', so it is a gap: mark it gap (or now) with plan and "
                    "teach it with a page")
        return None
    if stage is None:
        return (f"teach '{idea}' with a page first (the teach tool: notes, then a worked example). A question "
                "comes after the student has read the idea, to test it, never to teach it")
    if stage == "repair":
        return ("the student missed the last check on this idea, so teach it again first: a repair page with "
                "teach, naming the mistake. Then check it on a new example")
    initial = (progress or {}).get(node, {}).get("initial_pass")
    if refined and args.get("transfer") and (stage == "paged" or not initial):
        return "the first check after a page is not transfer; establish understanding before a transfer check"
    if stage == "passed" and not args.get("transfer"):
        return ("this idea's check has passed, so the next question is a transfer check: the idea in a new "
                "situation (transfer: true). Or mark the idea taught and teach the next one")
    return None


def copied(args: dict, page_text: str) -> bool:
    """The right choice is written out on the page: the student can copy it without the idea."""
    answer = _plain(args.get("answer", ""))
    return len(answer) >= 3 and answer in _plain(page_text)


TYPESET = [(re.compile(r"\\[dt]frac"), r"\\frac"),  # \dfrac and \frac typeset the same fraction
           (re.compile(r"\\(?:text|mathrm|mathbf|operatorname)\{([^}]*)\}"), r"\1"),  # \text{ and } -> and
           (re.compile(r"\\cap|∩|\\land|&"), "and"), (re.compile(r"\\cdot|\\times|×|\*"), ""),
           (re.compile(r"\\[,;:! ]|\\left|\\right|\\mid"), lambda m: "|" if m.group() == r"\mid" else ""),
           (re.compile(r"[{}]"), "")]


def _plain(text: str) -> str:
    """Text as a reader sees it, whatever the typesetting: "$P(A \\cap B) = P(B|A)\\,P(A)$" and
    "P(A and B) = P(B|A)P(A)" are the same words, so a copy is caught either way."""
    from gecko.core.cards import norm
    for pattern, repl in TYPESET:
        text = pattern.sub(repl, text or "")
    return norm(text)


def sums_only(args: dict) -> bool:
    """A first check whose choices are all bare numbers tests arithmetic, not the idea. A transfer check may
    ask for a value: by then the idea has been shown."""
    choices = args.get("choices") or []
    return (not args.get("transfer") and bool(choices)
            and all(NUMBER.match(re.sub(r"[\s$]", "", c)) for c in choices))


def _step(node: str, stage: str, cycle: dict | None) -> dict:
    """The idea's cycle, keeping what it has learned about this student (misses, ways tried) while on one idea."""
    keep = cycle if cycle and cycle.get("node") == node else {}
    return {"node": node, "stage": stage, "misses": keep.get("misses", 0),
            "approaches": list(keep.get("approaches", [])), "switch": keep.get("switch", False),
            "foundation": keep.get("foundation", False), "track_stage": keep.get("track_stage"),
            **({"reasoning_transfer": keep["reasoning_transfer"]} if "reasoning_transfer" in keep else {}),
            **({"refined": True} if keep.get("refined") else {})}


def after_page(cycle: dict | None, args: dict) -> dict:
    step = _step(args["node"], "paged", cycle)
    step["track_stage"] = args.get("stage")  # the stage of the running example this page develops
    if args.get("approach") in APPROACHES and args["approach"] not in step["approaches"]:
        step["approaches"].append(args["approach"])
    step["switch"] = False
    return step


def after_card(cycle: dict | None, args: dict) -> dict:
    step = _step(args["node"], "checking", cycle)
    if args.get("refined"):
        step["refined"] = True
    return step


def after_answer(cycle: dict | None, progress: dict, ev: dict) -> dict | None:
    """Code moves the idea on: a passed check asks for a transfer next, a miss (or a guess) for a repair page."""
    if not cycle or cycle["stage"] not in ("checking", "reasoning") or ev["kind"] not in CHECK_KINDS:
        return cycle
    if ev.get("reasoning_required") and ev["correct"] is True and not ev.get("guessed") and ev.get("reasoning_correct") is None:
        if ev.get("thinking", "").strip():
            return cycle  # the grade tool must inspect it first
        step = _step(cycle["node"], "reasoning", cycle)
        step["reasoning_transfer"] = bool(ev["transfer"])
        return step
    p = progress.setdefault(cycle["node"], {"passed": 0, "open": False, "last_transfer": False})
    if ev.get("refined"):
        p["refined"] = True
    if ev["correct"] is True and not ev.get("guessed") and ev.get("reasoning_correct") is not False:
        if ev.get("refined"):
            if ev["transfer"] and not p.get("initial_pass"):
                return cycle  # a flag alone cannot establish the missing first check
            if not ev["transfer"]:
                p["initial_pass"] = True
        p.update(passed=p["passed"] + 1, open=False, last_transfer=bool(ev["transfer"]))
        step = _step(cycle["node"], "passed", cycle)
        step["misses"] = 0
        return step
    if ev["correct"] is False or ev.get("guessed") or ev.get("reasoning_correct") is False:
        p["open"] = True
        step = _step(cycle["node"], "repair", cycle)
        step["misses"] += 1
        step["switch"] = step["switch"] or step["misses"] >= SWITCH_AFTER
        return step
    return cycle  # a free answer not judged yet: the grade tool moves it on


def after_confusion(cycle: dict | None) -> dict | None:
    """The student says they are lost: the idea is taught again, a different way."""
    if not cycle:
        return cycle
    step = _step(cycle["node"], "repair", cycle)
    step["switch"] = True
    return step


def owes_step_back(cycle: dict | None) -> bool:
    return bool(cycle) and (cycle.get("misses", 0) >= STEP_BACK_AFTER or bool(cycle.get("foundation")))


def missing_step_back(args: dict, previous: dict | None, cycle: dict | None) -> str | None:
    """After a third miss, or a missing foundation, the map gains a prerequisite of the stuck idea, and
    teaching starts there."""
    if not owes_step_back(cycle):
        return None
    old = {n["id"] for n in (previous or {}).get("nodes", [])}
    status = {n["id"]: n["status"] for n in args["nodes"]}
    new = {e["from"] for e in args["edges"] if e["to"] == cycle["node"] and e["from"] not in old}
    if not any(status.get(i) == "now" for i in new):
        return ("the student needs a foundation first, so step back: add a new prerequisite idea with an edge "
                f"into '{cycle['node']}', mark it now, and mark '{cycle['node']}' gap")
    return None
