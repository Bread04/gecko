"""Knowledge Graph V2: canonical knowledge organised above the knowledge graph (docs/design/knowledge-graph-v2.md).

    schema        types, relation types, states, outcomes
    naming        canonical titles, aliases
    atoms         atomic-idea checks: compound claims, splits
    relations     typed relations and reasoning steps, validated
    store         knowledge-map.json: the canonical layer, merges, redirects, review queue
    resolve       duplicate shortlist and the hard merge rules
    organise      the model pass that classifies, names, groups and links (validated by code)
    understanding understanding state and review status from the learner evidence
    queries       hierarchy, concept and idea detail, learning path, weakness map, reasoning chains
    migrate       graph.json + knowledge.json -> knowledge-map.json, dry run, backup, report
"""
