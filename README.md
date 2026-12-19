# pf2e-data

Content for the FourDegrees rules engine: packs authored in YAML and exported as the JSON contract the
engine consumes.

> **Status: first slices.** `orc-player-core` holds the first Player Core slices (a level-1 to level-5 dwarf
> wizard and a human fighter).
> `orc-monster-core` is a first draft of Monster Core's 443 creature stat blocks, generated from the book with the
> errata applied. `orc-player-core-2` is Player Core 2: its eight ancestries, 57 heritages, 24 backgrounds, eight classes with their options,
> 43 archetypes, 1,012 feats, 158 spells, 13 rituals, familiars, and equipment, with the three errata releases applied.
> Each pack's `provenance.yaml` records the pages reviewed, what is carried as text, and what is held back.
> `orc-gm-core` is the part of GM Core a character or a creature uses (497 items, 9 creature types, 6 special materials, 8 setting slots): the creature types'
> Recall Knowledge skills; 72 weapon, armor, shield and property runes (with the investment and reinforcement rules they need); the specific magic weapons, armor
> and shields; the precious materials; and the Treasure Trove from ammunition to worn items: oils, potions, talismans and other consumables, the scroll and wand
> templates (one `magic-scroll` and one `magic-wand`, priced by rank as printed, with the errata applied), 43 staves with their spell lists declared, 21 specific
> wands, and the held, worn, apex and companion items. Activations that the engine can model are declared; the rest stay in the item's text, each item naming the remainder in a
> `Not declared:` comment. Gems and art objects are one item per printed tier that lists its rows; their printed prices are rolls (such as 1d4×5 sp),
> which an item's `price` cannot express, so no price is carried. Alchemical items (bombs, elixirs, poisons, tools) are printed in Player Core, Player Core 2 and GM Core alike and are carried once, in
> the earlier pack; GM Core's level and Price for each were compared with that copy and agree. Artifacts, intelligent items, cursed items and relic gifts (5, 3, 4 and 64) are held: they are
> story items that need rules the engine does not model. The pack's counts are in its `provenance.yaml`. Monster Core and Player Core 2 depend on it, so a game that loads either needs `orc-gm-core`
> too (Player Core 2's specific items etch the potency and striking runes that only GM Core prints, and its monk (Metal Strikes, Adamantine Strikes), barbarian (dragon instinct) and
> Precious Ammunition feats name silver, cold iron and adamantine, whose rows only GM Core prints; the engine refuses the pack without it). It depends on `orc-player-core` for the spells its staves name.
> `test-pack` is synthetic and exists only to exercise the pipeline.

The repository names a game system; it is not affiliated with or endorsed by the publisher of that system.
Names and trademarks belong to their respective owners.

## What belongs here

| This repository | The engine repository |
|---|---|
| Creature, item, feat, spell, ancestry, class, and similar content | Rules logic, math, and data models |
| Rules prose, stat blocks, flavor text | Schemas, loaders, and validation |
| License text, attribution, and `NOTICE` | Load issues and their codes |
| Display names, slugs, and icons | |
| The YAML authoring format and export tooling | The exported JSON contract |

The engine never learns a file path or a YAML document from this repository. It reads exported JSON that a
host supplies as bytes. This repository never contains engine code or a forked schema.

The content schema (envelope, definition kinds, member names, defaults, and version rules) is owned and
documented by the engine. This repository follows it and never forks it.

`eng/policy.json` pins the schema version every pack declares, the ruleset, and the repository-wide
definition-kind allowlist. The engine's schema is a draft `1.0` until the first real pack is released, so
the engine release, not the schema version, identifies the exact contract an export was checked against;
the engine's pack-set validator prints it. Update the pins deliberately when adopting a new engine release, and check that the
export loads in that release first.

## Layout

```text
content/
  packs/<pack-id>/
    pack.yaml                 # identity, ruleset, version, license, source, dependencies
    provenance.yaml           # source review, allowed kinds, expected counts
    <kind>/*.yaml             # one file per definition; kind is a schema collection name
eng/
  preflight.py                # the single gate: policy and export drift
  export.py                   # regenerate export/ only
  check-policy.py             # policy checks only
  pack_export.py              # shared loading, policy, and serialization logic
  test_pack_export.py         # local exporter tests, including every schema kind
  policy.json                 # schema/ruleset pins and kind allowlist
  license-allowlist.txt       # reviewed license identifiers, one exact value per line
  reserved-terms.txt          # names the reserved-material scan refuses in every ORC pack
  setting-terms.yaml          # setting names a stat block refers to, each mapped to a neutral slot
export/                       # generated JSON; committed so consumers can diff it
  packs/<pack-id>.json
  indexes/presentation.json
LICENSE                       # ORC for game content and exports; MIT for everything else
NOTICE.md                     # ORC notice, attribution, and the pack license block to copy
```

## Authoring workflow

1. Create `content/packs/<pack-id>/` where `<pack-id>` matches the pack id.
2. Write `pack.yaml` with a schema version, ruleset, opaque pack and version ids, a license declaration, and
   a non-blank `source`.
3. Add `provenance.yaml` with the reviewed page ranges, deliberately excluded categories, per-pack
   kind allowlist, and expected counts for all kinds. Add any reserved names met in the source to
   `eng/reserved-terms.txt`, or to `eng/setting-terms.yaml` with a slot when a stat block refers to them.
4. Add one YAML file per definition under the matching `definitions` collection directory.
   The schema's collections are `actors`, `items`, `actions`, `ancestries`, `heritages`,
   `backgrounds`, `classes`, `archetypes`, `classOptions`, `feats`, `features`, `familiarAbilities`,
   `deities`, `domains`, `languages`, `traditions`, `spells`, `rituals`, `spellLists`, `conditions`,
   `manifestations`, `creatureTraits`, `creatureTypes`, and `specialMaterials`. Policy forbids `deities`.
   `creatureTraits` and `creatureTypes` are vocabularies: each file holds only an `id` and its
   `presentation`, and the export writes the ids as an array of strings.
5. Give each definition a `presentation` block. It is stripped from the exported engine JSON and written to
   `export/indexes/presentation.json`, keyed by `{ packId, kind, id }`. The kind keeps a vocabulary token
   distinct from a definition with the same spelling, such as an ancestry and its trait.
6. Interpret source material into YAML with human or agent review. The exporter does not parse PDFs or
   infer mechanics from prose: it preserves declared schema members, rejects unknown definition-level
   fields, and leaves nested contract validation to FourDegrees.
7. Regenerate and verify:

```bash
./eng/preflight.py --fix       # regenerate export/
./eng/preflight.py             # policy and export drift
```

Commit the YAML and the regenerated JSON together. Editing `export/` by hand is a mistake the drift check
will catch.

Run the focused exporter tests with `uv run --script --locked eng/test_pack_export.py`.

### Checking that packs load in the engine

Nothing in this repository calls the engine, so preflight does not prove that an export loads. The engine
is not yet publicly available. With an engine checkout, check the export with the engine's pack-set
validator:

```bash
dotnet run --project FourDegrees.Content.Validate -c Release -- --schema <version pinned in eng/policy.json>
dotnet run --project FourDegrees.Content.Validate -c Release -- <this repository>/export/packs/*.json
```

The first confirms the engine accepts the pinned schema. The second loads every pack as one set and exits
non-zero on any issue. Run both before committing a pack change.

## Content policy

The engine deliberately does not enforce content policy. This repository does:

- **One source per pack.** A pack is one book or one coherent source, never a bundle of unrelated sources.
  `pack.yaml` declares its `source`; the export check requires it to be non-blank.
- **License allowlist.** Every pack's `license.identifier` must appear in `eng/license-allowlist.txt`. Add a
  value only after the license has been reviewed. The synthetic scaffold license is listed so the example
  pipeline runs; remove it when real content lands.
- **Ruleset assertion.** Every pack declares the ruleset pinned in `eng/policy.json`. The engine carries the
  token and does not gate on it.
- **Definition-kind allowlist.** `eng/policy.json` limits ORC packs to the engine-supported kinds this
  repository may carry. `deities` is intentionally excluded as Reserved Material; deity content belongs in a
  game pack, not an ORC source pack.
- **Provenance and counts.** Every pack has a provenance manifest that records its role, source, reviewed pages,
  excluded categories, per-pack kind allowlist, and expected count for each schema kind.
- **Reserved-material scan.** `eng/reserved-terms.txt` lists the reserved names, and every ORC pack is scanned
  against it; an ORC pack fails when the list is empty. The preflight scans authored YAML and the generated
  presentation entries; license and provenance fields are excluded from the scan. The list lives in the
  tooling tree so no pack carries the names it excludes, and it licenses none of them.
- **Setting slots.** `eng/setting-terms.yaml` maps each setting name a stat block refers to onto a neutral slot
  with a generic fallback phrase, so packs use one slot per name and a game can supply its own counterpart. Its
  printed names join the scan, and the file is checked for shape and for a name listed twice.
- **Dependency direction.** ORC packs may depend only on another ORC pack in this repository. They cannot
  depend on game packs or the synthetic fixture.
- **Attribution.** Every pack declares a non-empty attribution array. The statement that satisfies the
  project's obligations, and the license text it refers to, are owned by this repository and kept in
  `LICENSE` and `NOTICE.md`.
- **Presentation boundary.** Display names, slugs, icons, and stat-block text live only in the presentation
  index. They never appear in engine definitions.
- **Stat-block text only.** A definition's `presentation.description` carries the rules text printed inside
  its stat block, which the book's ORC notice leaves as Licensed Material. Prose from outside a stat block
  (introductions, overviews, sidebars, lore) is not carried. `AGENTS.md` has the details.

## Licensing

This repository is intended to carry licensed game content, including the license text and attribution that
must travel with it. That is the opposite posture from the engine repository, which carries no content.

- Game content in `content/packs/` and the exports in `export/` are under the ORC License; the tooling,
  documentation, and synthetic fixture are under MIT. `LICENSE` states the split.
- `NOTICE.md` carries the four statements ORC §III requires (ORC Notice, attribution, Reserved Material,
  Expressly Designated Licensed Material) and the `license` block every ORC pack copies into `pack.yaml`,
  with identifier `LicenseRef-ORC` (the ORC License has no SPDX identifier).
- Exported packs are themselves ORC Licensed Material: no further terms may be added to them.
- A human owner reviews every source and license before it is added.
- Nothing here is legal advice.

## Commands

```bash
./eng/preflight.py --fix                      # regenerate committed export
./eng/preflight.py                            # verify policy and export drift
./eng/export.py                               # regenerate export after local policy checks
./eng/check-policy.py                         # policy checks only
uv run --script --locked eng/test_pack_export.py  # focused exporter tests
```

The scripts run under `uv` and declare their Python dependencies inline. Install `uv` and keep it on
`PATH`.
