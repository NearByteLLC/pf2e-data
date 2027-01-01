#!/usr/bin/env -S uv run --script --locked
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml==6.0.2"]
# ///
"""Focused tests for schema-aware YAML pack export."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

import yaml

import pack_export

EXPECTED_KINDS = {
    "actors",
    "items",
    "actions",
    "ancestries",
    "heritages",
    "backgrounds",
    "classes",
    "archetypes",
    "classOptions",
    "feats",
    "features",
    "familiarAbilities",
    "deities",
    "domains",
    "languages",
    "traditions",
    "spells",
    "rituals",
    "spellLists",
    "conditions",
    "afflictions",
    "manifestations",
    "creatureTraits",
    "creatureTypes",
    "specialMaterials",
    "settingSlots",
}


def _write_pack(
    root: Path, definitions: dict[str, list[dict[str, Any]]], pack_id: str = "test-pack"
) -> Path:
    directory = root / "content" / "packs" / pack_id
    directory.mkdir(parents=True)
    pack = {
        "schemaVersion": "1.0",
        "ruleset": "remaster",
        "packId": pack_id,
        "packVersion": "test-0.1",
        "source": "Temporary exporter test fixture",
        "license": {
            "identifier": "Test-License-1.0",
            "attribution": ["Temporary exporter test fixture."],
        },
        "dependencies": [],
    }
    (directory / "pack.yaml").write_text(
        yaml.safe_dump(pack, sort_keys=False), encoding="utf-8"
    )
    provenance = {
        "role": "fixture",
        "source": "Temporary exporter test fixture",
        "pagesReviewed": [],
        "categoriesExcluded": [],
        "allowedDefinitionKinds": sorted(definitions),
        "expectedCounts": {
            kind: len(definitions.get(kind, []))
            for kind in EXPECTED_KINDS
        },
    }
    (directory / "provenance.yaml").write_text(
        yaml.safe_dump(provenance, sort_keys=False), encoding="utf-8"
    )

    for kind, entities in definitions.items():
        kind_directory = directory / kind
        kind_directory.mkdir()

        for entity in entities:
            (kind_directory / f"{entity['id']}.yaml").write_text(
                yaml.safe_dump(entity, sort_keys=False), encoding="utf-8"
            )

    return directory


def _write_policy(root: Path) -> None:
    directory = root / "eng"
    directory.mkdir()
    policy = {
        "schemaVersion": "1.0",
        "ruleset": "remaster",
        "allowedDefinitionKinds": sorted(EXPECTED_KINDS - {"deities"}),
    }
    (directory / "policy.json").write_text(
        json.dumps(policy), encoding="utf-8"
    )
    (directory / "license-allowlist.txt").write_text(
        "Test-License-1.0\n", encoding="utf-8"
    )
    (directory / "reserved-terms.txt").write_text(
        "# Synthetic terms for the scan tests.\nReservedFixtureToken\n", encoding="utf-8"
    )


def _setting_slot(**overrides: object) -> dict:
    slot = {
        "slot": "fixture-order",
        "kind": "organization",
        "fallback": "a fixture order",
        "terms": ["SlotFixtureToken"],
        "sources": [{"book": "Fixture Book", "pages": [1]}],
    }
    slot.update(overrides)
    return slot


def _write_setting_slots(root: Path, slots: list[dict]) -> None:
    (root / "eng" / "setting-terms.yaml").write_text(
        yaml.safe_dump({"slots": slots}), encoding="utf-8"
    )


def _make_orc(pack_directory: Path) -> None:
    """Give a temporary pack the ORC role so it may be pinned."""
    provenance_path = pack_directory / "provenance.yaml"
    provenance = yaml.safe_load(provenance_path.read_text(encoding="utf-8"))
    provenance.update({
        "role": "orc",
        "pagesReviewed": ["Synthetic p. 1"],
        "categoriesExcluded": ["Synthetic exclusion"],
    })
    provenance_path.write_text(yaml.safe_dump(provenance), encoding="utf-8")


class PackExportTests(unittest.TestCase):
    def test_schema_19_members_round_trip(self) -> None:
        definitions = {
            "items": [{
                "id": "test-item",
                "rune": {"family": "potency", "value": 1},
                "ruleExceptions": [{"key": "test-key", "value": 1}],
                "presentation": {"name": "Test Item"},
            }],
            "actors": [{
                "id": "test-minion",
                "minion": True,
                "presentation": {"name": "Test Minion"},
            }],
            "actions": [{
                "id": "test-action",
                "frequency": {"period": "round"},
                "allowInEncounter": True,
                "check": {"context": "skill", "statistic": "athletics", "dc": 15},
                "outcomes": {"success": [{"kind": "heal", "amount": 1}]},
                "maneuver": {"weapon": "test-item", "trait": "trip"},
                "ruleExceptions": [],
                "presentation": {"name": "Test Action"},
            }],
            "backgrounds": [{
                "id": "test-background",
                "flaws": ["strength"],
                "ruleExceptions": [],
                "presentation": {"name": "Test Background"},
            }],
            "spells": [{
                "id": "test-spell",
                "outcomes": {"failure": [{"kind": "heal", "amount": 1}]},
                "ruleExceptions": [],
                "presentation": {"name": "Test Spell"},
            }],
            "rituals": [{
                "id": "test-ritual",
                "outcomes": {"success": [{"kind": "heal", "amount": 1}]},
                "presentation": {"name": "Test Ritual"},
            }],
            "conditions": [{
                "id": "test-condition",
                "maxHitPointChange": {"perLevel": -1},
                "conditionalFlatCheck": {"dc": 5},
                "rest": {"ends": True},
                "role": "dying",
                "ruleExceptions": [],
                "presentation": {"name": "Test Condition"},
            }],
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, definitions)
            exported = json.loads(pack_export.build_export(root)["export/packs/test-pack.json"])

        for kind, entities in definitions.items():
            expected = {key: value for key, value in entities[0].items() if key != "presentation"}
            self.assertEqual(exported["definitions"][kind], [expected])

    def test_domains_and_a_class_options_related_domains_round_trip(self) -> None:
        definitions = {
            "domains": [{
                "id": "test-domain",
                "initialSpell": "test-initial",
                "advancedSpell": "test-advanced",
                "classOptions": ["test-mystery"],
                "presentation": {"name": "Test Domain"},
            }],
            "classOptions": [{
                "id": "test-mystery",
                "class": "test-class",
                "choice": "mystery",
                "domains": ["test-domain"],
                "presentation": {"name": "Test Mystery"},
            }],
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, definitions)
            exported = json.loads(pack_export.build_export(root)["export/packs/test-pack.json"])

        for kind, entities in definitions.items():
            expected = {key: value for key, value in entities[0].items() if key != "presentation"}
            self.assertEqual(exported["definitions"][kind], [expected])

    def test_actor_dependencies_are_not_an_engine_member(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"actors": [{
                "id": "test-actor",
                "dependencies": [],
                "presentation": {"name": "Test Actor"},
            }]})
            with self.assertRaisesRegex(pack_export.PackError, "unknown member 'dependencies'"):
                pack_export.build_export(root)

    def test_all_engine_definition_kinds_round_trip_without_field_loss(self) -> None:
        self.assertEqual(set(pack_export.DEFINITION_FIELDS), EXPECTED_KINDS)
        definitions = {
            kind: [
                {
                    "id": f"test-{kind.lower()}",
                    **{
                        field: None
                        for field in fields
                        # A vocabulary token is exported as its id alone; its identification is a table of its own.
                        if field != "id" and kind not in pack_export.VOCABULARY_KINDS
                    },
                    "presentation": {"name": f"Test {kind}"},
                }
            ]
            for kind, fields in pack_export.DEFINITION_FIELDS.items()
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, definitions)

            exported = json.loads(
                pack_export.build_export(root)["export/packs/test-pack.json"]
            )
            exported_definitions = exported["definitions"]
            presentation = json.loads(
                pack_export.build_export(root)["export/indexes/presentation.json"]
            )["entries"]

        self.assertEqual(set(exported_definitions), EXPECTED_KINDS)

        for kind, entities in definitions.items():
            if kind in pack_export.VOCABULARY_KINDS:
                self.assertEqual(exported_definitions[kind], [entities[0]["id"]])
                continue

            expected = {
                key: value
                for key, value in entities[0].items()
                if key != pack_export.COMPANION_ENTITY_FIELD
            }
            self.assertEqual(exported_definitions[kind], [expected])

        self.assertEqual(set(presentation[0]), {"packId", "kind", "id", "name"})
        self.assertEqual(
            {entry["kind"] for entry in presentation}, EXPECTED_KINDS
        )

    def test_unknown_top_level_member_is_rejected_for_new_kind(self) -> None:
        definition = {
            "id": "test-option",
            "class": "test-class",
            "choice": "test-choice",
            "notAnEngineMember": "must fail",
            "presentation": {"name": "Test Option"},
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"classOptions": [definition]})

            with self.assertRaisesRegex(
                pack_export.PackError, "unknown member 'notAnEngineMember'"
            ):
                pack_export.build_export(root)

    def test_definition_ids_respect_the_authored_minimum_length(self) -> None:
        definition = {
            "id": "a",
            "presentation": {"name": "Test Definition"},
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"features": [definition]})

            with self.assertRaisesRegex(
                pack_export.PackError, "must contain at least two lowercase"
            ):
                pack_export.build_export(root)

    def test_duplicate_ids_across_kinds_are_rejected(self) -> None:
        definition = {
            "id": "test-duplicate",
            "presentation": {"name": "Test Definition"},
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(
                root,
                {
                    "feats": [definition],
                    "features": [definition],
                },
            )

            with self.assertRaisesRegex(
                pack_export.PackError, "definition id 'test-duplicate' is declared more"
            ):
                pack_export.build_export(root)

    def test_unknown_definition_directory_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack_directory = _write_pack(root, {"items": []})
            (pack_directory / "subclasses").mkdir()

            with self.assertRaisesRegex(
                pack_export.PackError, "unknown definition kind directory"
            ):
                pack_export.build_export(root)

    def test_policy_blocks_reserved_deity_definitions_from_export(self) -> None:
        definition = {
            "id": "test-deity",
            "presentation": {"name": "Test Deity"},
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"deities": [definition]})
            _write_policy(root)

            problems = pack_export.check_policy(root)

            self.assertTrue(
                any(
                    "definition kind 'deities' is not permitted by policy" in problem
                    for problem in problems
                )
            )
            with self.assertRaisesRegex(pack_export.PackError, "policy checks failed"):
                pack_export.write_export(root)

            self.assertFalse((root / "export").exists())

    def test_reserved_material_scan_reports_source_line(self) -> None:
        definition = {
            "id": "test-item",
            "presentation": {"name": "ReservedFixtureToken Item"},
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack_directory = _write_pack(root, {"items": [definition]})
            _write_policy(root)
            provenance_path = pack_directory / "provenance.yaml"
            provenance = yaml.safe_load(provenance_path.read_text(encoding="utf-8"))
            provenance.update(
                {
                    "role": "orc",
                    "pagesReviewed": ["PDF pp. 1-2"],
                    "categoriesExcluded": ["Reserved Material"],
                    "allowedDefinitionKinds": ["items"],
                }
            )
            provenance_path.write_text(
                yaml.safe_dump(provenance, sort_keys=False), encoding="utf-8"
            )

            problems = pack_export.check_policy(root)

        self.assertTrue(
            any(
                "items/test-item.yaml:" in problem
                and "reserved material term 'ReservedFixtureToken' found"
                in problem
                for problem in problems
            )
        )
        self.assertTrue(
            any(
                "export/indexes/presentation.json: test-pack/test-item/name" in problem
                for problem in problems
            )
        )

    def test_orc_pack_requires_reserved_terms(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack_directory = _write_pack(root, {"items": []})
            _write_policy(root)
            _make_orc(pack_directory)
            (root / "eng" / "reserved-terms.txt").write_text(
                "# no terms\n", encoding="utf-8"
            )

            problems = pack_export.check_policy(root)

        self.assertTrue(
            any("ORC packs require a non-empty eng/reserved-terms.txt" in p for p in problems)
        )

    def test_reserved_terms_reject_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"items": []})
            _write_policy(root)
            (root / "eng" / "reserved-terms.txt").write_text(
                "ReservedFixtureToken\nreservedfixturetoken\n", encoding="utf-8"
            )

            problems = pack_export.check_policy(root)

        self.assertTrue(any("is repeated" in p for p in problems))

    def test_setting_slot_terms_join_the_scan(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack_directory = _write_pack(
                root,
                {"items": [{"id": "slot-item", "presentation": {"name": "SlotFixtureToken blade"}}]},
            )
            _write_policy(root)
            _make_orc(pack_directory)
            _write_setting_slots(root, [_setting_slot()])

            problems = pack_export.check_policy(root)

        self.assertTrue(
            any("reserved material term 'SlotFixtureToken' found" in p for p in problems), problems
        )

    def test_an_unscanned_setting_term_is_recorded_and_not_scanned(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack_directory = _write_pack(
                root,
                {"items": [{"id": "slot-item", "presentation": {"name": "Ordinary blade"}}]},
            )
            _write_policy(root)
            _make_orc(pack_directory)
            slot = _setting_slot(unscannedTerms=["Ordinary"])
            del slot["terms"]
            _write_setting_slots(
                root, [slot, _setting_slot(slot="second-order", terms=["ordinary"])]
            )

            problems = pack_export.check_policy(root)

        self.assertFalse(any("reserved material term" in p for p in problems), problems)
        self.assertTrue(any("the term 'ordinary' is repeated" in p for p in problems), problems)

    def test_setting_slots_reject_a_term_listed_twice(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"items": []})
            _write_policy(root)
            _write_setting_slots(
                root,
                [
                    _setting_slot(),
                    _setting_slot(slot="second-order", terms=["slotfixturetoken"]),
                    _setting_slot(slot="third-order", terms=["ReservedFixtureToken"]),
                ],
            )

            problems = pack_export.check_policy(root)

        self.assertEqual(2, sum("is repeated, here or in" in p for p in problems), problems)

    def test_setting_slots_reject_malformed_entries(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"items": []})
            _write_policy(root)
            _write_setting_slots(
                root,
                [
                    _setting_slot(),
                    _setting_slot(terms=["Other"]),
                    _setting_slot(slot="Bad Id", terms=["A"]),
                    _setting_slot(slot="bad-kind", kind="pantheon", terms=["B"]),
                    _setting_slot(slot="no-fallback", fallback=" ", terms=["C"]),
                    _setting_slot(slot="no-source", sources=[], terms=["D"]),
                    _setting_slot(slot="named-fallback", fallback="the SlotFixtureToken order", terms=["E"]),
                    _setting_slot(slot="reservedfixturetoken-order", terms=["F"]),
                    {**_setting_slot(slot="extra-member", terms=["G"]), "lore": "text"},
                ],
            )

            problems = pack_export.check_policy(root)

        for expected in (
            "the slot 'fixture-order' is repeated",
            "'slot' must be a lowercase hyphenated id",
            "'kind' must be one of",
            "'fallback' must be a non-empty phrase",
            "'sources' must be a non-empty list",
            "slot 'named-fallback': its id or fallback uses the reserved term 'SlotFixtureToken'",
            "slot 'reservedfixturetoken-order': its id or fallback uses the reserved term 'ReservedFixtureToken'",
            "unknown member 'lore'",
        ):
            self.assertTrue(any(expected in p for p in problems), (expected, problems))

    def test_slot_placeholders_must_name_a_declared_alias_and_slot(self) -> None:
        slot = {"id": "fixture-order", "kind": "organization", "presentation": {"name": "a fixture order"}}
        item = {
            "id": "slot-item",
            "presentation": {
                "name": "Blade of {{slot:order}}",
                "slots": {"order": {"id": "fixture-order"}, "unused": {"id": "fixture-order"}, "gone": {"id": "no-slot"}},
                "description": "Made by {{slot:order.plural}}, {{slot:order.color}}, {{slot:other}}, {{slot:gone}}.",
            },
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"items": [item], "settingSlots": [slot]})
            packs, problems = pack_export.collect(root)

        joined = "\n".join(problems)
        self.assertNotIn("'{{slot:order}}'", joined)
        self.assertNotIn("'{{slot:order.plural}}'", joined)
        self.assertIn("'{{slot:order.color}}' names an unknown form", joined)
        self.assertIn("'{{slot:other}}' names a slot alias the entry does not declare", joined)
        self.assertIn("the slot alias 'unused' is declared and never used", joined)
        self.assertIn("'test-pack/no-slot' is not a setting slot", joined)
        entry = next(e for e in packs[0].presentation if e["id"] == "slot-item")
        self.assertEqual({"id": "fixture-order"}, entry["slots"]["order"])

    def test_a_name_carries_no_other_placeholder_and_forms_belong_to_a_slot(self) -> None:
        item = {
            "id": "slot-item",
            "presentation": {"name": "Blade {{level|1}}", "forms": {"plural": "blades"}},
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"items": [item]})
            _packs, problems = pack_export.collect(root)

        joined = "\n".join(problems)
        self.assertIn("a name may carry only {{slot:<alias>}} placeholders", joined)
        self.assertIn("only a setting slot's presentation may carry 'forms'", joined)

    def test_an_orc_pack_declares_only_listed_slots_with_their_fallback(self) -> None:
        slots = [
            {"id": "fixture-order", "kind": "region", "presentation": {"name": "another phrase"}},
            {"id": "unlisted-order", "kind": "organization", "presentation": {"name": "an unlisted order"}},
        ]

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack_directory = _write_pack(root, {"settingSlots": slots})
            _write_policy(root)
            _make_orc(pack_directory)
            _write_setting_slots(root, [_setting_slot()])

            problems = pack_export.check_policy(root)

        joined = "\n".join(problems)
        self.assertIn("setting slot 'unlisted-order' is not listed in", joined)
        self.assertIn("setting slot 'fixture-order': its kind differs from the 'organization'", joined)
        self.assertIn("its presentation name must be the fallback", joined)

    def test_a_feat_must_state_its_level(self) -> None:
        def feat(name: str, **members: object) -> dict:
            return {"id": name, **members, "presentation": {"name": "Test Feat"}}

        refused = [
            feat("feat-without-level"),
            feat("feat-level-null", level=None),
            feat("feat-level-zero", level=0),
            feat("feat-level-too-high", level=21),
            feat("feat-level-text", level="1"),
            feat("feat-level-boolean", level=True),
        ]
        accepted = [feat("feat-level-one", level=1), feat("feat-level-twenty", level=20)]

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"feats": refused + accepted})
            _write_policy(root)

            problems = [
                problem for problem in pack_export.check_policy(root) if "printed 'level'" in problem
            ]

        self.assertEqual(len(problems), len(refused))

        for entry in refused:
            self.assertTrue(any(f"feat '{entry['id']}'" in problem for problem in problems))

    def test_expected_counts_are_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack_directory = _write_pack(
                root,
                {
                    "items": [
                        {
                            "id": "test-item",
                            "presentation": {"name": "Test Item"},
                        }
                    ]
                },
            )
            _write_policy(root)
            provenance_path = pack_directory / "provenance.yaml"
            provenance = yaml.safe_load(provenance_path.read_text(encoding="utf-8"))
            provenance["expectedCounts"]["items"] = 2
            provenance_path.write_text(
                yaml.safe_dump(provenance, sort_keys=False), encoding="utf-8"
            )

            problems = pack_export.check_policy(root)

        self.assertTrue(
            any(
                "expectedCounts.items is 2, but 1 definitions were found"
                in problem
                for problem in problems
            )
        )

    def test_description_is_exported_to_the_presentation_index_only(self) -> None:
        definition = {
            "id": "test-item",
            "presentation": {
                "name": "Test Item",
                "description": "**Test Heading** Synthetic text.\n\nA second paragraph.",
            },
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"items": [definition]})
            files = pack_export.build_export(root)

        exported = json.loads(files["export/packs/test-pack.json"])
        self.assertNotIn("description", json.dumps(exported["definitions"]))
        index = json.loads(files["export/indexes/presentation.json"])
        self.assertEqual(index["schemaVersion"], pack_export.PRESENTATION_INDEX_VERSION)
        self.assertEqual(
            index["entries"][0]["description"], definition["presentation"]["description"]
        )

    def test_description_must_be_text(self) -> None:
        definition = {
            "id": "test-item",
            "presentation": {"name": "Test Item", "description": ["not", "text"]},
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"items": [definition]})
            _packs, problems = pack_export.collect(root)

        self.assertTrue(any("description" in problem for problem in problems))

    def test_reserved_material_scan_reads_descriptions(self) -> None:
        definition = {
            "id": "test-item",
            "presentation": {
                "name": "Test Item",
                "description": "Synthetic text naming ReservedFixtureToken.",
            },
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack_directory = _write_pack(root, {"items": [definition]})
            _write_policy(root)
            provenance_path = pack_directory / "provenance.yaml"
            provenance = yaml.safe_load(provenance_path.read_text(encoding="utf-8"))
            provenance.update(
                {
                    "role": "orc",
                    "pagesReviewed": ["PDF pp. 1-2"],
                    "categoriesExcluded": ["Reserved Material"],
                    "allowedDefinitionKinds": ["items"],
                }
            )
            provenance_path.write_text(
                yaml.safe_dump(provenance, sort_keys=False), encoding="utf-8"
            )

            problems = pack_export.check_policy(root)

        self.assertTrue(
            any(
                "export/indexes/presentation.json: test-pack/test-item/description"
                in problem
                for problem in problems
            )
        )

    def test_placeholders_must_name_a_definition_member(self) -> None:
        definition = {
            "id": "test-spell",
            "effects": [{"kind": "damage", "damage": {"count": 1, "sides": 4}}],
            "presentation": {
                "name": "Test Spell",
                "description": (
                    "Deals {{effects.0.damage|1d4}}, then {{effects.3.damage|1d4}},"
                    " {{effects.0.damage|}}, and {{stray."
                ),
            },
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"spells": [definition]})
            _packs, problems = pack_export.collect(root)

        joined = "\n".join(problems)
        self.assertNotIn("'{{effects.0.damage|1d4}}'", joined)
        self.assertIn("names 'effects.3.damage'", joined)
        self.assertIn("needs the printed value", joined)
        self.assertIn("not a {{path|printed}} placeholder", joined)

    def test_spell_placeholders_must_be_in_the_projection_vocabulary(self) -> None:
        damage = {"kind": "damage", "damage": {"count": 1, "sides": 4}}
        definition = {
            "id": "test-spell",
            "effects": [damage],
            "heightening": [{"rank": 2, "cumulative": True, "effects": [damage]}],
            "presentation": {
                "name": "Test Spell",
                "description": "Deals {{effects.0.damage|1d4}} or {{heightening.0.effects.0.damage|1d4}}.",
            },
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"spells": [definition]})
            _packs, problems = pack_export.collect(root)

        joined = "\n".join(problems)
        self.assertNotIn("'{{effects.0.damage|1d4}}'", joined)
        self.assertIn("names 'heightening.0.effects.0.damage', which the engine's spell projection", joined)

    def test_spell_placeholders_reach_outcomes_branches_and_variants(self) -> None:
        damage = {"kind": "damage", "damage": {"count": 1, "sides": 4}}
        heal = {"kind": "heal", "amount": 8}
        branch = {"kind": "when", "when": {"kind": "living"}, "effects": [heal], "otherwise": [damage]}
        definition = {
            "id": "test-spell",
            "cast": {"variants": [{"actions": 1, "effects": [branch]}]},
            "outcomes": {"failure": [damage]},
            "presentation": {
                "name": "Test Spell",
                "description": (
                    "Heals {{cast.variants.0.effects.0.effects.0.amount|8}} or deals "
                    "{{cast.variants.0.effects.0.otherwise.0.damage|1d4}}, and {{outcomes.failure.0.damage|1d4}}; "
                    "not {{outcomes.failure.1.damage|1d4}}, {{cast.variants.0.target.kind|creature}}, "
                    "or {{outcomes.partial.0.damage|1d4}}."
                ),
            },
        }

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"spells": [definition]})
            _packs, problems = pack_export.collect(root)

        joined = "\n".join(problems)
        self.assertNotIn("cast.variants.0.effects.0.effects.0.amount", joined)
        self.assertNotIn("cast.variants.0.effects.0.otherwise.0.damage", joined)
        self.assertNotIn("'outcomes.failure.0.damage'", joined)
        self.assertIn("names 'outcomes.failure.1.damage', which the definition does not have", joined)
        self.assertIn("names 'cast.variants.0.target.kind', which the engine's spell projection", joined)
        self.assertIn("names 'outcomes.partial.0.damage', which the engine's spell projection", joined)

    def test_vocabulary_tokens_may_share_a_definition_id(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(
                root,
                {
                    "ancestries": [{"id": "test-shared", "presentation": {"name": "Test A"}}],
                    "creatureTraits": [{"id": "test-shared", "presentation": {"name": "Test T"}}],
                },
            )
            files = pack_export.build_export(root)

        exported = json.loads(files["export/packs/test-pack.json"])
        self.assertEqual(exported["definitions"]["creatureTraits"], ["test-shared"])
        entries = json.loads(files["export/indexes/presentation.json"])["entries"]
        self.assertEqual(
            sorted((entry["kind"], entry["id"]) for entry in entries),
            [("ancestries", "test-shared"), ("creatureTraits", "test-shared")],
        )

    def test_vocabulary_token_repeated_across_trait_and_type_is_rejected(self) -> None:
        token = {"id": "test-token", "presentation": {"name": "Test Token"}}

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"creatureTraits": [token], "creatureTypes": [token]})

            with self.assertRaisesRegex(
                pack_export.PackError, "vocabulary token 'test-token' is declared more"
            ):
                pack_export.build_export(root)

    def test_vocabulary_token_rejects_definition_members(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"creatureTypes": [{
                "id": "test-type",
                "level": 1,
                "presentation": {"name": "Test Type"},
            }]})

            with self.assertRaisesRegex(pack_export.PackError, "unknown member 'level'"):
                pack_export.build_export(root)

    def test_identification_is_exported_as_a_table_keyed_by_trait(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {
                "creatureTypes": [{
                    "id": "test-type",
                    "identification": {"skills": ["arcana", "nature"]},
                    "presentation": {"name": "Test Type"},
                }],
                "creatureTraits": [
                    {
                        "id": "test-scarce",
                        "identification": {"difficulty": "veryHard"},
                        "presentation": {"name": "Test Scarce"},
                    },
                    {"id": "test-plain", "presentation": {"name": "Test Plain"}},
                ],
            })
            exported = json.loads(
                pack_export.build_export(root)["export/packs/test-pack.json"]
            )

        self.assertEqual(
            exported["definitions"]["creatureTraits"], ["test-plain", "test-scarce"]
        )
        self.assertEqual(exported["definitions"]["creatureTypes"], ["test-type"])
        self.assertEqual(
            exported["definitions"]["creatureIdentification"],
            [
                {"trait": "test-scarce", "difficulty": "veryHard"},
                {"trait": "test-type", "skills": ["arcana", "nature"]},
            ],
        )

    def test_a_pack_with_no_identification_exports_no_table(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_pack(root, {"creatureTypes": [{
                "id": "test-type",
                "presentation": {"name": "Test Type"},
            }]})
            exported = json.loads(
                pack_export.build_export(root)["export/packs/test-pack.json"]
            )

        self.assertNotIn("creatureIdentification", exported["definitions"])

    def test_identification_rejects_what_the_engine_refuses(self) -> None:
        cases = {
            "must be a mapping": {},
            "unknown member 'lore'": {"skills": ["arcana"], "lore": "test"},
            "'skills' must be": {"skills": ["lore"]},
            "'skills' must be a": {"skills": ["arcana", "arcana"]},
            "'difficulty' must be": {"difficulty": "easy"},
        }

        for message, identification in cases.items():
            with self.subTest(message=message), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                _write_pack(root, {"creatureTypes": [{
                    "id": "test-type",
                    "identification": identification,
                    "presentation": {"name": "Test Type"},
                }]})

                with self.assertRaisesRegex(pack_export.PackError, message):
                    pack_export.build_export(root)

    def test_policy_admits_every_engine_kind_except_deities(self) -> None:
        policy = pack_export.load_policy(pack_export.repository_root())
        self.assertEqual(
            set(policy["allowedDefinitionKinds"]), EXPECTED_KINDS - {"deities"}
        )

    def test_dependency_must_resolve_to_an_orc_pack_in_the_repository(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack_directory = _write_pack(root, {"items": []})
            _write_policy(root)
            pack_path = pack_directory / "pack.yaml"
            pack = yaml.safe_load(pack_path.read_text(encoding="utf-8"))
            pack["dependencies"] = [
                {"packId": "external-pack", "packVersions": ["1.0"]}
            ]
            pack_path.write_text(yaml.safe_dump(pack, sort_keys=False), encoding="utf-8")
            provenance_path = pack_directory / "provenance.yaml"
            provenance = yaml.safe_load(provenance_path.read_text(encoding="utf-8"))
            provenance.update(
                {
                    "role": "orc",
                    "pagesReviewed": ["PDF p. 1"],
                    "categoriesExcluded": ["Reserved Material"],
                }
            )
            provenance_path.write_text(
                yaml.safe_dump(provenance, sort_keys=False), encoding="utf-8"
            )

            problems = pack_export.check_policy(root)

        self.assertTrue(
            any(
                "dependency 'external-pack' is not an ORC pack in this repository"
                in problem
                for problem in problems
            )
        )


def _write_release_root(root: Path, pack_version: str = "draft-1") -> None:
    """A fixture and one ORC pack, with the files a release copies."""
    _write_pack(root, {"items": [{"id": "test-item", "presentation": {"name": "Test Item"}}]})
    directory = _write_pack(
        root,
        {"items": [{"id": "other-item", "presentation": {"name": "Other Item"}}]},
        pack_id="orc-fixture",
    )
    pack_path = directory / "pack.yaml"
    pack = yaml.safe_load(pack_path.read_text(encoding="utf-8"))
    pack["packVersion"] = pack_version
    pack_path.write_text(yaml.safe_dump(pack, sort_keys=False), encoding="utf-8")
    _make_orc(directory)
    _write_policy(root)
    (root / "LICENSE").write_text("Fixture license.\n", encoding="utf-8")
    (root / "NOTICE.md").write_text("Fixture notice.\n", encoding="utf-8")


class ReleaseTests(unittest.TestCase):
    def test_release_holds_orc_packs_index_notices_and_checksums(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_release_root(root)
            export = pack_export.build_export(root)
            assets = pack_export.build_release(root, "draft-1.3")

            self.assertEqual(
                sorted(assets),
                ["LICENSE", "NOTICE.md", "SHA256SUMS", "orc-fixture.json", "presentation.json"],
            )
            self.assertEqual(assets["orc-fixture.json"], export["export/packs/orc-fixture.json"])
            self.assertEqual(
                assets["presentation.json"], export["export/indexes/presentation.json"]
            )
            self.assertEqual(assets["NOTICE.md"], b"Fixture notice.\n")
            lines = assets["SHA256SUMS"].decode("utf-8").splitlines()
            self.assertEqual(
                [line.split("  ", 1)[1] for line in lines],
                ["LICENSE", "NOTICE.md", "orc-fixture.json", "presentation.json"],
            )

            for line in lines:
                digest, name = line.split("  ", 1)
                self.assertEqual(digest, hashlib.sha256(assets[name]).hexdigest())

    def test_release_refuses_a_tag_that_does_not_name_the_pack_version(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_release_root(root)

            for tag in ("draft-2.1", "draft-1", "draft-1.0", "draft-1.x"):
                with self.assertRaisesRegex(pack_export.PackError, "release tag"):
                    pack_export.build_release(root, tag)

            self.assertIn("orc-fixture.json", pack_export.build_release(root))

    def test_release_is_written_only_into_an_empty_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _write_release_root(root)
            output = root / "dist"
            written = pack_export.write_release(root, output, "draft-1.1")

            self.assertEqual(sorted(written), sorted(path.name for path in output.iterdir()))
            with self.assertRaisesRegex(pack_export.PackError, "empty or absent"):
                pack_export.write_release(root, output, "draft-1.1")


if __name__ == "__main__":
    unittest.main()
