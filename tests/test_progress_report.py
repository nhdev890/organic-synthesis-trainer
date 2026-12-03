"""Tests for the numbers behind the progress charts."""

from trainer.data_loader import load_data
from trainer.mastery import MAX_BOX, new_progress, record_answer
from trainer.progress_report import overall_mastery, reaction_rows, type_rows

DATA = load_data()


def test_fresh_progress_is_zero_everywhere():
    progress = new_progress()
    assert overall_mastery(DATA, progress) == 0
    assert all(row["Average mastery (%)"] == 0 for row in type_rows(DATA, progress))
    assert all(row["Weak"] for row in reaction_rows(DATA, progress))


def test_every_reaction_and_type_has_a_row():
    rows = reaction_rows(DATA, new_progress())
    assert len(rows) == len(DATA["reactions"])
    types = {reaction["reaction_type"] for reaction in DATA["reactions"]}
    assert {row["Type"] for row in type_rows(DATA, new_progress())} == types
    assert sum(row["Reactions"] for row in type_rows(DATA, new_progress())) == len(rows)


def test_mastered_reaction_goes_to_the_bottom_at_100_percent():
    progress = new_progress()
    for _ in range(MAX_BOX):
        record_answer(progress, "benzene_to_nitrobenzene", correct=True)
    last = reaction_rows(DATA, progress)[-1]
    assert last["Reaction"] == "Benzene → Nitrobenzene"
    assert last["Mastery (%)"] == 100
    assert last["Right"] == MAX_BOX
    assert not last["Weak"]


def test_type_average_uses_every_reaction_of_that_type():
    # Cracking is the only reaction of its type, so mastering it gives 100%.
    progress = new_progress()
    for _ in range(MAX_BOX):
        record_answer(progress, "alkane_to_alkene", correct=True)
    cracking = next(row for row in type_rows(DATA, progress) if row["Type"] == "Cracking")
    assert cracking["Average mastery (%)"] == 100


def test_wrong_answers_sort_first_among_equal_boxes():
    progress = new_progress()
    record_answer(progress, "alkene_to_alkane", correct=False)
    assert reaction_rows(DATA, progress)[0]["Reaction"] == "Alkene → Alkane"
