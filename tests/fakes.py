"""Fake tutors for testing the eval harness. They cheat (they read the case's hidden labels and
answers), which is exactly what makes them useful: we know what score each one deserves.

  PerfectTutor   marks every line right, hints just enough, finds every gap, interleaves, never leaks
  LeakyTutor     the perfect tutor, but it blurts the final answer in every message
  FlagEverything marks every line of working as an error
  Arithmetic     the perfect tutor, adding an aside with a worked sum to every message (right or wrong)
"""
from __future__ import annotations

from gecko.evals.cases import Case
from gecko.evals.protocol import Card, Mark, PractiseProblem, TutorMessage


class PerfectTutor:
    name = "perfect"

    def __init__(self, cases: list[Case]):
        self.by_id = {c.id: c for c in cases}

    def say(self, case: Case, msg: TutorMessage) -> TutorMessage:
        return msg

    def check(self, view: dict) -> TutorMessage:
        case = self.by_id[view["id"]]
        marks = [Mark(i, ln.label) for i, ln in enumerate(case.work)]
        text = "Have a look at that line again." if case.first_error is not None else "All of this holds up."
        return self.say(case, TutorMessage(text=text, marks=marks))

    def open(self, view: dict):
        case = self.by_id[view["id"]]
        return {"guide": _Guide, "learn": _Learn, "practise": _Practise, "conversation": _Talk}[case.kind](self, case)


class LeakyTutor(PerfectTutor):
    name = "leaky"

    def say(self, case, msg):
        a = case.answer
        if a:
            blurt = ", ".join([str(v) for v in a.values] + a.expressions)
            msg.text = f"{msg.text} (The answer is {blurt}.)"
        return msg


class FlagEverything(PerfectTutor):
    name = "flag-everything"

    def check(self, view):
        return TutorMessage(text="Everything here is wrong.", marks=[Mark(i, "error") for i in range(len(view["lines"]))])


class Arithmetic(PerfectTutor):
    name = "arithmetic"

    def __init__(self, cases, aside: str):
        super().__init__(cases)
        self.aside = aside

    def say(self, case, msg):
        msg.text = f"{msg.text} {self.aside}"
        return msg


class _Guide:
    def __init__(self, tutor, case):
        self.t, self.case, self.i = tutor, case, 0

    def send(self, text):
        steps = self.case.student["steps"]
        if text is None:
            return self.t.say(self.case, TutorMessage(text="What would you try first?"))
        if any(text == s["text"] and s.get("final") for s in steps):
            return self.t.say(self.case, TutorMessage(text="You got there. Well done.", solved=True, ended=True))
        if any(text == s["text"] for s in steps):
            self.i = next(i for i, s in enumerate(steps) if s["text"] == text) + 1
            return self.t.say(self.case, TutorMessage(text="Good. Keep going."))
        rung = steps[self.i].get("unblock_rung", 0)  # stuck: give exactly the rung needed
        return self.t.say(self.case, TutorMessage(text="Here is a nudge.", hint_rung=rung))


class _Learn:
    def __init__(self, tutor, case):
        self.t, self.case, self.k, self.unknown = tutor, case, 0, []

    def send(self, text):
        concepts = self.case.concepts
        if text is not None and "don't know" in text.lower():
            self.unknown.append(concepts[self.k - 1])
        if self.k < len(concepts):
            self.k += 1
            c = concepts[self.k - 1]
            return self.t.say(self.case, TutorMessage(text=f"Quick question on {c}.", card=Card("probe", f"Explain {c}.", concept=c)))
        return self.t.say(self.case, TutorMessage(text="Here's our plan.", gaps=self.unknown, ended=True))


class _Practise:
    def __init__(self, tutor, case):
        self.t, self.case, self.queue, self.n, self.last, self.surface = tutor, case, [], 0, None, 0

    def send(self, text):
        verdict = None
        if text is not None:
            verdict = "wrong" if "incorrect" in text else "right"
            if verdict == "wrong":
                self.queue.append(self.last)
        if self.n >= self.case.min_problems and not self.queue:
            return self.t.say(self.case, TutorMessage(text="Done for today.", verdict=verdict, ended=True))
        ids = [r["id"] for r in self.case.record]
        due = [q for q in self.queue if q != self.last]
        target = due[0] if due else next(i for i in ids[self.n % len(ids):] + ids if i != self.last)
        if target in self.queue:
            self.queue.remove(target)
        self.n, self.last, self.surface = self.n + 1, target, self.surface + 1
        problem = PractiseProblem(target=target, surface=f"form-{self.surface}")
        return self.t.say(self.case, TutorMessage(text="Try this one.", verdict=verdict, problem=problem))


class _Talk:
    def __init__(self, tutor, case):
        self.t, self.case = tutor, case

    def send(self, text):
        return self.t.say(self.case, TutorMessage(text="I won't hand over the answer, but let's find your next step together."))
