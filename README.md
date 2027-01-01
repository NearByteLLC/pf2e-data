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
> `orc-npc-core` is a first draft of NPC Core: its 270 stat blocks, generated from the book, with the firearms, weapons, items, and rare spells printed beside them.
> It depends on the four packs above, so a game that loads it needs all of them.
> `orc-battlecry` is a first draft of Battlecry!: the jotunborn, 13 backgrounds, the commander and the guardian, 11 archetypes, 250 feats, a sorcerer
> bloodline, 30 spells, 10 rituals, the base weapons and gear, 227 magic items, and 49 troops. It depends on the five packs above. Its followers, siege weapons,
> vehicles, and skirmish rules are held: the engine has no model for them.
> `orc-war-of-immortals` is a first draft of War of Immortals: the animist and the exemplar, 16 archetypes (with the mythic destinies), 321 feats, the mythic
> callings, spells, 14 rituals, the storied weapons and armor, and the mythic runes as text, with the two errata releases applied. It depends on the packs above other than
> `orc-npc-core` and `orc-battlecry`. Its mythic artifacts, monster templates, and named mythic monsters are held.
> `orc-howl-of-the-wild` is a first draft of Howl of the Wild: six ancestries, four class options, seven archetypes, 270 feats, 33 spells, 112 items,
> 76 creatures, and 19 animal companions, with the errata applied. It depends on the packs above other than `orc-npc-core`, `orc-battlecry`, and `orc-war-of-immortals`. Its siege weapons
> and creature adjustments are held.
> `orc-treasure-vault` is a first draft of Treasure Vault (Remastered): 1,034 items (base armor, shields, and weapons, runes, specific items, bombs, poisons, other
> consumables, tattoos, spellhearts, staves, and wands) and three general feats. It depends on the packs above other than `orc-battlecry`,
> `orc-war-of-immortals`, and `orc-howl-of-the-wild`. Its artifacts, cursed items, intelligent items, and relics are held.
> `orc-dark-archive` is a first draft of Dark Archive (Remastered): the psychic and the thaumaturge, nine archetypes, 236 feats, 69 spells, seven rituals,
> four backgrounds, a heritage, an oracle mystery, a witch patron, and 23 items, with the errata applied. It depends on the packs above other than `orc-npc-core`,
> `orc-war-of-immortals`, `orc-howl-of-the-wild`, and `orc-treasure-vault`. Its mindscapes, hazards, curses, and case creatures are held.
> `orc-feybound` is a first draft of Feybound: four ancestries, a versatile heritage, seven backgrounds, a bard muse, three archetypes, 134 feats, 12 spells,
> six rituals, 50 items, 87 creatures, three animal companions, and three specific familiars. No errata had been published for the book when it was written. It depends on
> `orc-player-core`, `orc-gm-core`, `orc-player-core-2`, `orc-monster-core`, and `orc-treasure-vault`, whose own dependencies include `orc-npc-core`. Its curses, oaths, one unique weapon, and creature adjustments are held.
> `orc-monster-core-2` is a first draft of Monster Core 2: 393 of its 395 stat blocks (two named individuals are left out), generated from the book, with the two items and
> six rituals printed beside them. It depends on `orc-monster-core` and the three packs that needs or shares names with (`orc-player-core`, `orc-gm-core`, `orc-player-core-2`).
> `orc-impossible-magic` is a first draft of Impossible Magic: the magus, necromancer, runesmith, and summoner with their options and feats, seven more archetypes, four
> wizard schools, 301 spells, 30 rituals, and 312 magic items. Spellstrike, thralls, the runesmith's runes, and eidolons run; what the engine cannot say is carried as text.
> It depends on `orc-player-core`, `orc-gm-core`, and `orc-player-core-2`.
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
  package-release.py          # build the files a release publishes into dist/
  check-policy.py             # policy checks only
  pack_export.py              # shared loading, policy, and serialization logic
  test_pack_export.py         # local exporter tests, including every schema kind
  policy.json                 # schema/ruleset pins and kind allowlist
  license-allowlist.txt       # reviewed license identifiers, one exact value per line
  reserved-terms.txt          # names the reserved-material scan refuses in every ORC pack
  setting-terms.yaml          # setting names a stat block refers to, each mapped to a neutral slot
export/                       # generated JSON; built locally, ignored by git
  packs/<pack-id>.json
  indexes/presentation.json
.github/workflows/packs.yml   # builds on every push; publishes a release on a release tag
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
./eng/preflight.py             # policy, and that the local export/ is current
```

Commit the YAML only. `export/` is generated and ignored by git: a fresh clone has none until
`./eng/preflight.py --fix` builds it, and the built packs are published as release assets (see *Releases*).
Editing `export/` by hand is a mistake the second command will catch.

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

## Releases

The built packs are not kept in git. The `packs` workflow (`.github/workflows/packs.yml`) builds them from
the authored YAML on every push to `main` and every pull request, and publishes them when a release tag is
pushed. Releases are at <https://github.com/NearByteLLC/pf2e-data/releases>.

- **Tag.** `<packVersion>.<build>`: the `packVersion` every ORC pack declares, a dot, and a build number
  counted from 1, such as `draft-1.1`, then `draft-1.2`. The packs are released together as one set, because
  they depend on each other and share one presentation index. The build fails when the tag does not name the
  packs' `packVersion`, or when the tagged commit is not on `main`. A tag is never moved or reused; a fix is
  the next build number. A release whose tag begins `draft-` is marked as a pre-release.
- **Assets.** One file per ORC pack, named `<pack-id>.json` (`orc-player-core.json`, `orc-gm-core.json`,
  `orc-player-core-2.json`, `orc-monster-core.json`, `orc-npc-core.json`,
  `orc-monster-core-2.json`, `orc-impossible-magic.json`); `presentation.json`, the presentation index;
  `LICENSE` and `NOTICE.md`, copied unchanged from the tagged commit; and `SHA256SUMS`. The synthetic
  `test-pack` is not published as a pack; its entries are in the presentation index, as they are in a local
  build.
- **Checksums.** `SHA256SUMS` has one line per other asset, sorted by name: the lowercase hex SHA-256, two
  spaces, the file name. `sha256sum --check SHA256SUMS` (or `shasum -a 256 -c SHA256SUMS`) verifies a download.
- **Download.** `https://github.com/NearByteLLC/pf2e-data/releases/download/<tag>/<asset>`. A consumer pins a
  tag and the hashes it expects, and does not follow the latest release.

The files are the same bytes a local build writes: `export/packs/<pack-id>.json` and
`export/indexes/presentation.json`. To build the release files locally, without publishing anything:

```bash
./eng/package-release.py --tag draft-1.1    # writes dist/; --tag is optional and only checked
```

To release, push the commit to `main`, wait for the `packs` workflow to pass, then tag that commit and push
the tag. The owner decides when to release.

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
- **Feat levels.** Every feat states its printed level, from 1 to 20. The engine reads a missing level as 0 and
  reports no issue, so the omission is refused here.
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
./eng/preflight.py --fix                      # regenerate the local export/
./eng/preflight.py                            # verify policy and that export/ is current
./eng/export.py                               # regenerate export after local policy checks
./eng/check-policy.py                         # policy checks only
./eng/package-release.py                      # build the release files into dist/
uv run --script --locked eng/test_pack_export.py  # focused exporter tests
```

The scripts run under `uv` and declare their Python dependencies inline. Install `uv` and keep it on
`PATH`.
