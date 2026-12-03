"""Tests for the Leitner-box adaptive engine in trainer/mastery.py."""

import random

import pytest

from trainer.mastery import (
    MAX_BOX,
    MIN_BOX,
    REVIEW_GAP,
    choose_reaction,
    get_record,
    is_due,
    is_weak,
    mastery,
    new_progress,
    record_answer,
    selection_weight,
)

REACTIONS = [{"id": "r1"}, {"id": "r2"}, {"id": "r3"}]


def test_new_reaction_starts_in_box_one_and_is_weak_and_due():
    progress = new_progress()
    assert get_record(progress, "r1")["box"] == MIN_BOX
    assert is_weak(progress, "r1")
    assert is_due(progress, "r1")
    assert mastery(progress, "r1") == 0.0


def test_reading_a_record_does_not_change_progress():
    progress = new_progress()
    get_record(progress, "r1")
    assert progress == new_progress()


def test_correct_answer_moves_up_one_box():
    progress = new_progress()
    record_answer(progress, "r1", correct=True)
    record = get_record(progress, "r1")
    assert record["box"] == 2
    assert record["correct"] == 1
    assert record["last_seen"] == 1
    assert progress["questions_answered"] == 1


def test_box_never_goes_above_the_maximum():
    progress = new_progress()
    for _ in range(MAX_BOX + 3):
        record_answer(progress, "r1", correct=True)
    assert get_record(progress, "r1")["box"] == MAX_BOX
    assert mastery(progress, "r1") == 1.0
    assert not is_weak(progress, "r1")


def test_wrong_answer_sends_reaction_back_to_box_one():
    progress = new_progress()
    for _ in range(3):
        record_answer(progress, "r1", correct=True)
    record_answer(progress, "r1", correct=False)
    record = get_record(progress, "r1")
    assert record["box"] == MIN_BOX
    assert record["wrong"] == 1
    assert record["correct"] == 3


def test_reaction_is_not_due_until_its_gap_has_passed():
    progress = new_progress()
    record_answer(progress, "r1", correct=True)  # now box 2
    gap = REVIEW_GAP[2]
    for _ in range(gap - 1):
        record_answer(progress, "r2", correct=True)
        assert not is_due(progress, "r1")
    record_answer(progress, "r2", correct=True)
    assert is_due(progress, "r1")


def test_lower_boxes_get_bigger_weights():
    progress = new_progress()
    record_answer(progress, "r2", correct=True)  # box 2
    assert selection_weight(progress, "r1") == 2 * selection_weight(progress, "r2")


def test_weak_reactions_are_chosen_much_more_often():
    progress = new_progress()
    for _ in range(MAX_BOX):
        record_answer(progress, "r2", correct=True)  # r2 in box 5
        record_answer(progress, "r3", correct=True)  # r3 in box 5
    progress["questions_answered"] += 100  # make everything due again

    rng = random.Random(0)
    picks = [choose_reaction(progress, REACTIONS, rng)["id"] for _ in range(1000)]
    # r1 has weight 16, r2 and r3 have weight 1 each: r1 should be ~89% of picks.
    assert picks.count("r1") > 800


def test_only_due_reactions_are_chosen_when_some_are_due():
    progress = new_progress()
    record_answer(progress, "r1", correct=True)  # box 2, not due for 3 questions
    record_answer(progress, "r2", correct=True)  # box 2, not due for 3 questions
    rng = random.Random(0)
    picks = {choose_reaction(progress, REACTIONS, rng)["id"] for _ in range(50)}
    assert picks == {"r3"}


def test_falls_back_to_all_reactions_when_nothing_is_due():
    progress = new_progress()
    for reaction in REACTIONS:
        record_answer(progress, reaction["id"], correct=True)
    progress["reactions"]["r3"]["last_seen"] = progress["questions_answered"]
    # Nothing is due now, but a question must still be chosen.
    assert not any(is_due(progress, r["id"]) for r in REACTIONS)
    assert choose_reaction(progress, REACTIONS, random.Random(0))["id"] in {"r1", "r2", "r3"}


def test_choosing_from_no_reactions_is_an_error():
    with pytest.raises(ValueError):
        choose_reaction(new_progress(), [])
