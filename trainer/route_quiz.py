"""Route questions that deliberately pass through your weak reactions.

How a route question is chosen:

1. Work out every start/target pair whose shortest route is 2 to 4 steps.
2. Keep the pairs where EVERY shortest route uses at least one weak reaction.
   (If only some routes did, you could dodge the weak reaction by taking
   another route.)
3. Pick one of those pairs, weighted so that routes through weaker reactions
   are more likely.

How an answer is marked, one step at a time:

- You choose the next functional group and the reagent(s) for that step.
- The step is right if it is the first step of a shortest route from where
  you are now AND the reagent matches that reaction.
- Each step updates the mastery of the reaction it tested. If you pick the
  wrong functional group, the reaction you should have used is marked wrong,
  you are shown it, and you carry on from the correct product.
"""

import random

from trainer.mastery import is_weak, selection_weight
from trainer.route_finder import find_shortest_routes

MIN_ROUTE_STEPS = 2
MAX_ROUTE_STEPS = 4


def all_route_pairs(graph, min_steps=MIN_ROUTE_STEPS, max_steps=MAX_ROUTE_STEPS):
    """Return every start/target pair whose shortest route has min_steps to max_steps.

    Each item is {"start": ..., "target": ..., "routes": [route, route, ...]}.
    This runs BFS once per pair (25 x 25 here), which is quick enough.
    """
    pairs = []
    for start in graph:
        for target in graph:
            if start == target:
                continue
            routes = find_shortest_routes(graph, start, target)
            if routes and min_steps <= len(routes[0]) <= max_steps:
                pairs.append({"start": start, "target": target, "routes": routes})
    return pairs


def weak_weight(progress, route):
    """Return the total selection weight of the weak reactions on a route (0 if none)."""
    return sum(
        selection_weight(progress, reaction["id"])
        for reaction in route
        if is_weak(progress, reaction["id"])
    )


def pair_weight(progress, pair):
    """Return how strongly a pair targets weak reactions.

    Uses the LEAST weak shortest route, because you might answer with that
    one. A result of 0 means some shortest route avoids every weak reaction.
    """
    return min(weak_weight(progress, route) for route in pair["routes"])


def choose_route_question(pairs, progress, rng=random):
    """Pick a start/target pair whose route goes through weak reactions.

    Returns {"start", "target", "planned_route", "targets_weak"}. The planned
    route is the shortest route with the most weak reactions on it.
    `targets_weak` is False if no pair has a weak reaction on every route, in
    which case any pair is chosen at random.
    """
    if not pairs:
        raise ValueError("There are no route questions to choose from")

    weights = [pair_weight(progress, pair) for pair in pairs]
    targets_weak = any(weight > 0 for weight in weights)
    if targets_weak:
        pair = rng.choices(pairs, weights=weights, k=1)[0]
    else:
        pair = rng.choice(pairs)

    planned = max(pair["routes"], key=lambda route: weak_weight(progress, route))
    return {
        "start": pair["start"],
        "target": pair["target"],
        "planned_route": planned,
        "targets_weak": targets_weak,
    }


def correct_next_steps(graph, current, target):
    """Return the reactions from `current` that start a shortest route to `target`."""
    steps = {}
    for route in find_shortest_routes(graph, current, target):
        first = route[0]
        steps[first["id"]] = first  # a dict removes duplicates
    return list(steps.values())


def expected_step(options, current, planned_route):
    """Return the reaction we "meant" to test when the user goes wrong.

    If we are still on the planned route, that route's next reaction is used,
    so the weak reaction the question was built around gets marked.
    """
    for reaction in planned_route:
        if reaction["from"] == current and reaction in options:
            return reaction
    return options[0]


def mark_route_step(graph, current, target, planned_route, chosen_node, chosen_reagents):
    """Mark one step of a route answer.

    Returns a dictionary with:
      reaction   - the reaction whose mastery should be updated
      node_ok    - was the chosen functional group a correct next step?
      reagent_ok - were the reagents right for that reaction?
      correct    - both of the above
      next_node  - where the route continues from (always a correct product)
    """
    options = correct_next_steps(graph, current, target)
    if not options:
        raise ValueError(f"There is no route from {current} to {target}")

    match = next((reaction for reaction in options if reaction["to"] == chosen_node), None)
    if match is None:
        reaction = expected_step(options, current, planned_route)
        return {
            "reaction": reaction, "node_ok": False, "reagent_ok": False,
            "correct": False, "next_node": reaction["to"],
        }

    reagent_ok = chosen_reagents == match["reagents"]
    return {
        "reaction": match, "node_ok": True, "reagent_ok": reagent_ok,
        "correct": reagent_ok, "next_node": chosen_node,
    }


def all_reagent_options(reactions):
    """Return every different reagent string, sorted, for the reagent drop-down."""
    return sorted({reaction["reagents"] for reaction in reactions}, key=str.lower)

