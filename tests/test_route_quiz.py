"""Tests for choosing and marking route questions in trainer/route_quiz.py."""

import random

import pytest

from trainer.data_loader import build_graph, load_data
from trainer.mastery import MAX_BOX, is_weak, new_progress, record_answer
from trainer.route_quiz import (
    all_reagent_options,
    all_route_pairs,
    choose_route_question,
    correct_next_steps,
    mark_route_step,
    pair_weight,
)

DATA = load_data()
GRAPH = build_graph(DATA)
PAIRS = all_route_pairs(GRAPH)


def master_everything_except(keep_weak):
    """Return progress where every reaction is in box 5 except the ones listed."""
    progress = new_progress()
    for reaction in DATA["reactions"]:
        if reaction["id"] not in keep_weak:
            for _ in range(MAX_BOX):
                record_answer(progress, reaction["id"], correct=True)
    return progress


def test_all_pairs_have_two_to_four_steps():
    assert PAIRS
    for pair in PAIRS:
        assert 2 <= len(pair["routes"][0]) <= 4
        assert pair["start"] != pair["target"]


def test_question_always_goes_through_the_only_weak_reaction():
    progress = master_everything_except({"alcohol_2_to_ketone"})
    rng = random.Random(0)
    for _ in range(30):
        question = choose_route_question(PAIRS, progress, rng)
        assert question["targets_weak"]
        route_ids = [reaction["id"] for reaction in question["planned_route"]]
        assert "alcohol_2_to_ketone" in route_ids


def test_pair_is_skipped_if_a_shortest_route_avoids_the_weak_reaction():
    # A pair only counts (weight > 0) if EVERY shortest route has a weak
    # reaction; otherwise you could answer with a route that avoids it.
    progress = master_everything_except({"alcohol_2_to_ketone"})
    for pair in PAIRS:
        uses_weak_everywhere = all(
            any(is_weak(progress, r["id"]) for r in route) for route in pair["routes"]
        )
        assert (pair_weight(progress, pair) > 0) == uses_weak_everywhere


def test_falls_back_to_any_pair_when_nothing_is_weak():
    progress = master_everything_except(set())
    question = choose_route_question(PAIRS, progress, random.Random(0))
    assert not question["targets_weak"]


def test_no_pairs_is_an_error():
    with pytest.raises(ValueError):
        choose_route_question([], new_progress())


def test_correct_next_steps_from_alkene_to_ketone():
    steps = correct_next_steps(GRAPH, "alkene", "ketone")
    assert [reaction["id"] for reaction in steps] == ["alkene_to_alcohol_2"]


def test_right_node_and_reagent_is_correct():
    result = mark_route_step(GRAPH, "alkene", "ketone", [], "alcohol_2", "Steam (H2O(g))")
    assert result["correct"] and result["node_ok"] and result["reagent_ok"]
    assert result["next_node"] == "alcohol_2"
    assert result["reaction"]["id"] == "alkene_to_alcohol_2"


def test_right_node_wrong_reagent_marks_that_reaction_wrong():
    result = mark_route_step(GRAPH, "alkene", "ketone", [], "alcohol_2", "NaBH4")
    assert result["node_ok"] and not result["reagent_ok"] and not result["correct"]
    assert result["reaction"]["id"] == "alkene_to_alcohol_2"


def test_wrong_node_marks_the_expected_reaction_and_moves_on():
    # A 1° alcohol cannot be oxidised to a ketone, so it's the wrong step.
    result = mark_route_step(GRAPH, "alkene", "ketone", [], "alcohol_1", "Steam (H2O(g))")
    assert not result["node_ok"] and not result["correct"]
    assert result["reaction"]["id"] == "alkene_to_alcohol_2"
    assert result["next_node"] == "alcohol_2"


def test_wrong_node_prefers_the_planned_route():
    # Two shortest routes: ester -> 1° alcohol -> alkene and ester -> 2° alcohol -> alkene.
    planned = [r for r in DATA["reactions"] if r["id"] in ("ester_to_alcohol_2", "alcohol_2_to_alkene")]
    result = mark_route_step(GRAPH, "ester", "alkene", planned, "ketone", "NaBH4")
    assert result["reaction"]["id"] == "ester_to_alcohol_2"


def test_any_shortest_route_is_accepted():
    # Planned route uses the 2° alcohol, but the 1° alcohol route is just as short.
    result = mark_route_step(GRAPH, "ester", "alkene", [], "alcohol_1", "Water (acid catalyst) or NaOH(aq)")
    assert result["correct"]


def test_reagent_options_are_unique_and_include_every_reagent():
    options = all_reagent_options(DATA["reactions"])
    assert len(options) == len(set(options))
    assert {reaction["reagents"] for reaction in DATA["reactions"]} == set(options)
