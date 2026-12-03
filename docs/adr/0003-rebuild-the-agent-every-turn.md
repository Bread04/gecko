# Rebuild the agent every turn from the session file

There is no long-lived agent object. Each turn reads the session file (conversation, student model,
committed solution, hint rung) and builds a fresh agent with the current instructions for the current
role. We chose this over keeping agents in memory for three reasons: sessions survive restarts, prompt
changes apply on the next turn, and any session can be replayed exactly for evals and debugging. The
cost is re-sending history every turn, which prompt caching and compaction will have to manage.
