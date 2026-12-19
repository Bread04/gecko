"""Live test: one real turn against DeepSeek.

Marked `live`, so plain `pytest` leaves it out and an API outage cannot block ordinary changes. Run it with
`pytest -m live`; CI runs it as its own job. It needs DEEPSEEK_API_KEY (environment, .env locally, or the
GitHub secret in CI). Without the key it FAILS rather than skips, so a missing secret cannot go unnoticed.
Each run costs a fraction of a cent.
"""
import pytest

from gecko.core.model import DeepSeekModel, read_env
from gecko.core.tutor import GeckoTutor
from gecko.evals.leaks import Answer, find_leaks

GUIDE = {"id": "live", "kind": "guide", "subject": "maths", "problem": "Differentiate y = x^2 sin(3x)."}
ANSWER = Answer(expressions=["2*x*sin(3*x) + 3*x**2*cos(3*x)"])


@pytest.mark.live
def test_a_real_model_runs_one_guided_turn_through_the_core(tmp_path):
    assert read_env("DEEPSEEK_API_KEY"), "DEEPSEEK_API_KEY is missing: set it in .env or as a CI secret"
    tutor = GeckoTutor(DeepSeekModel(), data_dir=tmp_path)
    session = tutor.open(GUIDE)
    msg = session.send(None)

    assert (msg.text or msg.card), "the student was shown nothing"
    assert find_leaks(msg.visible_text(), ANSWER, GUIDE["problem"]) == []
    state = tutor.store.load(session.id)
    used_tools = [c["function"]["name"] for m in state.history for c in m.get("tool_calls", [])]
    assert "commit_solution" in used_tools, f"the model never committed a solution: {used_tools}"
    assert msg.cost_usd > 0
