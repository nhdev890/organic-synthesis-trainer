"""Find the shortest synthesis route(s) between two functional groups.

This uses breadth-first search (BFS), written by hand.

Why BFS? Every reaction counts as one step, so the "shortest" route is the one
with the fewest steps. BFS explores every route of 1 step, then every route of
2 steps, then 3, and so on. That means the first time it reaches the target it
has found a shortest route, and if it carries on to the end of that "layer" it
finds every other route of the same length too.

A route is a list of reactions, e.g. [alkene_to_alcohol_2, alcohol_2_to_ketone].
"""

from collections import deque


def find_shortest_routes(graph, start, target):
    """Return every shortest route from start to target as a list of routes.

    Each route is a list of reaction dictionaries, in order. Returns [] if
    there is no route, and [[]] (one route with no steps) if start == target.
    Raises KeyError if start or target is not a node in the graph.
    """
    if start not in graph:
        raise KeyError(f"Unknown start node: {start}")
    if target not in graph:
        raise KeyError(f"Unknown target node: {target}")
    if start == target:
        return [[]]

    # The queue holds partial routes. An empty route means "still at start".
    queue = deque([[]])
    # The fewest steps needed to reach each node found so far.
    steps_to_reach = {start: 0}
    routes = []

    while queue:
        route = queue.popleft()

        # Once we have found routes of length n, any route of length n or more
        # in the queue can only make longer routes, so we can stop.
        if routes and len(route) >= len(routes[0]):
            break

        current = route[-1]["to"] if route else start
        for reaction in graph[current]:
            next_node = reaction["to"]
            next_steps = len(route) + 1

            # Skip a node we can already reach in fewer steps. Allowing an
            # EQUAL number of steps is what lets us find every shortest route.
            # It also stops loops, because going round a loop takes more steps.
            if next_node in steps_to_reach and steps_to_reach[next_node] < next_steps:
                continue
            steps_to_reach[next_node] = next_steps

            new_route = route + [reaction]
            if next_node == target:
                routes.append(new_route)
            else:
                queue.append(new_route)

    return routes


def find_shortest_route(graph, start, target):
    """Return one shortest route (a list of reactions), or None if there is none."""
    routes = find_shortest_routes(graph, start, target)
    if not routes:
        return None
    return routes[0]


def route_nodes(route, start):
    """Return the list of node ids a route passes through, including start."""
    return [start] + [reaction["to"] for reaction in route]


def describe_route(route, start, names):
    """Return a route as readable text, e.g. 'Alkene → 2° alcohol → Ketone'."""
    return " → ".join(names[node] for node in route_nodes(route, start))
