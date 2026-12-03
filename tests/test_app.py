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
    assert not app.warning  # the route finder's example has a route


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
    assert "All three parts correct!" in [s.value for s in app.success]

    next(b for b in app.button if b.label == "Next question").click().run()
    assert app.session_state.step_results is None
    answer_step_question(app, correct=False)
    assert len(app.error) == 3


def test_answering_a_route_question_step_by_step():
    from trainer.data_loader import build_graph, load_data
    from trainer.route_quiz import correct_next_steps

    graph = build_graph(load_data())
    app = run_app()
    question = app.session_state.route_question
    steps_needed = len(question["planned_route"])

    for step in range(steps_needed):
        current = app.session_state.route_question["current"]
        reaction = correct_next_steps(graph, current, question["target"])[0]
        key = f"{app.session_state.route_number}_{step}"
        app.selectbox(key=f"route_node_{key}").set_value(reaction["to"])
        app.selectbox(key=f"route_reagent_{key}").set_value(reaction["reagents"])
        next(b for b in app.button if b.label == "Check step").click().run()
        assert not app.exception

    assert any("all" in s.value and "steps right" in s.value for s in app.success)
    answered = app.session_state.progress["questions_answered"]
    assert answered == steps_needed

    next(b for b in app.button if b.label == "Next route question").click().run()
    assert app.session_state.route_question["steps"] == []


def test_route_step_without_answers_shows_a_warning():
    app = run_app()
    next(b for b in app.button if b.label == "Check step").click().run()
    warnings = [w.value for w in app.warning]
    assert "Choose a functional group and a reagent first." in warnings


def test_auto_save_writes_progress_to_the_file(tmp_path, monkeypatch):
    path = tmp_path / "progress.json"
    monkeypatch.setenv("TRAINER_PROGRESS_FILE", str(path))
    app = run_app()
    answer_step_question(app, correct=True)
    assert '"questions_answered": 1' in path.read_text(encoding="utf-8")

    # A fresh session loads the saved file.
    assert run_app().session_state.progress["questions_answered"] == 1


def test_broken_auto_save_file_starts_fresh_with_a_warning(tmp_path, monkeypatch):
    path = tmp_path / "progress.json"
    path.write_text("not json", encoding="utf-8")
    monkeypatch.setenv("TRAINER_PROGRESS_FILE", str(path))
    app = run_app()
    assert app.session_state.progress["questions_answered"] == 0
    assert any("starting fresh" in w.value for w in app.warning)


def test_reset_is_auto_saved(tmp_path, monkeypatch):
    path = tmp_path / "progress.json"
    monkeypatch.setenv("TRAINER_PROGRESS_FILE", str(path))
    app = run_app()
    answer_step_question(app, correct=True)
    next(b for b in app.button if b.label == "Reset progress").click().run()
    assert '"questions_answered": 0' in path.read_text(encoding="utf-8")
