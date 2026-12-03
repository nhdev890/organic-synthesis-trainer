"""Mastery tracking and adaptive question choice (Leitner boxes).

The Leitner system works like a set of flashcard boxes numbered 1 to 5:

- Every reaction starts in box 1.
- Answer it correctly and it moves up one box (to a maximum of 5).
- Answer it wrongly and it goes all the way back to box 1.

The box number is the reaction's mastery score. Two rules use it:

1. Spacing: a reaction in a higher box waits longer before it is asked again
   (see REVIEW_GAP). Gaps are counted in questions answered, not days, so they
   work the same however often you revise.
2. Bias: when picking among the reactions that are due, low boxes get much
   bigger weights, so weak reactions come up far more often.

All progress is kept in one dictionary that can be saved as JSON:

    {
        "questions_answered": 12,
        "reactions": {
            "alkane_to_alkene": {"box": 2, "last_seen": 7, "correct": 3, "wrong": 1},
            ...
        }
    }

Reactions that have never been asked are simply missing from "reactions".
"""

import random

MIN_BOX = 1
MAX_BOX = 5

# A reaction in box 1 or 2 counts as "weak".
WEAK_BOX = 2

# How many questions must pass before a reaction in each box is due again.
REVIEW_GAP = {1: 1, 2: 3, 3: 6, 4: 12, 5: 24}


def new_progress():
    """Return empty progress for someone who has not answered anything yet."""
    return {"questions_answered": 0, "reactions": {}}


def get_record(progress, reaction_id):
    """Return the record for one reaction (a default one if never asked).

    This does not change `progress`.
    """
    default = {"box": MIN_BOX, "last_seen": None, "correct": 0, "wrong": 0}
    return progress["reactions"].get(reaction_id, default)


def record_answer(progress, reaction_id, correct):
    """Update progress after one answer about one reaction.

    Correct: move up one box. Wrong: back to box 1.
    """
    record = dict(get_record(progress, reaction_id))  # copy, then change
    if correct:
        record["box"] = min(record["box"] + 1, MAX_BOX)
        record["correct"] += 1
    else:
        record["box"] = MIN_BOX
        record["wrong"] += 1

    progress["questions_answered"] += 1
    record["last_seen"] = progress["questions_answered"]
    progress["reactions"][reaction_id] = record


def mastery(progress, reaction_id):
    """Return mastery from 0.0 (box 1) to 1.0 (box 5)."""
    box = get_record(progress, reaction_id)["box"]
    return (box - MIN_BOX) / (MAX_BOX - MIN_BOX)


def is_weak(progress, reaction_id):
    """A reaction is weak if it is in a low box (this includes never-asked ones)."""
    return get_record(progress, reaction_id)["box"] <= WEAK_BOX


def is_due(progress, reaction_id):
    """Return True if enough questions have passed for this reaction to come up again."""
    record = get_record(progress, reaction_id)
    if record["last_seen"] is None:
        return True  # Never asked, so always due.
    questions_since = progress["questions_answered"] - record["last_seen"]
    return questions_since >= REVIEW_GAP[record["box"]]


def selection_weight(progress, reaction_id):
    """Return how likely a reaction is to be picked: box 1 -> 16, box 5 -> 1.

    Each box down doubles the chance, so weak reactions dominate.
    """
    box = get_record(progress, reaction_id)["box"]
    return 2 ** (MAX_BOX - box)


def choose_reaction(progress, reactions, rng=random):
    """Pick the next reaction to ask about.

    Choose among the reactions that are due, weighted towards low boxes. If
    nothing is due (only possible once you've learned almost everything),
    choose from all reactions instead.
    """
    if not reactions:
        raise ValueError("There are no reactions to choose from")
    due = [reaction for reaction in reactions if is_due(progress, reaction["id"])]
    pool = due if due else reactions
    weights = [selection_weight(progress, reaction["id"]) for reaction in pool]
    return rng.choices(pool, weights=weights, k=1)[0]
