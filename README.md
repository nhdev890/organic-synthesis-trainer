# Organic Synthesis Trainer

An adaptive revision trainer for AQA A-level Chemistry (7405) organic synthesis
routes. It keeps track of which individual reactions you get wrong, then sets
route questions that deliberately pass through those weak reactions, so your
revision time goes on what you don't know yet.

**Live app:** _coming soon_ <!-- Replace with your link, e.g. https://organic-synthesis-trainer.streamlit.app -->

**Screenshot:** _coming soon_
<!-- Take a screenshot of the running app, save it as docs/screenshot.png, then
     replace the line above with:  ![Screenshot of the trainer](docs/screenshot.png) -->

## What it does

| Tab | What you get |
|-----|--------------|
| **Route finder** | Pick a start and a target functional group and see every shortest route, with the reagents, conditions and reaction type for each step. |
| **Single-step quiz** | "How do you convert X into Y?" with three multiple-choice parts: reagents, conditions and reaction type. |
| **Route quiz** | "Give the shortest route from X to Y." You build the route one step at a time. The start and target are chosen so the route has to go through your weak reactions. |
| **Progress** | Charts of your mastery for every reaction and every reaction type, weakest first, plus a table. |

The data covers 25 functional groups and 48 reactions from the AQA organic
synthesis map, each checked against the specification. 1°, 2° and 3° alcohols
are separate, because they oxidise differently, and so are 1°, 2° and 3° amines.

## How it works

### 1. The reaction graph

All the chemistry is in [`data/reactions.json`](data/reactions.json). Functional
groups are the **nodes** and reactions are the **edges** of a directed graph
(an arrow from alkene to 2° alcohol doesn't mean you can go back the same way).
Each edge stores the reagents, conditions, reaction type, the AQA spec section,
and whether it changes the length of the carbon chain (for example, KCN adds a
carbon). The format is described in [`data/SCHEMA.md`](data/SCHEMA.md).

`python scripts/validate_reactions.py` checks the file for missing fields,
unknown nodes and duplicate edges, and the app runs the same check when it starts.

### 2. Route finding with breadth-first search

[`trainer/route_finder.py`](trainer/route_finder.py) uses breadth-first search
(BFS), written by hand. Every reaction counts as one step, so BFS, which looks
at all 1-step routes, then all 2-step routes and so on, is guaranteed to find
the route with the fewest steps first. It keeps going to the end of that layer
so it returns **every** shortest route, not just one.

### 3. The adaptive engine (Leitner boxes)

[`trainer/mastery.py`](trainer/mastery.py) gives every reaction a box from 1 to 5:

- A correct answer moves the reaction up one box. A wrong answer sends it back to box 1.
- A reaction in a higher box waits longer before it is asked again (1, 3, 6, 12 or 24 questions).
- Among the reactions that are due, each box down doubles the chance of being
  picked (box 1 has weight 16, box 5 has weight 1).
- Boxes 1 and 2 count as **weak**.

### 4. Route questions that target weak reactions

[`trainer/route_quiz.py`](trainer/route_quiz.py) finds every start/target pair
whose shortest route is 2 to 4 steps (141 pairs). It keeps only the pairs where
**every** shortest route includes a weak reaction. If just one route avoided it,
you could answer without ever using the reaction you need to practise. Pairs
through weaker reactions are more likely to be picked. Each step you give
updates the mastery of the reaction it used, so a route question trains several
reactions at once.

## Credit, and how this is different

Good tools for this already exist: the Royal
Society of Chemistry's **Synthesis Explorer** maps out routes between functional
groups, and the **R2R** app quizzes you on reagents. This project doesn't try
to replace them. The difference is the **adaptive** part: the trainer remembers
which individual reactions you get wrong and then builds route questions around
exactly those reactions, so each session starts from your weak spots instead of
from a random question.

The reaction data is based on the AQA "Organic Synthesis Map" and checked
against the AQA AS and A-level Chemistry specification (7404/7405). Where they
disagree, the data follows the specification.
[`CHECK_REACTIONS.md`](CHECK_REACTIONS.md) lists every reaction and marks with
⚠️ the ones that a teacher should double-check.

## Saving your progress

Progress is one small JSON file. There are two ways to keep it:

1. **Download and upload (works everywhere).** Click **Download progress** in the
   sidebar before you leave, and upload the file next time.
2. **Auto-save (on your own computer only).** Set the `TRAINER_PROGRESS_FILE`
   environment variable and the app saves after every answer and loads the file
   when it starts (see "Run it on your computer" below).

**The trade-off.** Streamlit Community Cloud has no permanent storage: any file
the app writes is wiped when the app restarts, and a single file on the server
would be shared by everyone using the app. A proper database with user log-ins
would fix both problems, but it adds accounts, passwords and secret keys to
manage. For a personal revision tool, a file you download keeps the app simple
and keeps your data with you. The downside is that you must remember to
download it.

## Run it on your computer

You need Python 3.10 or newer.

```bash
git clone https://github.com/nhdev890/organic-synthesis-trainer.git
cd organic-synthesis-trainer
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
streamlit run app.py
```

To turn on auto-save:

```bash
TRAINER_PROGRESS_FILE=progress.json streamlit run app.py          # macOS / Linux
```

```powershell
$env:TRAINER_PROGRESS_FILE="progress.json"; streamlit run app.py  # Windows PowerShell
```

`progress.json` is in `.gitignore`, so your progress isn't committed.

## Tests and checks

```bash
pytest                                  # all the tests
python scripts/validate_reactions.py    # check the reaction data
python scripts/make_check_table.py      # rebuild CHECK_REACTIONS.md after editing the data
```

The tests cover the route finder (on small hand-made graphs and on the real
data), the adaptive engine, the quiz marking, the route quiz, saving and
loading progress, the data checks, and the app itself, which they run headless
with Streamlit's testing tool.

## Project structure

```
app.py                   Streamlit user interface (the only file that uses Streamlit)
trainer/
  data_loader.py         load reactions.json and build the graph
  validation.py          check the data for mistakes
  route_finder.py        breadth-first search
  quiz.py                single-step questions and marking
  mastery.py             Leitner boxes and adaptive question choice
  route_quiz.py          choosing and marking route questions
  progress_report.py     numbers for the progress charts
  storage.py             saving and loading progress
data/
  reactions.json         all the chemistry
  SCHEMA.md              what each field means
scripts/                 validation and CHECK_REACTIONS.md generator
tests/                   pytest tests
```

[`WALKTHROUGH.md`](WALKTHROUGH.md) explains how the pieces fit together and why.

## Deploying

The app is ready for Streamlit Community Cloud: `requirements.txt` lists what
it needs and `app.py` is the entry point. Step-by-step instructions are in
[`DEPLOY.md`](DEPLOY.md).

## What I'd improve next

- **Group identical reactions.** "Halogenoalkane → 1° alcohol" and
  "Halogenoalkane → 2° alcohol" use the same reagents but are tracked
  separately. A shared "reaction family" would let one answer count for both.
- **Typed answers.** Multiple choice is easy to mark but easier than an exam.
  Typed answers with fuzzy matching (so "conc. H2SO4" matches
  "concentrated sulfuric acid") would test recall properly.
- **Time-based spacing.** Review gaps are counted in questions answered. Real
  spaced repetition uses days, which needs reliable saved progress first.
- **Accounts and a database**, so progress saves itself on the live app.
- **Structures.** Show skeletal formulas and real example molecules (for
  example "propan-2-ol → propanone") instead of only group names.
- **Teacher check.** Get the ⚠️ reactions in `CHECK_REACTIONS.md` confirmed and
  remove the warnings.
