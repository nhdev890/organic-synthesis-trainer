"""Streamlit app: an adaptive revision trainer for AQA organic synthesis.

Run it with:  streamlit run app.py

This file only deals with the screen. All the logic (graph, BFS, quiz
marking) is in the `trainer` package, which is what the tests check.
"""

import altair as alt
import pandas as pd
import streamlit as st

from trainer.data_loader import build_graph, load_valid_data, node_names, reactions_by_id
from trainer.mastery import MAX_BOX, choose_reaction, get_record, is_weak, new_progress, record_answer
from trainer.progress_report import overall_mastery, reaction_rows, type_rows
from trainer.quiz import QUESTION_PARTS, is_fully_correct, make_question, mark_question
from trainer.route_finder import describe_route, find_shortest_routes
from trainer.route_quiz import (
    all_reagent_options,
    all_route_pairs,
    choose_route_question,
    mark_route_step,
)
from trainer.storage import (
    auto_save_path,
    load_progress_file,
    progress_from_json,
    progress_to_json,
    remove_unknown_reactions,
    save_progress_file,
)

st.set_page_config(page_title="Organic Synthesis Trainer", page_icon="⚗️")


@st.cache_data
def get_data():
    """Load and check the reaction data once, then reuse it on every rerun."""
    return load_valid_data()


@st.cache_data
def get_route_pairs():
    """Work out every possible route question once (runs BFS for every pair)."""
    return all_route_pairs(build_graph(get_data()))


try:
    DATA = get_data()
except ValueError as error:
    st.error(f"The app can't start because of a problem with the reaction data.\n\n{error}")
    st.stop()

GRAPH = build_graph(DATA)
NAMES = node_names(DATA)
REACTIONS = reactions_by_id(DATA)
REAGENT_OPTIONS = all_reagent_options(DATA["reactions"])
NODE_IDS = sorted(NAMES, key=lambda node_id: NAMES[node_id])
BAR_COLOUR = "#2a6f97"  # one colour: each chart shows a single measure


def show_reaction(reaction):
    """Show the details of one reaction."""
    chain = " · changes chain length" if reaction["changes_chain_length"] else ""
    st.markdown(
        f"**{NAMES[reaction['from']]} → {NAMES[reaction['to']]}** ({reaction['name']})  \n"
        f"Reagents: {reaction['reagents']}  \n"
        f"Conditions: {reaction['conditions']}  \n"
        f"Type: {reaction['reaction_type']}{chain} · spec {reaction['spec_ref']}"
    )
    if reaction.get("notes"):
        st.caption(reaction["notes"])


# ---- Progress (saved between sessions) --------------------------------------

def start_progress():
    """Put progress into the session the first time the page loads."""
    if "progress" in st.session_state:
        return
    path = auto_save_path()
    progress = new_progress()
    if path:
        try:
            progress = remove_unknown_reactions(load_progress_file(path), REACTIONS)
        except (OSError, ValueError) as error:
            st.warning(f"Could not load {path}, so starting fresh: {error}")
    st.session_state.progress = progress


def auto_save():
    """Write progress to the auto-save file, if auto-save is turned on."""
    path = auto_save_path()
    if path:
        try:
            save_progress_file(st.session_state.progress, path)
        except OSError as error:
            st.warning(f"Could not save progress to {path}: {error}")


def save_answer(reaction_id, correct):
    """Record one answer and auto-save it if that is turned on."""
    record_answer(st.session_state.progress, reaction_id, correct)
    auto_save()


def load_uploaded_progress():
    """Replace progress with the file just uploaded.

    This is a callback: Streamlit runs it as soon as a file is chosen, before
    the rest of the page is drawn, so every tab sees the loaded progress.
    """
    uploaded = st.session_state.progress_upload
    if uploaded is None:
        return  # The file was removed from the uploader; keep current progress.
    try:
        text = uploaded.getvalue().decode("utf-8")
        progress = remove_unknown_reactions(progress_from_json(text), REACTIONS)
    except (UnicodeDecodeError, ValueError) as error:
        st.session_state.upload_message = ("error", f"Could not load that file: {error}")
        return
    st.session_state.progress = progress
    st.session_state.upload_message = ("success", "Progress loaded.")
    auto_save()


def reset_progress():
    st.session_state.progress = new_progress()
    auto_save()


def progress_sidebar():
    """Show a progress summary and the save/load controls."""
    progress = st.session_state.progress
    weak = sum(is_weak(progress, reaction_id) for reaction_id in REACTIONS)
    st.sidebar.header("Your progress")
    st.sidebar.write(f"Answers given: {progress['questions_answered']}")
    st.sidebar.write(f"Weak reactions: {weak} of {len(REACTIONS)}")

    st.sidebar.download_button(
        "Download progress", progress_to_json(progress),
        file_name="progress.json", mime="application/json",
    )
    st.sidebar.file_uploader(
        "Load a progress file", type="json", key="progress_upload", on_change=load_uploaded_progress,
    )
    # Show the result of the last upload once, then forget it.
    if "upload_message" in st.session_state:
        kind, message = st.session_state.pop("upload_message")
        if kind == "error":
            st.sidebar.error(message)
        else:
            st.sidebar.success(message)

    path = auto_save_path()
    if path:
        st.sidebar.caption(f"Auto-saving to {path}")
    else:
        st.sidebar.caption("Progress is lost when you close the tab, so download it before you go.")
    st.sidebar.button("Reset progress", on_click=reset_progress)


# ---- Route finder -----------------------------------------------------------

def route_finder_tab():
    st.subheader("Find a route")
    left, right = st.columns(2)
    # Start on an example that has a route, so the tab isn't empty.
    start = left.selectbox(
        "Start", NODE_IDS, index=NODE_IDS.index("alkene"), format_func=NAMES.get, key="finder_start",
    )
    target = right.selectbox(
        "Target", NODE_IDS, index=NODE_IDS.index("ketone"), format_func=NAMES.get, key="finder_target",
    )

    if start == target:
        st.info("Pick two different functional groups.")
        return

    routes = find_shortest_routes(GRAPH, start, target)
    if not routes:
        st.warning(f"There is no route from {NAMES[start]} to {NAMES[target]} on the AQA map.")
        return

    steps = len(routes[0])
    st.success(f"{len(routes)} shortest route(s), {steps} step(s) each.")
    for number, route in enumerate(routes, start=1):
        with st.expander(f"Route {number}: {describe_route(route, start, NAMES)}", expanded=number == 1):
            for reaction in route:
                show_reaction(reaction)


def extra_reactions_section():
    """List the polymerisation reactions that are not part of the route graph."""
    with st.expander("Polymerisation (not part of the route finder)"):
        st.caption("These join many molecules into a chain, so they aren't one-step conversions.")
        for reaction in DATA["extra_reactions"]:
            reactants = " + ".join(reaction["reactants"])
            st.markdown(
                f"**{reaction['name']}**: {reactants} → {reaction['product']}  \n"
                f"{reaction['reaction_type']} · spec {reaction['spec_ref']}"
            )
            if reaction.get("notes"):
                st.caption(reaction["notes"])


# ---- Single-step quiz -------------------------------------------------------

def new_step_question():
    """Choose a reaction (weak ones are more likely) and store a fresh question."""
    reaction = choose_reaction(st.session_state.progress, DATA["reactions"])
    st.session_state.step_question = make_question(reaction, DATA["reactions"], NAMES)
    st.session_state.step_results = None
    # A new number gives the radio buttons new keys, so old answers are cleared
    # even if the same reaction comes up twice in a row.
    st.session_state.step_number = st.session_state.get("step_number", 0) + 1


def single_step_tab():
    st.subheader("Single-step quiz")
    if "step_question" not in st.session_state:
        new_step_question()
    question = st.session_state.step_question
    st.markdown(question["prompt"])

    with st.form("step_form"):
        answers = {}
        for field, label in QUESTION_PARTS.items():
            answers[field] = st.radio(
                label, question["parts"][field]["options"], index=None,
                key=f"step_{field}_{st.session_state.step_number}",
            )
        submitted = st.form_submit_button("Check answer", disabled=st.session_state.step_results is not None)

    # Only mark once, even if the button is pressed twice quickly.
    if submitted and st.session_state.step_results is None:
        results = mark_question(question, answers)
        st.session_state.step_results = results
        save_answer(question["reaction_id"], is_fully_correct(results))

    results = st.session_state.step_results
    if results is not None:
        show_step_feedback(question, results)
        st.button("Next question", on_click=new_step_question, type="primary")


def show_step_feedback(question, results):
    """Say which parts were right and show the full reaction."""
    if is_fully_correct(results):
        st.success("All three parts correct!")
    else:
        for field, correct in results.items():
            if not correct:
                answer = question["parts"][field]["answer"]
                st.error(f"{QUESTION_PARTS[field]}: the answer is **{answer}**")
    box = get_record(st.session_state.progress, question["reaction_id"])["box"]
    st.caption(f"This reaction is now in box {box} of {MAX_BOX}.")
    show_reaction(REACTIONS[question["reaction_id"]])


# ---- Route quiz -------------------------------------------------------------

def new_route_question():
    """Pick a start/target pair that goes through weak reactions."""
    question = choose_route_question(get_route_pairs(), st.session_state.progress)
    question["current"] = question["start"]
    question["steps"] = []
    question["message"] = ""
    st.session_state.route_question = question
    st.session_state.route_number = st.session_state.get("route_number", 0) + 1


def submit_route_step():
    """Mark the step the user just entered (runs when they press the button)."""
    question = st.session_state.route_question
    number = st.session_state.route_number
    step_key = f"{number}_{len(question['steps'])}"
    chosen_node = st.session_state.get(f"route_node_{step_key}")
    chosen_reagents = st.session_state.get(f"route_reagent_{step_key}")
    if chosen_node is None or chosen_reagents is None:
        question["message"] = "Choose a functional group and a reagent first."
        return

    result = mark_route_step(
        GRAPH, question["current"], question["target"], question["planned_route"],
        chosen_node, chosen_reagents,
    )
    save_answer(result["reaction"]["id"], result["correct"])
    result["from"] = question["current"]
    result["chosen_node"] = chosen_node
    result["chosen_reagents"] = chosen_reagents
    question["steps"].append(result)
    question["current"] = result["next_node"]
    question["message"] = ""


def show_route_step(number, step):
    """Show one marked step of the user's route."""
    reaction = step["reaction"]
    if step["correct"]:
        st.markdown(
            f"✅ Step {number}: {NAMES[step['from']]} → {NAMES[reaction['to']]} using {reaction['reagents']}"
        )
        return
    if step["node_ok"]:
        st.markdown(
            f"❌ Step {number}: {NAMES[reaction['to']]} is right, but the reagent is "
            f"**{reaction['reagents']}** (you chose {step['chosen_reagents']})"
        )
    else:
        st.markdown(
            f"❌ Step {number}: you chose {NAMES[step['chosen_node']]}. A shortest route goes "
            f"{NAMES[step['from']]} → **{NAMES[reaction['to']]}** using **{reaction['reagents']}**"
        )
    st.caption(f"{reaction['conditions']} · {reaction['reaction_type']}")


def route_quiz_tab():
    st.subheader("Route quiz")
    if "route_question" not in st.session_state:
        new_route_question()
    question = st.session_state.route_question
    steps_needed = len(question["planned_route"])

    st.markdown(
        f"Give the shortest route from **{NAMES[question['start']]}** to "
        f"**{NAMES[question['target']]}** ({steps_needed} steps)."
    )
    if question["targets_weak"]:
        st.caption("This route goes through at least one of your weak reactions.")

    for number, step in enumerate(question["steps"], start=1):
        show_route_step(number, step)

    if question["current"] != question["target"]:
        route_step_form(question)
    else:
        show_route_summary(question)


def route_step_form(question):
    """Ask for the next step of the route."""
    step_key = f"{st.session_state.route_number}_{len(question['steps'])}"
    with st.form(f"route_form_{step_key}"):
        st.markdown(f"You have **{NAMES[question['current']]}**. What is the next step?")
        st.selectbox(
            "Next functional group", NODE_IDS, index=None, format_func=NAMES.get,
            key=f"route_node_{step_key}", placeholder="Choose a functional group",
        )
        st.selectbox(
            "Reagent(s)", REAGENT_OPTIONS, index=None,
            key=f"route_reagent_{step_key}", placeholder="Choose the reagent(s)",
        )
        st.form_submit_button("Check step", on_click=submit_route_step)
    if question["message"]:
        st.warning(question["message"])


def show_route_summary(question):
    """Show the score and a model answer once the route is finished."""
    right = sum(step["correct"] for step in question["steps"])
    total = len(question["steps"])
    if right == total:
        st.success(f"Route complete: all {total} steps right!")
    else:
        st.info(f"Route complete: {right} of {total} steps right.")
    route_text = describe_route(question["planned_route"], question["start"], NAMES)
    with st.expander(f"Model answer: {route_text}"):
        for reaction in question["planned_route"]:
            show_reaction(reaction)
    st.button("Next route question", on_click=new_route_question, type="primary")


# ---- Progress ---------------------------------------------------------------

def bar_chart(rows, value, label, axis_title, domain, tooltip):
    """Return a horizontal bar chart, keeping the rows in the order given."""
    height = 26 * len(rows)
    return (
        alt.Chart(pd.DataFrame(rows))
        .mark_bar(color=BAR_COLOUR, cornerRadiusEnd=4, height={"band": 0.7})
        .encode(
            x=alt.X(f"{value}:Q", title=axis_title, scale=alt.Scale(domain=domain),
                    axis=alt.Axis(tickCount=5, gridColor="#eeeeee")),
            # labelLimit stops long names being cut off; sort=None keeps our order.
            y=alt.Y(f"{label}:N", sort=None, title=None,
                    axis=alt.Axis(labelLimit=320, labelOverlap=False, grid=False)),
            tooltip=tooltip,
        )
        .properties(height=height)
    )


def progress_tab():
    st.subheader("Progress")
    progress = st.session_state.progress
    rows = reaction_rows(DATA, progress)
    weak = sum(row["Weak"] for row in rows)

    first, second, third = st.columns(3)
    first.metric("Overall mastery", f"{overall_mastery(DATA, progress)}%")
    second.metric("Answers given", progress["questions_answered"])
    third.metric("Weak reactions", f"{weak} of {len(rows)}")

    st.markdown("**Mastery by reaction type** (weakest at the top)")
    types = type_rows(DATA, progress)
    st.altair_chart(
        bar_chart(types, "Average mastery (%)", "Type", "Average mastery (%)", [0, 100],
                  ["Type", "Average mastery (%)", "Reactions"]),
        width="stretch",
    )

    st.markdown("**Mastery by reaction** (weakest at the top)")
    st.caption(f"Box 1 = just learned or got wrong, box {MAX_BOX} = mastered. Boxes 1 and 2 count as weak.")
    st.altair_chart(
        bar_chart(rows, "Box", "Reaction", "Leitner box", [0, MAX_BOX],
                  ["Reaction", "Type", "Box", "Right", "Wrong"]),
        width="stretch",
    )
    with st.expander("Show as a table"):
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


# ---- Page layout ------------------------------------------------------------

start_progress()

st.title("Organic Synthesis Trainer")
st.caption("AQA A-level Chemistry (7405) organic synthesis routes")

finder, step_quiz, route_quiz, progress_view = st.tabs(
    ["Route finder", "Single-step quiz", "Route quiz", "Progress"]
)
with finder:
    route_finder_tab()
    extra_reactions_section()
with step_quiz:
    single_step_tab()
with route_quiz:
    route_quiz_tab()
with progress_view:
    progress_tab()

# The sidebar is drawn last so its numbers include the answer just given.
progress_sidebar()
