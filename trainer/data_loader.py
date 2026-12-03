"""Load the reaction data from JSON and turn it into a graph.

The graph is a plain dictionary (an "adjacency list"):

    {"alkane": [reaction, reaction], "alkene": [reaction, ...], ...}

Each key is a node id and each value is the list of reactions that START at
that node. A reaction is just the dictionary from the JSON file.
"""

import json
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "reactions.json"


def load_data(path=DATA_FILE):
    """Read the JSON file and return it as a dictionary."""
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def build_graph(data):
    """Return an adjacency list: node id -> list of reactions leaving that node.

    Every node gets a key, even if no reactions leave it, so that looking up
    any node is always safe.
    """
    graph = {node["id"]: [] for node in data["nodes"]}
    for reaction in data["reactions"]:
        graph[reaction["from"]].append(reaction)
    return graph


def node_names(data):
    """Return a dictionary of node id -> display name, e.g. "alcohol_1" -> "1° alcohol"."""
    return {node["id"]: node["name"] for node in data["nodes"]}


def reactions_by_id(data):
    """Return a dictionary of reaction id -> reaction."""
    return {reaction["id"]: reaction for reaction in data["reactions"]}
