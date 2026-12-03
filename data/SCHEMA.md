# Reaction data format (`data/reactions.json`)

All of the chemistry lives in one JSON file. The Python code never hard-codes a
reaction, so fixing a reagent or adding a reaction only means editing the JSON
and running `python scripts/validate_reactions.py`.

The file is one JSON object with three lists:

```json
{
  "nodes": [ ... ],
  "reactions": [ ... ],
  "extra_reactions": [ ... ]
}
```

## `nodes`: the functional groups

Each node is a box on the synthesis map.

| Field   | Type   | Required | Meaning |
|---------|--------|----------|---------|
| `id`    | string | yes | Short unique name used in the code, lowercase with underscores, e.g. `"alcohol_1"`. |
| `name`  | string | yes | Name shown to the user, e.g. `"1° alcohol"`. |
| `notes` | string | no  | A fact worth remembering about this group. |

```json
{"id": "alcohol_3", "name": "3° alcohol", "notes": "Not oxidised by acidified potassium dichromate(VI)."}
```

## `reactions`: the arrows (graph edges)

Each reaction turns one functional group into another in a single step. The
route finder only follows these.

| Field                  | Type    | Required | Meaning |
|------------------------|---------|----------|---------|
| `id`                   | string  | yes | Unique name, normally `"<from>_to_<to>"`. Used as the key for mastery scores. |
| `from`                 | string  | yes | `id` of the starting node. |
| `to`                   | string  | yes | `id` of the product node. |
| `name`                 | string  | yes | Short name of the reaction, e.g. `"Nitration"`. |
| `reagents`             | string  | yes | What you add. |
| `conditions`           | string  | yes | Temperature, solvent, catalyst and so on. |
| `reaction_type`        | string  | yes | The reaction type or mechanism, e.g. `"Nucleophilic substitution"`. Used for the per-type progress chart. |
| `changes_chain_length` | boolean | yes | `true` if a carbon–carbon bond is made or broken (e.g. KCN adds one carbon; cracking breaks the chain). |
| `spec_ref`             | string  | yes | The AQA 7405 specification section, e.g. `"3.3.3.1"`. |
| `needs_check`          | boolean | yes | `true` if the chemistry should be checked by a teacher. Shown with ⚠️ in `CHECK_REACTIONS.md`. |
| `notes`                | string  | no  | Extra detail, including any place where the map and the spec disagree. |

```json
{
  "id": "halogenoalkane_to_nitrile",
  "from": "halogenoalkane",
  "to": "nitrile",
  "name": "Substitution with cyanide",
  "reagents": "KCN",
  "conditions": "Warm, ethanol solvent",
  "reaction_type": "Nucleophilic substitution",
  "changes_chain_length": true,
  "spec_ref": "3.3.3.1",
  "needs_check": false,
  "notes": "Adds one carbon to the chain."
}
```

## `extra_reactions`: reactions kept out of the route graph

Polymerisation joins many molecules together, so it is not a "functional
group A becomes functional group B" step. These reactions are listed for
reference only and the route finder ignores them.

| Field           | Type            | Required | Meaning |
|-----------------|-----------------|----------|---------|
| `id`            | string          | yes | Unique name. |
| `name`          | string          | yes | e.g. `"Addition polymerisation"`. |
| `reactants`     | list of strings | yes | What reacts, e.g. `["diol", "dicarboxylic acid"]`. |
| `product`       | string          | yes | e.g. `"Poly(ester)"`. |
| `reagents`      | string          | yes | |
| `conditions`    | string          | yes | |
| `reaction_type` | string          | yes | |
| `spec_ref`      | string          | yes | |
| `notes`         | string          | no  | |

## Rules the validation script checks

1. Every required field is present and has the right type, and strings are not empty.
2. Node ids and reaction ids are unique.
3. Every reaction's `from` and `to` is a known node id, and they are different.
4. No two reactions have the same `from` and `to` (that would be a duplicate edge).
