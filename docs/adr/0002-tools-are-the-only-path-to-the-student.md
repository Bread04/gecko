# Tools are the only path to the student

Everything the student sees or hears is sent through a tool call (say, ask, hint, mark, plan). The
model's plain text is never shown. This deviates from the usual chat design, where the model's reply
is the message. We chose it so that the guard has a single checkpoint that enforces the no-leak rule
in code, for typed and spoken output alike. The cost is that every model has to be prompted to "speak
through tools", and weaker models will sometimes forget to.

## Consequences

A turn in which the model produces text but calls no student-facing tool shows the student nothing.
The harness treats that as a failed turn and asks the model again; it never falls back to showing
raw text.
