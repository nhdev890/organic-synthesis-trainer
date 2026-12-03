"""Smoke tests: run the Streamlit app headlessly and check it doesn't crash."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_FILE = str(Path(__file__).resolve().parent.parent / "app.py")


def run_app():
    app = AppTest.from_file(APP_FILE, default_timeout=30)
    app.run()
    return app


def test_app_starts_without_errors():
    app = run_app()
    assert not app.exception
    assert app.title[0].value == "Organic Synthesis Trainer"


def answer_step_question(app, correct=True):
    """Fill in the single-step quiz form and press 'Check answer'."""
    question = app.session_state.step_question
    number = app.session_state.step_number
    for field, part in question["parts"].items():
        options = part["options"]
        choice = part["answer"] if correct else next(o for o in options if o != part["answer"])
        app.radio(key=f"step_{field}_{number}").set_value(choice)
    next(b for b in app.button if b.label == "Check answer").click().run()


def test_answering_the_single_step_quiz():
    app = run_app()
    answer_step_question(app, correct=True)
    assert not app.exception
    assert app.success[0].value == "All three parts correct!"

    next(b for b in app.button if b.label == "Next question").click().run()
    assert app.session_state.step_results is None
    answer_step_question(app, correct=False)
    assert len(app.error) == 3
