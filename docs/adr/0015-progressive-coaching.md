# 0015. Keep progressive coaching separate from assessment

Status: experimental, behind GECKO_LEARN_V2.

The previous teacher contract required a test immediately after the explanation.
A learner who was exploring an idea could be treated as failing it.

Store the current coaching interaction on the session, separately from the pending graded
card. A guarded explanation and free response share one turn. The next turn uses the
learner's reply. A request for help routes to support. An observation must lead to guided
reasoning before a recap. The teacher must quote evidence from that reply privately.
Only later independent checks update understanding. A prerequisite diagnostic may precede
coaching. Existing grade, transfer, guard and subject verification rules still apply.

The extra turns give the learner a chance to intervene. They also increase opportunities
for latency and bad model judgements. Disable speculative page preparation during this
trial because a page prepared before the reply cannot refer to the learner's reasoning.
Keep the stable flow available. Removing the flag drops unfinished coaching on the next
turn without grading it or rewriting past results.
