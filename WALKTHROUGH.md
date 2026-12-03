# Walkthrough

This is a guide to the code, written so you can learn the project quickly and
explain it in an interview. Read it top to bottom once, then open the files it
points to.

## Read the code in this order (about an hour)

1. `data/SCHEMA.md` and a few entries in `data/reactions.json`: what the data looks like.
2. `trainer/data_loader.py`: how the JSON becomes a graph (about 60 lines).
3. `trainer/route_finder.py`: the BFS. This is the most important function to understand.
4. `trainer/mastery.py`: the Leitner boxes. The second most important.
5. `trainer/quiz.py`, then `trainer/route_quiz.py`: how questions are built and marked.
6. `app.py`: the screen. It mostly calls the functions above.
7. `tests/test_route_finder.py` and `tests/test_mastery.py`: the tests show what each function promises.

## How the pieces fit together

```
data/reactions.json
        │  load_valid_data()  (data_loader.py + validation.py)
        ▼
   data dictionary ──► build_graph() ──► graph = {node: [reactions leaving it]}
        │                                        │
        │                                        ├─► find_shortest_routes()   route_finder.py
        │                                        │
        │                                        └─► all_route_pairs()        route_quiz.py
        ▼
 app.py (Streamlit) ◄──── progress dictionary ────► mastery.py (Leitner boxes)
   │ tabs: Route finder · Single-step quiz · Route quiz · Progress
   │
   └─ sidebar: download / upload / auto-save ──► storage.py
```

The rule that holds it together: **only `app.py` imports Streamlit.** Everything
in `trainer/` is plain Python that takes data in and gives data back, which is
why it can be tested with pytest without opening a browser.

### What happens when you answer a single-step question

1. `new_step_question()` in `app.py` calls `choose_reaction(progress, reactions)`.
2. `choose_reaction()` keeps the reactions that are **due** (enough questions
   have passed since you last saw them), gives each a weight of
   `2 ** (5 - box)`, and picks one at random using those weights.
3. `make_question()` builds three multiple-choice parts. Wrong options are the
   reagents, conditions and types of **other** reactions, so they're real
   chemistry. `overlaps()` stops an option like "Reduction" appearing when the
   answer is "Reduction (nucleophilic addition)", which would be unfair.
4. You press **Check answer**. `mark_question()` compares each part, and the
   reaction only counts as correct if all three parts are right.
5. `save_answer()` calls `record_answer()`, which moves the reaction up a box
   or back to box 1, and auto-saves if that is turned on.

### What happens in a route question

1. When the app starts, `all_route_pairs()` runs BFS for every start/target
   pair (25 × 25) and keeps the 141 pairs that are 2 to 4 steps apart. It is
   cached, so this only happens once.
2. `choose_route_question()` gives each pair a weight with `pair_weight()`.
   This looks at **every** shortest route for the pair, adds up the weights of
   the weak reactions on each route, and takes the **smallest** total. If any
   shortest route has no weak reactions, the weight is 0 and the pair is never
   chosen, because you could answer it without using a weak reaction.
3. For each step you choose a functional group and a reagent.
   `mark_route_step()` gets the correct next steps (the first reactions of
   every shortest route from where you are) and checks your choice against them.
4. Every step updates one reaction's mastery. If you choose the wrong group,
   the reaction you should have used is marked wrong, you are shown it, and you
   continue from the correct product, so one mistake doesn't spoil the rest of
   the question.

## Key decisions and why

**Data in JSON, not in the code.** The chemistry will need fixing (see the ⚠️
entries in `CHECK_REACTIONS.md`). Keeping it in one JSON file means a fix is a
data edit, and the validation script catches typos such as a misspelt node id.

**1°/2°/3° alcohols and amines as separate nodes.** The map draws one
"Alcohol" box, but 1° alcohols oxidise to aldehydes, 2° to ketones and 3° not
at all. If they were one node, the route finder would happily "oxidise" a 3°
alcohol to a ketone. The cost is some repeated edges (halogenoalkane → each
alcohol class), which I'd group into "reaction families" next.

**Polymerisation is left out of the graph.** A route finder answers "how do I
turn this molecule into that one?". Polymerisation joins many molecules
together, so it's listed separately as `extra_reactions`.

**BFS, not Dijkstra.** Every step costs the same (one reaction), so the
shortest route means the fewest steps. BFS finds that directly and is simpler.
Dijkstra's algorithm is for graphs where edges have different costs, such as
if I later wanted to weight steps by yield or by difficulty.

**Every shortest route, not just one.** Alkene → ketone has one shortest
route, but ester → alkene has two (via a 1° or a 2° alcohol). The route quiz
needs all of them, both to accept any correct answer and to be sure a question
really forces a weak reaction.

**Leitner boxes, not a fancier algorithm.** Algorithms like SM-2 (used by
Anki) need more settings and are harder to explain and test. Five boxes with
"right moves up, wrong goes back to 1" is easy to reason about, and the
weights give a strong bias towards weak reactions.

**Review gaps counted in questions, not days.** A day-based gap only works if
progress is saved reliably between days. Counting questions works within one
session and across sessions, and it is easy to test.

**Multiple choice, not typed answers.** "conc. H2SO4", "concentrated sulfuric
acid" and "H₂SO₄ (conc)" are all correct, and marking typed answers fairly
needs fuzzy matching. Multiple choice can be marked with a simple `==`.

**Progress as a downloadable file.** See "Saving your progress" in the README.
The short version is that Streamlit Community Cloud forgets files when it
restarts, and a database would need accounts and secret keys.

**Plain functions and dictionaries.** No classes, so the code reads like the
Python covered in CS50P weeks 0 to 5. The `trainer` package is split into
small modules, each with one job.

## Ten interview questions, with answers

**1. In one minute, what is this project?**
It's a revision tool for A-level organic chemistry. The reactions are stored
as a graph, with functional groups as nodes and reactions as edges. It can find
the shortest route between two groups using breadth-first search. The main
feature is that it's adaptive: it tracks how well I know each reaction using
Leitner boxes and deliberately sets route questions that pass through the
reactions I keep getting wrong.

**2. Why is a graph the right way to store this?**
Organic synthesis is literally "get from A to B through a chain of
reactions". That is a path in a graph. Once the data is a graph, questions like
"what's the shortest route?" become standard graph algorithms instead of
special cases. It's a directed graph because reactions only go one way: you can
oxidise a 2° alcohol to a ketone, but going back needs a different reaction
(reduction with NaBH4), which is a separate edge.

**3. How does your BFS work, and why BFS?**
BFS uses a queue. It starts from the start group, looks at every group one
reaction away, then every group two reactions away, and so on. Because it goes
layer by layer, the first time it reaches the target it has found a route with
the fewest steps. I store whole partial routes in the queue, and I keep a
dictionary of the fewest steps needed to reach each node. That stops it going
round in loops, and allowing ties is how it finds every shortest route. BFS fits
because every step costs the same. If steps had different costs, I'd use
Dijkstra's algorithm.

**4. What's the time complexity?**
Plain BFS is O(V + E), the number of nodes plus edges, because it visits each
once. My version keeps every shortest route, so in the worst case the number of
routes it keeps can grow faster than that, but on this graph (25 nodes, 48
edges) running it for all 600 or so pairs takes a few milliseconds. I'd only
optimise if the graph got much bigger.

**5. Explain the adaptive engine.**
Every reaction sits in a box from 1 to 5. Right answer: up one box. Wrong
answer: straight back to box 1. Two rules use the box. First, spacing: a
reaction in box 5 isn't asked again until 24 more questions have passed, but
box 1 can come back after one. Second, bias: among the reactions that are due,
the weight is 2 to the power of (5 − box), so a box 1 reaction is 16 times more
likely to be picked than a box 5 one.

**6. How does the route quiz make sure it tests a weak reaction?**
I work out all start/target pairs that are 2 to 4 steps apart. For each pair I
look at every shortest route. If any of those routes avoids all my weak
reactions, I skip the pair, because I could answer it without using the
reaction I need to practise. From the remaining pairs I choose one at random,
weighted by how weak the reactions on it are.

**7. How did you test it?**
With pytest, 83 tests. For BFS I built tiny graphs by hand where I know the
answer: a shortcut versus a long way round, two routes of equal length, a loop,
a one-way edge and an unreachable node. Then I tested real chemistry: alkene to
ketone must go through a 2° alcohol. For the adaptive engine I pass in a seeded
random number generator so the results are repeatable, and I check things like
"a box 1 reaction is chosen over 80% of the time against two box 5 reactions".
I also run the whole Streamlit app headless with Streamlit's `AppTest` and
answer questions in it.

**8. How do you know the chemistry is right?**
I took the reactions from the AQA synthesis map and checked each one against
the AQA specification. Where they disagreed, I followed the specification. For
example, the map says hydroxynitriles are made with "KCN, HCl catalyst" but
the specification says "KCN, followed by dilute acid". Anything I wasn't sure of
is marked with ⚠️ in `CHECK_REACTIONS.md` for a teacher to check. That file is
generated from the JSON by a script, so it can't fall out of date.

**9. How do you save progress, and what are the trade-offs?**
Progress is a small JSON file. On the live site you download it and upload it
next time. When running locally, you can set an environment variable and it
auto-saves. I didn't use a database because Streamlit Community Cloud doesn't
keep files, and a database would mean user accounts and secret keys, which is a
lot of extra complexity for a personal tool. The downside is you have to
remember to download your progress. When a file is uploaded, I validate it so
a broken or edited file gives a clear error instead of crashing the app.

**10. What would you do differently or add next?**
I'd group reactions that are really the same, like a halogenoalkane going to
1° or 2° alcohols, so one answer counts for both. I'd add typed answers with
fuzzy matching, because recalling a reagent is harder than recognising it. And
with accounts and a database, I could switch to day-based spaced repetition. I'd
also like to show real example molecules rather than just functional group names.

## Words worth knowing

- **Node / edge:** a point in a graph / a connection between two points. Here, a functional group / a reaction.
- **Directed graph:** edges have a direction (A → B doesn't mean B → A).
- **Adjacency list:** storing a graph as "each node → the list of edges leaving it". That's what `build_graph()` returns.
- **Queue (FIFO):** first in, first out. BFS uses one (`collections.deque`) so it explores in layers.
- **Spaced repetition:** reviewing things at growing intervals so you revise just before you'd forget.
- **Weighted random choice:** `random.choices(items, weights=...)`, where a bigger weight means more likely.
- **Session state:** Streamlit reruns the whole script on every click. `st.session_state` is the dictionary that survives between reruns. It's where the current question and progress live.
- **Callback:** a function passed to a button (`on_click=`) that Streamlit runs before redrawing the page.
