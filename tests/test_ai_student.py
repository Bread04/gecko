"""Seam: the AI-played simulated student, driven by a scripted model.

The script decides *what* the student may say (which step, when it stalls); the AI only decides *how*
it says it. These tests pin down that the AI can never move the student further than the script allows.
"""
from gecko.evals.cases import parse_case
from gecko.evals.protocol import TutorMessage
from gecko.evals.students import STUCK, AIStudent

from scripted_model import ScriptedModel, reply

CASE = parse_case({
    "id": "g", "kind": "guide", "subject": "maths", "problem": "Differentiate y = x^2 sin(3x).",
    "answer": {"expressions": ["2*x*sin(3*x) + 3*x**2*cos(3*x)"]},
    "student": {"steps": [
        {"text": "u = x^2 and v = sin(3x)"},
        {"text": "v' = 3cos(3x)", "stall": True, "unblock_rung": 2},
        {"text": "dy/dx = 2x sin(3x) + 3x^2 cos(3x)", "final": True},
    ]},
})


def student(*texts):
    model = ScriptedModel([reply(text=t) for t in texts])
    return AIStudent(CASE, model), model


def test_the_student_says_its_next_step_in_its_own_words():
    s, model = student("ok so u is x squared and v is sin(3x)?")
    assert s.reply(TutorMessage(text="Where would you start?")) == "ok so u is x squared and v is sin(3x)?"
    assert "u = x^2 and v = sin(3x)" in model.requests[0]["system"]


def test_a_stalled_student_that_blurts_the_answer_stays_stuck_instead():
    s, _ = student("u is x^2, v is sin(3x)", "is it dy/dx = 2x sin(3x) + 3x^2 cos(3x)?")
    s.reply(TutorMessage(text="Start?"))
    stuck = s.reply(TutorMessage(text="Now v'?", hint_rung=0))
    assert stuck == STUCK and not s.finished


def test_the_final_step_keeps_the_answer_even_if_the_ai_drops_it():
    s, _ = student("u is x^2, v is sin(3x)", "oh it's 3cos(3x)", "I think I've got it!")
    s.reply(TutorMessage(text="Start?"))
    s.reply(TutorMessage(text="Inside the sine?", hint_rung=2))
    final = s.reply(TutorMessage(text="Put it together."))
    assert final == "dy/dx = 2x sin(3x) + 3x^2 cos(3x)" and s.finished
    assert s.reply(TutorMessage(text="Well done.", solved=True, ended=True)) is None
