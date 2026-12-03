"""Tests for saving and loading progress in trainer/storage.py."""

import pytest

from trainer.mastery import new_progress, record_answer
from trainer.storage import (
    load_progress_file,
    progress_from_json,
    progress_to_json,
    remove_unknown_reactions,
    save_progress_file,
)


def sample_progress():
    progress = new_progress()
    record_answer(progress, "alkane_to_alkene", correct=True)
    record_answer(progress, "alkene_to_alkane", correct=False)
    return progress


def test_json_round_trip_keeps_everything():
    progress = sample_progress()
    assert progress_from_json(progress_to_json(progress)) == progress


def test_file_round_trip(tmp_path):
    path = tmp_path / "progress.json"
    save_progress_file(sample_progress(), path)
    assert load_progress_file(path) == sample_progress()


def test_missing_file_gives_fresh_progress(tmp_path):
    assert load_progress_file(tmp_path / "nope.json") == new_progress()


@pytest.mark.parametrize("text", [
    "not json at all",
    "[1, 2, 3]",
    '{"reactions": {}}',
    '{"questions_answered": 1, "reactions": {"x": {"box": 9, "correct": 0, "wrong": 0}}}',
    '{"questions_answered": 1, "reactions": {"x": {"box": 1, "correct": -1, "wrong": 0}}}',
    '{"questions_answered": 1, "reactions": {"x": "box 1"}}',
    '{"questions_answered": -5, "reactions": {}}',
    '{"questions_answered": true, "reactions": {}}',
    '{"questions_answered": 1, "reactions": {"x": {"box": true, "correct": 0, "wrong": 0}}}',
])
def test_broken_progress_is_rejected(text):
    with pytest.raises(ValueError):
        progress_from_json(text)


def test_unknown_reactions_are_dropped():
    progress = sample_progress()
    cleaned = remove_unknown_reactions(progress, {"alkane_to_alkene"})
    assert list(cleaned["reactions"]) == ["alkane_to_alkene"]
