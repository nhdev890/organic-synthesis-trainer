"""Check reactions.json for mistakes before the app uses it.

validate_data() returns a list of error messages. An empty list means the
data is fine. Returning messages (instead of stopping at the first problem)
means you see every mistake in one go.
"""

# Required fields and the Python type each one must have.
NODE_FIELDS = {"id": str, "name": str}

REACTION_FIELDS = {
    "id": str,
    "from": str,
    "to": str,
    "name": str,
    "reagents": str,
    "conditions": str,
    "reaction_type": str,
    "changes_chain_length": bool,
    "spec_ref": str,
    "needs_check": bool,
}

EXTRA_REACTION_FIELDS = {
    "id": str,
    "name": str,
    "reactants": list,
    "product": str,
    "reagents": str,
    "conditions": str,
    "reaction_type": str,
    "spec_ref": str,
}


def check_fields(item, required_fields, label):
    """Return errors for missing, wrongly typed or empty fields in one item."""
    errors = []
    for field, expected_type in required_fields.items():
        if field not in item:
            errors.append(f"{label}: missing field '{field}'")
        elif not isinstance(item[field], expected_type):
            errors.append(f"{label}: '{field}' should be {expected_type.__name__}")
        elif expected_type is str and item[field].strip() == "":
            errors.append(f"{label}: '{field}' is empty")
    return errors


def find_duplicates(values):
    """Return the values that appear more than once, in the order first repeated."""
    seen = set()
    duplicates = []
    for value in values:
        if value in seen and value not in duplicates:
            duplicates.append(value)
        seen.add(value)
    return duplicates


def check_top_level(data):
    """Return errors if the file is not an object with the three expected lists."""
    if not isinstance(data, dict):
        return ["The file should contain one JSON object"]
    errors = []
    for key in ("nodes", "reactions", "extra_reactions"):
        if not isinstance(data.get(key), list):
            errors.append(f"Top level: '{key}' should be a list")
    return errors


def check_nodes(nodes):
    """Return errors in the node list."""
    errors = []
    for index, node in enumerate(nodes):
        errors += check_fields(node, NODE_FIELDS, f"Node {index}")
    ids = [node.get("id") for node in nodes]
    for duplicate in find_duplicates(ids):
        errors.append(f"Duplicate node id '{duplicate}'")
    return errors


def check_reactions(reactions, node_ids):
    """Return errors in the reaction list: fields, unknown nodes and duplicates."""
    errors = []
    for index, reaction in enumerate(reactions):
        label = f"Reaction '{reaction.get('id', index)}'"
        errors += check_fields(reaction, REACTION_FIELDS, label)
        for end in ("from", "to"):
            if end in reaction and reaction[end] not in node_ids:
                errors.append(f"{label}: unknown node '{reaction[end]}' in '{end}'")
        if reaction.get("from") is not None and reaction.get("from") == reaction.get("to"):
            errors.append(f"{label}: 'from' and 'to' are the same node")

    ids = [reaction.get("id") for reaction in reactions]
    for duplicate in find_duplicates(ids):
        errors.append(f"Duplicate reaction id '{duplicate}'")

    # Two reactions with the same start and end would be a duplicate edge.
    edges = [(reaction.get("from"), reaction.get("to")) for reaction in reactions]
    for start, end in find_duplicates(edges):
        errors.append(f"Duplicate edge: more than one reaction from '{start}' to '{end}'")
    return errors


def check_extra_reactions(extra_reactions):
    """Return errors in the list of reactions kept out of the graph."""
    errors = []
    for index, reaction in enumerate(extra_reactions):
        label = f"Extra reaction '{reaction.get('id', index)}'"
        errors += check_fields(reaction, EXTRA_REACTION_FIELDS, label)
    return errors


def validate_data(data):
    """Return a list of every problem found in the data (empty if none)."""
    errors = check_top_level(data)
    if errors:
        return errors  # The rest of the checks need the three lists.

    errors += check_nodes(data["nodes"])
    node_ids = {node.get("id") for node in data["nodes"]}
    errors += check_reactions(data["reactions"], node_ids)
    errors += check_extra_reactions(data["extra_reactions"])
    return errors
