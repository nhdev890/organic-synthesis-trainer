"""Turn mastery data into rows for the progress charts and tables.

Kept separate from app.py so the numbers can be tested without Streamlit.
"""

from trainer.data_loader import node_names
from trainer.mastery import get_record, is_weak, mastery


def reaction_rows(data, progress):
    """Return one row per reaction, weakest first.

    Each row: reaction label, reaction type, box, mastery (%), times right and
    wrong, and whether it counts as weak.
    """
    names = node_names(data)
    rows = []
    for reaction in data["reactions"]:
        record = get_record(progress, reaction["id"])
        rows.append({
            "Reaction": f"{names[reaction['from']]} → {names[reaction['to']]}",
            "Type": reaction["reaction_type"],
            "Box": record["box"],
            "Mastery (%)": round(100 * mastery(progress, reaction["id"])),
            "Right": record["correct"],
            "Wrong": record["wrong"],
            "Weak": is_weak(progress, reaction["id"]),
        })
    # Weakest first; ties broken by more wrong answers, then by name.
    rows.sort(key=lambda row: (row["Box"], -row["Wrong"], row["Reaction"]))
    return rows


def type_rows(data, progress):
    """Return one row per reaction type with its average mastery, weakest first."""
    totals = {}  # reaction type -> list of mastery values
    for reaction in data["reactions"]:
        totals.setdefault(reaction["reaction_type"], []).append(mastery(progress, reaction["id"]))

    rows = []
    for reaction_type, values in totals.items():
        rows.append({
            "Type": reaction_type,
            "Average mastery (%)": round(100 * sum(values) / len(values)),
            "Reactions": len(values),
        })
    rows.sort(key=lambda row: (row["Average mastery (%)"], row["Type"]))
    return rows


def overall_mastery(data, progress):
    """Return the average mastery of every reaction, as a whole-number percentage."""
    values = [mastery(progress, reaction["id"]) for reaction in data["reactions"]]
    return round(100 * sum(values) / len(values))
