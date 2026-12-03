"""Tests for the reaction data checks in trainer/validation.py."""

import copy

from trainer.data_loader import load_data
from trainer.validation import validate_data

GOOD_DATA = {
    "nodes": [
        {"id": "a", "name": "A"},
        {"id": "b", "name": "B"},
    ],
    "reactions": [
        {
            "id": "a_to_b", "from": "a", "to": "b", "name": "Test",
            "reagents": "X", "conditions": "Heat", "reaction_type": "Oxidation",
            "changes_chain_length": False, "spec_ref": "3.3.5.2", "needs_check": False,
        }
    ],
    "extra_reactions": [],
}


def make_data():
    """Return a fresh copy so one test cannot change another's data."""
    return copy.deepcopy(GOOD_DATA)


def test_good_data_has_no_errors():
    assert validate_data(make_data()) == []


def test_real_data_file_is_valid():
    assert validate_data(load_data()) == []


def test_missing_field_is_reported():
    data = make_data()
    del data["reactions"][0]["reagents"]
    assert validate_data(data) == ["Reaction 'a_to_b': missing field 'reagents'"]


def test_empty_string_is_reported():
    data = make_data()
    data["reactions"][0]["conditions"] = "  "
    assert validate_data(data) == ["Reaction 'a_to_b': 'conditions' is empty"]


def test_wrong_type_is_reported():
    data = make_data()
    data["reactions"][0]["needs_check"] = "no"
    assert validate_data(data) == ["Reaction 'a_to_b': 'needs_check' should be bool"]


def test_unknown_node_is_reported():
    data = make_data()
    data["reactions"][0]["to"] = "zzz"
    assert validate_data(data) == ["Reaction 'a_to_b': unknown node 'zzz' in 'to'"]


def test_duplicate_edge_is_reported():
    data = make_data()
    second = copy.deepcopy(data["reactions"][0])
    second["id"] = "a_to_b_again"
    data["reactions"].append(second)
    assert validate_data(data) == ["Duplicate edge: more than one reaction from 'a' to 'b'"]


def test_duplicate_ids_are_reported():
    data = make_data()
    data["nodes"].append({"id": "a", "name": "Another A"})
    assert "Duplicate node id 'a'" in validate_data(data)


def test_reaction_to_itself_is_reported():
    data = make_data()
    data["reactions"][0]["to"] = "a"
    assert validate_data(data) == ["Reaction 'a_to_b': 'from' and 'to' are the same node"]


def test_missing_list_is_reported():
    data = make_data()
    del data["extra_reactions"]
    assert validate_data(data) == ["Top level: 'extra_reactions' should be a list"]
