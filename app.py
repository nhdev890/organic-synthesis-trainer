"""Streamlit app: an adaptive revision trainer for AQA organic synthesis.

Run it with:  streamlit run app.py

This file only deals with the screen. All the logic (graph, BFS, quiz
marking) is in the `trainer` package, which is what the tests check.
"""

import random

import streamlit as st

from trainer.data_loader import build_graph, load_data, node_names
from trainer.quiz import QUESTION_PARTS, is_fully_correct, make_question, mark_question
from trainer.route_finder import describe_route, find_shortest_routes

st.set_page_config(page_title="Organic Synthesis Trainer", page_icon="⚗️")


@st.cache_data
def get_data():
    """Load the reaction data once and reuse it on every rerun."""
    return load_data()


DATA = get_data()
GRAPH = build_graph(DATA)
NAMES = node_names(DATA)
NODE_IDS = sorted(NAMES, key=lambda node_id: NAMES[node_id])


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


# ---- Route finder -----------------------------------------------------------

def route_finder_tab():
    st.subheader("Find a route")
    left, right = st.columns(2)
    start = left.selectbox("Start", NODE_IDS, format_func=NAMES.get, key="finder_start")
    target = right.selectbox("Target", NODE_IDS, index=1, format_func=NAMES.get, key="finder_target")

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


# ---- Single-step quiz -------------------------------------------------------

def new_step_question():
    """Choose a reaction and store a fresh question in the session."""
    reaction = random.choice(DATA["reactions"])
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

    if submitted:
        st.session_state.step_results = mark_question(question, answers)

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
    reaction = next(r for r in DATA["reactions"] if r["id"] == question["reaction_id"])
    show_reaction(reaction)


# ---- Page layout ------------------------------------------------------------

st.title("Organic Synthesis Trainer")
st.caption("AQA A-level Chemistry (7405) organic synthesis routes")

finder, step_quiz = st.tabs(["Route finder", "Single-step quiz"])
with finder:
    route_finder_tab()
with step_quiz:
    single_step_tab()
