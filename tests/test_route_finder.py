"""Tests for the hand-written BFS in trainer/route_finder.py."""

import pytest

from trainer.data_loader import build_graph, load_data, node_names
from trainer.route_finder import (
    describe_route,
    find_shortest_route,
    find_shortest_routes,
    route_nodes,
)


def make_graph(edges, extra_nodes=()):
    """Build a small test graph from (from, to) pairs."""
    node_ids = {n for edge in edges for n in edge} | set(extra_nodes)
    data = {
        "nodes": [{"id": n, "name": n.upper()} for n in sorted(node_ids)],
        "reactions": [{"id": f"{a}_to_{b}", "from": a, "to": b} for a, b in edges],
    }
    return build_graph(data)


def ids(route):
    return [reaction["id"] for reaction in route]


# ---- Small hand-made graphs -------------------------------------------------

def test_direct_route_is_one_step():
    graph = make_graph([("a", "b")])
    assert ids(find_shortest_route(graph, "a", "b")) == ["a_to_b"]


def test_picks_shorter_of_two_routes():
    # a -> b -> c -> d   and the shortcut   a -> d
    graph = make_graph([("a", "b"), ("b", "c"), ("c", "d"), ("a", "d")])
    assert ids(find_shortest_route(graph, "a", "d")) == ["a_to_d"]


def test_finds_every_shortest_route():
    # Two different 2-step routes from a to d, plus a longer one.
    graph = make_graph([("a", "b"), ("a", "c"), ("b", "d"), ("c", "d"), ("b", "e"), ("e", "d")])
    routes = find_shortest_routes(graph, "a", "d")
    assert sorted(ids(route) for route in routes) == [
        ["a_to_b", "b_to_d"],
        ["a_to_c", "c_to_d"],
    ]


def test_no_route_returns_empty_list_and_none():
    graph = make_graph([("a", "b")], extra_nodes=["z"])
    assert find_shortest_routes(graph, "a", "z") == []
    assert find_shortest_route(graph, "a", "z") is None


def test_edges_are_one_way():
    graph = make_graph([("a", "b")])
    assert find_shortest_route(graph, "b", "a") is None


def test_same_start_and_target_is_an_empty_route():
    graph = make_graph([("a", "b")])
    assert find_shortest_routes(graph, "a", "a") == [[]]


def test_loops_do_not_cause_infinite_search():
    graph = make_graph([("a", "b"), ("b", "a"), ("b", "c")])
    assert ids(find_shortest_route(graph, "a", "c")) == ["a_to_b", "b_to_c"]


def test_unknown_node_raises_key_error():
    graph = make_graph([("a", "b")])
    with pytest.raises(KeyError):
        find_shortest_routes(graph, "a", "nowhere")
    with pytest.raises(KeyError):
        find_shortest_routes(graph, "nowhere", "a")


def test_route_nodes_and_description():
    graph = make_graph([("a", "b"), ("b", "c")])
    route = find_shortest_route(graph, "a", "c")
    assert route_nodes(route, "a") == ["a", "b", "c"]
    assert describe_route(route, "a", {"a": "A", "b": "B", "c": "C"}) == "A → B → C"


# ---- The real AQA data ------------------------------------------------------

DATA = load_data()
GRAPH = build_graph(DATA)
NAMES = node_names(DATA)


def real_route(start, target):
    return describe_route(find_shortest_route(GRAPH, start, target), start, NAMES)


def test_alkene_to_ketone_goes_via_secondary_alcohol():
    assert real_route("alkene", "ketone") == "Alkene → 2° alcohol → Ketone"


def test_benzene_to_phenylamine_goes_via_nitrobenzene():
    assert real_route("benzene", "phenylamine") == "Benzene → Nitrobenzene → Phenylamine"


def test_halogenoalkane_to_amine_uses_ammonia_in_one_step():
    # The nitrile route (KCN then reduce) is longer, so BFS should not pick it.
    assert real_route("halogenoalkane", "amine_1") == "Halogenoalkane → 1° amine"


def test_tertiary_alcohol_cannot_be_oxidised_to_ketone_directly():
    # A 3° alcohol can't be oxidised, so the route must go back through an alkene.
    route = find_shortest_route(GRAPH, "alcohol_3", "ketone")
    assert route_nodes(route, "alcohol_3") == ["alcohol_3", "alkene", "alcohol_2", "ketone"]


def test_nothing_leads_back_to_alkane_from_an_ester_in_one_step():
    route = find_shortest_route(GRAPH, "ester", "alkane")
    assert len(route) == 3  # ester -> alcohol -> alkene -> alkane


def test_aromatic_and_aliphatic_amines_are_not_connected():
    assert find_shortest_route(GRAPH, "phenylamine", "amine_1") is None
