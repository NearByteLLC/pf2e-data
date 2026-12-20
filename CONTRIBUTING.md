# Contributing

## Before you add content

The repository policy — what may and may not be committed — is in `AGENTS.md`. Read it first; the
rules below assume it.

1. **Choose one source.** A pack is one book or one coherent source. If you are adding a second source,
   create a second pack; do not bundle it.
2. **Review provenance and policy.** Every real pack needs `provenance.yaml` with reviewed pages, excluded
   categories, per-pack allowed kinds, and expected counts for all schema kinds. Add any reserved names met in
   the source to `eng/reserved-terms.txt`.
3. **Confirm the license.** The pack's `license.identifier` must be on `eng/license-allowlist.txt` before it
   can export. Adding a source whose license has not been reviewed is the one mistake this repository cannot
   detect for you. Ask the owner.
4. **Do not add engine code.** Rules logic belongs in the engine repository. This repository may contain
   content, the YAML authoring format, and export tooling only.
5. **Do not fork the schema.** The engine owns the envelope, definition kinds, member names, defaults, and
   issue codes. If the shape does not fit, propose a change there rather than inventing a field here.

## Adding a definition

- Put one YAML file per definition under the matching collection directory. The directory name is
  the engine's exact `definitions` key; the schema supports the 24 kinds listed in `README.md`, and
  policy forbids `deities`.
- Use an opaque `id`. The companion convention is lowercase alphanumerics with internal hyphens, at least
  two characters, no leading or trailing hyphen, unique within the pack across all definition kinds.
  Creature trait and type tokens are unique across those two vocabularies and may share a definition's id.
- Reference another definition as `{ id }` for the same pack or `{ packId, id }` for a direct dependency.
  There is no search path and no fallback.
- Give every definition a `presentation` block with a non-blank `name`; `slug`, `icon`, and `description`
  are optional. The block is exported to the presentation index and never to engine definitions.
  `description` holds the text of the definition's stat block as printed, with errata applied; see
  *Stat-block text* in `AGENTS.md` for what it covers and how it is formatted.
- Keep engine definition fields at the YAML document's top level; the exporter rejects unknown members
  there and strips only `presentation`. It preserves nested values for FourDegrees to validate against its
  contract. Do not invent fields or use comments, presentation, or companion metadata to carry rules.
- The repository policy excludes `deities` from ORC packs. Deity data belongs in a separate game pack.
- Interpret books and other sources deliberately. This pipeline does not parse PDFs or convert prose to
  mechanics; every authored entry, its stat-block text included, needs human or agentic review against the
  source, its errata, and the engine contract.

## Export and verify

```bash
./eng/preflight.py --fix
./eng/preflight.py
uv run --script --locked eng/test_pack_export.py
```

Then check that the export loads in the engine with the engine's pack-set validator; see `README.md`,
"Checking that packs load in the engine". Preflight does not call the engine.

Commit the YAML only. `export/` is generated and ignored by git; the `packs` workflow rebuilds it on every
push and pull request, and the built packs are published as release assets (see `README.md`, "Releases").
Loading in the engine is the authority; the exporter performs only the checks it needs to produce a stable
corpus.

## The synthetic pack

`content/packs/test-pack/` exists to exercise the pipeline. Delete it when the first real source is added,
and remove `Test-License-1.0` from `eng/license-allowlist.txt` at the same time.
