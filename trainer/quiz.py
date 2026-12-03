"""Single-step questions: "How do you convert X into Y?"

Each question has three multiple-choice parts: reagents, conditions and
reaction type. The wrong options ("distractors") are taken from the other
reactions in the data, so they are real chemistry, just not the right answer.
"""

import random

# The three parts of every question: data field -> label shown to the user.
QUESTION_PARTS = {
    "reagents": "Reagent(s)",
    "conditions": "Conditions",
    "reaction_type": "Reaction type",
}


def overlaps(text_a, text_b):
    """Return True if one text contains the other (ignoring case).

    Used to stop an option that is "nearly right" appearing as a wrong answer.
    For example, if the answer is "Reduction (nucleophilic addition)", then
    "Reduction" would be confusing as a wrong option, so it is skipped.
    """
    a = text_a.strip().lower()
    b = text_b.strip().lower()
    return a in b or b in a


def pick_distractors(correct, candidates, count, rng=random):
    """Return up to `count` different wrong options chosen from candidates."""
    shuffled = list(candidates)
    rng.shuffle(shuffled)
    options = []
    for candidate in shuffled:
        if len(options) == count:
            break
        if overlaps(candidate, correct):
            continue
        if any(overlaps(candidate, chosen) for chosen in options):
            continue  # Don't offer two options that look the same.
        options.append(candidate)
    return options


def make_part(field, reaction, all_reactions, num_options, rng):
    """Return one multiple-choice part: the options and the correct answer."""
    correct = reaction[field]
    # sorted(set(...)) gives the same order every run, so a seeded rng is repeatable.
    candidates = sorted({other[field] for other in all_reactions})
    options = pick_distractors(correct, candidates, num_options - 1, rng) + [correct]
    rng.shuffle(options)
    return {"options": options, "answer": correct}


def make_question(reaction, all_reactions, names, num_options=4, rng=random):
    """Build a question about one reaction.

    `names` maps node ids to display names. Pass a random.Random(seed) as
    `rng` to get the same question every time (useful in tests).
    """
    prompt = f"How do you convert **{names[reaction['from']]}** into **{names[reaction['to']]}**?"
    parts = {
        field: make_part(field, reaction, all_reactions, num_options, rng)
        for field in QUESTION_PARTS
    }
    return {"reaction_id": reaction["id"], "prompt": prompt, "parts": parts}


def mark_question(question, answers):
    """Return a dictionary of part -> True/False for the user's answers.

    `answers` maps each part (e.g. "reagents") to the option the user chose.
    A missing answer counts as wrong.
    """
    return {
        field: answers.get(field) == part["answer"]
        for field, part in question["parts"].items()
    }


def is_fully_correct(results):
    """A reaction only counts as known if every part was right."""
    return all(results.values())
