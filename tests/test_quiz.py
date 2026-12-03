"""Tests for single-step questions in trainer/quiz.py."""

import random

from trainer.data_loader import load_data, node_names
from trainer.quiz import (
    QUESTION_PARTS,
    is_fully_correct,
    make_question,
    mark_question,
    overlaps,
    pick_distractors,
)

DATA = load_data()
NAMES = node_names(DATA)
REACTIONS = DATA["reactions"]


def test_overlaps_ignores_case_and_spots_contained_text():
    assert overlaps("Reduction", "reduction (nucleophilic addition)")
    assert not overlaps("Oxidation", "Reduction")


def test_distractors_never_include_the_answer_or_near_copies():
    candidates = ["Reduction", "Reduction (nucleophilic addition)", "Oxidation", "Hydrolysis"]
    options = pick_distractors("Reduction (nucleophilic addition)", candidates, 3, random.Random(1))
    assert sorted(options) == ["Hydrolysis", "Oxidation"]


def test_every_question_has_the_answer_once_and_no_repeats():
    rng = random.Random(42)
    for reaction in REACTIONS:
        question = make_question(reaction, REACTIONS, NAMES, rng=rng)
        for field in QUESTION_PARTS:
            part = question["parts"][field]
            assert part["options"].count(reaction[field]) == 1
            assert len(set(part["options"])) == len(part["options"])
            assert 2 <= len(part["options"]) <= 4


def test_prompt_uses_display_names():
    reaction = next(r for r in REACTIONS if r["id"] == "alcohol_2_to_ketone")
    question = make_question(reaction, REACTIONS, NAMES, rng=random.Random(0))
    assert question["prompt"] == "How do you convert **2° alcohol** into **Ketone**?"


def test_marking_right_and_wrong_answers():
    reaction = REACTIONS[0]
    question = make_question(reaction, REACTIONS, NAMES, rng=random.Random(0))
    right = {field: reaction[field] for field in QUESTION_PARTS}
    assert is_fully_correct(mark_question(question, right))

    wrong = dict(right, conditions="Not this")
    results = mark_question(question, wrong)
    assert results == {"reagents": True, "conditions": False, "reaction_type": True}
    assert not is_fully_correct(results)


def test_unanswered_part_counts_as_wrong():
    question = make_question(REACTIONS[0], REACTIONS, NAMES, rng=random.Random(0))
    assert mark_question(question, {}) == {field: False for field in QUESTION_PARTS}
