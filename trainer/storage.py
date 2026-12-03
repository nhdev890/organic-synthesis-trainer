"""Save and load progress as JSON.

Progress is saved in two ways (see the README for why):

1. Download/upload: the app gives you a progress file to keep, and you upload
   it next time. This works anywhere, including Streamlit Community Cloud.
2. Auto-save to a file: only when you run the app on your own computer with
   the TRAINER_PROGRESS_FILE environment variable set.
"""

import json
import os

from trainer.mastery import MAX_BOX, MIN_BOX, new_progress

# Name of the environment variable that turns on auto-save.
PROGRESS_FILE_SETTING = "TRAINER_PROGRESS_FILE"


def progress_to_json(progress):
    """Return progress as nicely formatted JSON text."""
    return json.dumps(progress, indent=2)


def is_count(value):
    """Return True for a whole number of 0 or more.

    bool is checked separately because Python treats True and False as 1 and 0.
    """
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def check_record(reaction_id, record):
    """Raise ValueError if one saved reaction record is broken."""
    if not isinstance(record, dict):
        raise ValueError(f"Progress for '{reaction_id}' is not a record")
    box = record.get("box")
    if not is_count(box) or not MIN_BOX <= box <= MAX_BOX:
        raise ValueError(f"Progress for '{reaction_id}' has an invalid box: {box!r}")
    for field in ("correct", "wrong"):
        if not is_count(record.get(field)):
            raise ValueError(f"Progress for '{reaction_id}' has an invalid '{field}' count")
    last_seen = record.get("last_seen")
    if last_seen is not None and not is_count(last_seen):
        raise ValueError(f"Progress for '{reaction_id}' has an invalid 'last_seen'")


def progress_from_json(text):
    """Turn JSON text back into progress, raising ValueError if it is not valid."""
    try:
        progress = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(f"This is not a valid progress file ({error.msg})") from error

    if not isinstance(progress, dict):
        raise ValueError("This is not a valid progress file")
    if not is_count(progress.get("questions_answered")):
        raise ValueError("The progress file has no valid 'questions_answered'")
    if not isinstance(progress.get("reactions"), dict):
        raise ValueError("The progress file is missing 'reactions'")
    for reaction_id, record in progress["reactions"].items():
        check_record(reaction_id, record)
    return progress


def remove_unknown_reactions(progress, known_ids):
    """Drop saved records for reactions that are no longer in the data.

    This keeps old progress files working after a reaction is renamed or removed.
    """
    progress["reactions"] = {
        reaction_id: record
        for reaction_id, record in progress["reactions"].items()
        if reaction_id in known_ids
    }
    return progress


def auto_save_path():
    """Return the auto-save file path, or None if auto-save is turned off."""
    return os.environ.get(PROGRESS_FILE_SETTING) or None


def load_progress_file(path):
    """Load progress from a file, or start fresh if the file doesn't exist yet."""
    try:
        with open(path, encoding="utf-8") as file:
            return progress_from_json(file.read())
    except FileNotFoundError:
        return new_progress()


def save_progress_file(progress, path):
    """Write progress to a file."""
    with open(path, "w", encoding="utf-8") as file:
        file.write(progress_to_json(progress))
