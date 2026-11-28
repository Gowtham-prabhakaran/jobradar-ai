"""The LangGraph pipeline:

fetch -> dedupe_store -> rule_filter -> embed_and_vector_filter -> normalize -> rerank -> notify
      -> finalize_run. With nothing new to rank, it skips to notify (a short "no new jobs" message).
"""

from __future__ import annotations

import itertools
from collections.abc import Callable
from typing import Any

from langgraph.graph import END, START, StateGraph

from jobradar.graph import nodes
from jobradar.graph.nodes import Deps
from jobradar.graph.state import PipelineState

NodeFn = Callable[[PipelineState, Deps], PipelineState]

ORDER: list[tuple[str, NodeFn]] = [
    ("fetch", nodes.fetch),
    ("dedupe_store", nodes.dedupe_store),
    ("rule_filter", nodes.rule_filter),
    ("embed_and_vector_filter", nodes.embed_and_vector_filter),
    ("normalize", nodes.normalize),
    ("rerank", nodes.rerank),
    ("notify", nodes.notify),
    ("finalize_run", nodes.finalize_run),
]


def _bind(fn: NodeFn, deps: Deps) -> Any:
    # Returned as Any: LangGraph's add_node overloads expect a callable with a parameter named
    # "state", which a Callable[[PipelineState], ...] type cannot express.
    def node(state: PipelineState) -> PipelineState:
        return fn(state, deps)

    return node


def build_graph(deps: Deps) -> Any:
    graph = StateGraph(PipelineState)
    for name, fn in ORDER:
        graph.add_node(name, _bind(fn, deps))
    graph.add_edge(START, "fetch")
    graph.add_edge("fetch", "dedupe_store")
    graph.add_conditional_edges(
        "dedupe_store",
        nodes.route_after_store,
        {"rule_filter": "rule_filter", "notify": "notify"},
    )
    for (name, _), (next_name, _) in itertools.pairwise(ORDER[2:]):
        graph.add_edge(name, next_name)
    graph.add_edge("finalize_run", END)
    return graph.compile()
