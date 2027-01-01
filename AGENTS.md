# AGENTS.md

Guidance for AI agents and human contributors working in this repository.

## What this project is

**pf2e-data** is the content repository for the **FourDegrees** rules engine. It authors content in
YAML for human editing and exports the JSON contract the engine consumes. One pack is one source —
one Paizo book per pack — and it carries the ORC license text and attribution that must travel with
that material.

The engine repository owns the contract: the envelope, definition kinds, member names, defaults,
and issue codes. This repository owns the content, the YAML authoring format, and the export
tooling. It never contains engine code and never forks the schema.

## Two content tiers

Content for a FourDegrees game comes from two places, and only one of them is this repository:

| Tier | Authored by | May contain |
|---|---|---|
| **ORC content pack** | this repository, one pack per book | ORC Licensed Material only: mechanics, stat blocks and their rules text, generic names |
| **Game pack** | the game designer | the designer's setting, pantheon, and homebrew — including that designer's Reserved Material |

A game loads both together. This repository authors the first tier and never the second.

## What belongs here

- ORC Licensed Material from a book: mechanics, statistics, stat blocks, generic names, and the
  structure that carries them
- The rules text inside a stat block — a feat's, spell's, action's, item's, heritage's, class feature's,
  or condition's entry — carried in the definition's `presentation.description` (see *Stat-block text*)
- The pack's ORC notice, attribution, and license metadata
- The YAML authoring format, the exporter, and the policy gate
- The synthetic `test-pack`, which exercises the pipeline and is not playable content

## What does not belong here

- **Paizo Reserved Material.** The ORC notice printed in each book designates proper nouns
  (characters, deities, locations, and terms derived from them), setting lore, artwork, dialogue,
  plots, and trade dress as Reserved Material. Check each book's notice for Expressly Designated
  Licensed Material; Player Core declares none, so nothing in it is opened up. Do not add any of
  it. Deities in particular are Reserved Material: no deity definition appears in this repository, not
  even as a fixture, and a deity's name appears only in the tooling files that keep it out of the packs.

  The owner's working rule (2026-12-05) for what that means in a stat block: what stays out is what
  belongs to the publisher's game setting — its places, organizations, peoples, characters, and
  deities, and the names derived from them. A stat block that refers to one is carried with a
  **setting slot** in place of the name (see *Setting slots*), so a game can supply the counterpart
  from its own setting. A name the book coins for a rule and not for a setting element (a heritage,
  a language, a school) is not covered by that rule: it stays held until the owner clears it by name.

  The owner's rule for creatures (2026-12-10): the name of a creature's species or family, which the
  book prints as a common noun in lowercase in running text (goblin, boggard, xulgath, cassisian), is a
  creature name and not a setting element. It is carried as printed, as Player Core's ancestry names
  are, and this clears such names as a class. The basis: the ORC lists monster statistics and creature
  types as Licensed Material; the AxE, Paizo's official FAQ for the license, asks only that a stat
  block's proper nouns be edited out; and Paizo's own summary of Reserved Material names characters,
  locations, organizations, deities, events, art, and maps, but not creatures. A `people` slot is for a
  human ethnicity or nation named for a place, not for a creature species. Everything else above still
  applies to a creature's block. A named individual creature, and the places, organizations, deities,
  and setting languages a block names, are kept out or take a slot. The lore around a block stays out,
  because the AxE says a monster's creative description is not licensed. Archives of Nethys is no guide
  to what the ORC allows. It publishes under Paizo's Community Use Policy, which permits proper names
  and lore in free, non-commercial projects only.
- **Game-specific content.** Settings, pantheons, homebrew ancestries, house rules, and anything
  else a designer invents for their game belongs in that game's own pack, under that game's own
  license and attribution.
- **Prose from outside a stat block.** Chapter introductions, ancestry and class overviews, sidebars,
  examples of play, and other narrative or lore passages stay out, even when they name nothing
  reserved. Text taken from Archives of Nethys, Foundry data, or a community pack stays out too:
  read the book, not a copy of it.
- **Engine code, or a schema the engine does not define.** Propose the change upstream instead.

## Setting slots

`eng/setting-terms.yaml` maps each setting name a stat block refers to onto a **slot**: a neutral id, a
kind (organization, region, settlement, plane, language, people, deity, other), and a generic fallback phrase.
It is the one place a printed name and its slot meet. It exists so that every pack uses the same slot
for the same name, and so that a game's author can find the printed material a slot stands for and
write a replacement for their own setting. Like the reserved terms, it sits in the tooling tree, is in
no pack and no export, and licenses nothing.

- Look the name up before authoring. If it has a slot, use that slot. If it does not, add an entry:
  the slot id says what the thing is and never echoes the printed name, the entry lists every printed
  form (plural, adjective, demonym), and it cites book and page. A printed name that is an ordinary word,
  which the scan would refuse in ordinary text, goes under `unscannedTerms` and is screened by hand. It carries no description of the
  thing; that would be setting lore.
- A name is listed in `setting-terms.yaml` or in `reserved-terms.txt`, never both. A name met only in
  lore the packs do not carry goes in `reserved-terms.txt`; it moves, with a slot, the first time a
  stat block refers to it.
- The engine reads slots. A slot a pack uses is a `settingSlots` definition: its `id` and `kind` are the
  entry’s in `setting-terms.yaml`, and its presentation name is the entry’s fallback phrase. A description
  or a name that needs it declares the slot under an alias in `presentation.slots` and writes `{{slot:<alias>}}`
  where the name goes (or `{{slot:<alias>.<form>}}` for a declared form); a session fills it from the game’s
  binding, and the fallback reads when a game supplies none. A prerequisite on a slot is a `settingTie`
  requirement, and access through one is a slot entry in `access`. Bindings belong to a game pack, never to
  a pack here. The export refuses an alias no name or description uses, a placeholder with no alias, and a slot that
  `setting-terms.yaml` does not list with the same kind and fallback.
- **A definition's own name follows the same rule** (owner's rule, 2026-12-22). A creature, feat, action, or item whose
  printed name holds a setting name keeps the rest of the name and puts the slot where the setting name was:
  `name: 'Priest of {{slot:sunDeity}}'`, or a form such as `{{slot:knightlyOrder.adjective}} Cavalry Brigade`. Do not
  replace the setting name with a generic word in the name: the scan accepts that, and a game can then never put its own
  name there. The `id` and `slug` cannot hold a placeholder, so they take the generic words (`priest-of-the-sun`). A
  name the book coins for a rule and not for a setting element is not slotted; it is held or renamed as the owner clears it.
- A deity that a carried entry names takes a slot of kind `deity` (owner's rule, 2026-12-12), as a place or an
  organization does, so a game can put a deity of its own where the name was. Only a deity a carried entry names is
  listed: the publisher's setting has far more than a game needs, and the rest stay in `reserved-terms.txt`. A
  possessive is recast ("the favored weapon of"), and a pronoun the text gives the deity is left out. The slot stands
  in for the name only. Deity definitions still never appear here: a game pack supplies its pantheon, and the packs
  refer to "the character's deity" through the engine's deity sources. A block that lists a rule for each deity of
  the setting (the *avatar* spell's battle forms) keeps that list out; the game pack's deities carry it.

## Stat-block text

Each book's ORC notice reserves trademarks, proper nouns and the terms derived from them, artwork,
characters, dialogue, locations, organizations, plots, storylines, and trade dress. Rules text is not on
that list, so the text inside a stat block is ORC Licensed Material and may be carried as printed. The
text outside a stat block is held back: it is mostly lore and narrative, and keeping to the block keeps
the boundary easy to review.

- A definition's `presentation.description` holds its block's text: requirements, trigger, frequency,
  the one-line descriptive sentence the block opens with, the effect paragraphs, degrees of success,
  and heightened or level entries. Structured lines the definition already carries (level, traits,
  actions, traditions, range, area, targets, defense, duration, prerequisites, price, bulk) are left out
  of the text.
- Take the text from the printed book with the book's current errata applied. Books and errata are kept
  in a local folder outside this repository, never inside it.
- Write it as plain text with Markdown: paragraphs separated by a blank line, `**Bold**` for the
  printed run-in headings (`**Requirements**`, `**Critical Success**`, `**Heightened (+1)**`), and a
  list for a printed list. Keep spell and item names in lowercase italics as `*name*`.
- A value the text prints that changes with heightening or level, and that the definition carries, is
  written as a placeholder: `{{path|printed}}`, for example `You deal {{effects.0.damage|2d6}} fire
  damage`. `path` names a member of the definition by dotted keys and list indexes; `printed` is the
  value as the book prints it. A host fills the placeholder from the definition as the engine resolves it
  for the cast or the character (heightening applied) and shows `printed` when it cannot, so the text
  always reads as printed without a host that resolves it. The exporter refuses a placeholder whose path
  the definition does not have, a spell placeholder whose path the engine's resolved-spell projection does not
  publish (a path into `heightening` is folded into `effects` and never resolves), or one with no printed value. Leave the Heightened entries as printed.
  A spell path is in the spell's shape (`rank`, `rangeFeet`, `target`, `duration`, `area`) or names a member of an
  operation: `effects.<i>` in the spell's own program, `outcomes.<degree>.<i>` in a degree's program, or
  `cast.variants.<n>.effects.<i>` in a cast variant's program, with `.effects.<j>` or `.otherwise.<j>` after a `when`
  operation to reach a branch. Every printed value that scales gets one, so a spell whose text is shared by its cast
  variants (a two-sided healing spell) names the variant each sentence describes.
- A block that names Reserved Material is not copied as printed. A name the rule depends on (a
  prerequisite of coming from a place or belonging to an organization, a benefit that names one) takes
  a setting slot; a name given only as an example is dropped. Record either in a YAML comment. The
  reserved-material scan reads descriptions, so it catches what is in `eng/reserved-terms.txt` and
  `eng/setting-terms.yaml`; it cannot catch a name nobody listed.
- Definitions with no stat block of their own (ancestries, classes, languages, traditions,
  vocabularies, spell lists) carry no description.

## Pack layering

```text
   game pack (designer)  --->  ORC packs (this repository)  --->  other ORC packs
        owns its license          ORC notice + attribution          same tier
```

- An ORC pack MAY depend on another ORC pack in this repository. That is how one book references
  another.
- An ORC pack SHALL NOT depend on a game pack. The dependency arrow points one way.
- A game pack depends on the ORC packs it uses and references their definitions by pack-qualified id.

This works because the engine resolves the two kinds of selection differently. Content references
inside a pack resolve only against that pack and its declared direct dependencies. Build selections
— ancestry, class, feats, and the deity and domain a character chooses — resolve across the entire
supplied pack set. That asymmetry is what lets a game pack supply a pantheon without this
repository ever knowing the pantheon exists.

## Enforcing the boundary

Policy is enforced here, not in the engine. The engine carries license metadata verbatim and
deliberately has no denylist, license allowlist, or name gate; this repository's export gate is the
authority. The export gate applies the requirements below before writing any pack. The synthetic
fixture is explicitly marked and describes no published content.

- **Role and provenance** — every pack has a role and a provenance manifest naming the source,
  the pages reviewed, and the categories deliberately excluded. A pack without one fails.
- **Kind allowlist** — repository policy and each pack's provenance manifest list the definition
  kinds the pack may contain. `deities` is forbidden, so a `deities/` directory has no legal home.
- **Reserved-material scan** — a curated list of Paizo proper nouns, `eng/reserved-terms.txt`, and the
  printed names in `eng/setting-terms.yaml` are
  matched against every authored string and every exported presentation entry of every ORC pack. An
  ORC pack fails when the list is empty. A hit names the file, line, and token. License and provenance
  fields are exempt, because attribution requires the printed title. The lists sit in the tooling tree,
  never in a pack, so ORC Licensed Material never carries the names it excludes.
- **Setting slots** — `eng/setting-terms.yaml` is checked for shape: unique slot ids, a known kind, a
  fallback, at least one printed name and one source, no name listed twice or also in the reserved
  terms, and no slot id or fallback that itself uses a listed name. An ORC pack’s `settingSlots`
  definitions are checked against it: each must be listed, with the same kind and its fallback as the name.
- **Dependency direction** — every dependency must name another pack in this repository. An edge
  that leaves the ORC set or targets the synthetic fixture fails.
- **Expected counts** — a pack declares how many definitions of each kind it should export,
  including `deities: 0`. A stray entry fails before the scan runs.
- **Feat levels** — every feat states its printed level, a whole number from 1 to 20. The engine reads a missing
  level as 0 and reports no issue, so the gate is the only place the omission is caught.
- **Gate self-tests** — the gate is tested against seeded violations, so a gate that silently stops
  working fails the build.

Token scanning cannot prove originality. Whoever commits a pack change is responsible for confirming
that prose is authored here and that names were screened; the commit history records who did it.
Say so plainly in review; do not imply the gate proves it.

## Licensing

Every pack declares a non-blank `license.identifier` from `eng/license-allowlist.txt`, a non-empty
attribution array, and optionally a URL. ORC packs use `LicenseRef-ORC` and copy the `license` block in
`NOTICE.md`, which carries the ORC Notice, Paizo's requested credit, and this repository's credit;
nothing here is legal advice. The obligation to carry the ORC notice and the book's printed
attribution belongs to this repository, and `LICENSE` and `NOTICE.md` are where that text lives.

A game pack that mixes ORC Licensed Material with the designer's own Reserved Material carries both
in its own notice. This repository neither authors nor reviews those packs.

## Fixtures

Fixtures use obviously fake names (`test-pack`, `Test Item`, `Test Creature`). The synthetic pack
exists to exercise the exporter and the policy gate. Deity and domain coverage belongs to the
engine's own tests, not here. If the exporter's deity path needs
a test, construct the fixture in a temporary directory during the test and delete it; do not commit
deity content to this repository.

## Definition of done

Before considering a change complete:

- [ ] `./eng/preflight.py` passes: policy, reserved-material scan, and a current local export
- [ ] The export loads in the engine with no issues, checked with the engine's pack-set validator
      (run outside this repository)
- [ ] The pack's provenance manifest is current: pages reviewed, exclusions, and counts
- [ ] Reserved names met while reading the source are added to `eng/reserved-terms.txt`, or to
      `eng/setting-terms.yaml` with a slot when a stat block refers to them
- [ ] No setting name was replaced by a generic word where a slot belongs, in descriptions and in names
- [ ] No Reserved Material: no deities, setting lore, proper nouns, artwork, or prose from outside a
      stat block
- [ ] Stat-block text checked against the printed block and the book's current errata
- [ ] No game-specific content; it belongs to the game designer's pack
- [ ] `export/` regenerated locally from the authored YAML (it is ignored by git and never committed;
      the `packs` workflow builds it and publishes release assets, see `README.md`, "Releases")
- [ ] No engine code added, and no field the engine does not define

## Commands

```bash
./eng/preflight.py --fix       # regenerate the local export/
./eng/preflight.py             # policy, scan, and that export/ is current
```

`export/` and `dist/` are generated and ignored by git. Do not commit them, and do not push a tag or
publish a release without the owner's say: a release tag publishes the packs.

Preflight never calls the engine. The content schema is documented by the engine.

## Engine notes stay local

This repository refers to the engine only for the content schema and the intent that its packs load
there; the engine has its own license. Engine change requests, engine code reviews, notes about engine
internals, and host tools that call the engine (such as a character build check) are never kept here. A
local `notes/` folder is gitignored as a safety net.
