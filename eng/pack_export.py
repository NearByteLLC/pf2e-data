"""Load authored YAML packs and build the engine's JSON export.

It writes packs in the FourDegrees content schema. It validates definition-level member names, provenance,
and content policy, then preserves nested values for the engine to validate when it loads the export.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from yaml.nodes import MappingNode, ScalarNode, SequenceNode

PACK_FILE = "pack.yaml"
PROVENANCE_FILE = "provenance.yaml"

ENVELOPE_FIELDS = (
    "schemaVersion",
    "ruleset",
    "packId",
    "packVersion",
    "license",
    "dependencies",
)

COMPANION_PACK_FIELDS = ("source",)
PROVENANCE_FIELDS = (
    "role",
    "source",
    "pagesReviewed",
    "categoriesExcluded",
    "allowedDefinitionKinds",
    "expectedCounts",
)

# Definition-level member names follow the content schema at the version pinned in eng/policy.json. Nested
# members are passed through unchanged and validated when the engine loads the export.
ITEM_FIELDS = (
    "id",
    "category",
    "level",
    "price",
    "bulk",
    "carriedBulk",
    "container",
    "toolkit",
    "bundle",
    "comesWith",
    "formulas",
    "formulaOf",
    "usage",
    "freeHandTrait",
    "traits",
    "labels",
    "weapon",
    "unarmedRunes",
    "armor",
    "shield",
    "ammunition",
    "rune",
    "material",
    "activations",
    "ruleExceptions",
    "companionUse",
    "light",
    "spellItem",
    "staff",
    "durability",
    "undeclaredActivations",
    "affixesTo",
    "access",
)

ACTOR_FIELDS = (
    "id",
    "joins",
    "level",
    "levelFrom",
    "minimumOwnerLevel",
    "attributes",
    "training",
    "speedFeet",
    "speeds",
    "size",
    "bodyShape",
    "longAxis",
    "spaceFeet",
    "maximumHitPoints",
    "hitPoints",
    "reachFeet",
    "hands",
    "strikes",
    "resistances",
    "weaknesses",
    "immunities",
    "materialResistances",
    "materialWeaknesses",
    "startingItems",
    "minion",
    "created",
    "traits",
    "living",
    "voidHealing",
    "zeroHitPoints",
    "ruleExceptions",
    "initiative",
    "forms",
    "advancement",
    "specificFamiliar",
    "support",
    "mountAbility",
    "senses",
    "access",
    "statistics",
    "grants",
    "spellcasting",
    "languages",
    "speaks",
    "telepathy",
    "fastHealing",
    "regeneration",
    "partner",
)

# The members every option kind shares, in the engine's order.
OPTION_FIELDS = (
    "id",
    "access",
    "accessGrants",
    "dailyChoices",
    "level",
    "traits",
    "creatureTraits",
    "removedCreatureTraits",
    "living",
    "voidHealing",
    "zeroHitPoints",
    "prerequisites",
    "choices",
    "grants",
    "trigger",
    "requirements",
    "effects",
    "auraEffects",
    "forms",
)

# The members every option kind except familiar abilities appends after its kind facts.
OPTION_TRAILING_FIELDS = (
    "ruleExceptions",
    "duration",
    "upkeep",
    "exclusiveGroup",
    "exclusiveGroupScope",
    "endsWhen",
    "turnChange",
    "additionalFamiliarAbilities",
    "additionalCantrips",
    "preparedRestoreFocus",
    "innateFamiliarAbilities",
    "unlocksAdvancements",
    "uncommandedUses",
    "innateSpells",
    "additionalFeats",
    "formulas",
    "proficiencyIncreases",
    "strikes",
)

# heritages, feats, and features share one engine table; only a feat may declare limits. Each may declare a
# spellcasting source of its own or extend another option's. A feat or feature may be carried by the character's
# partner (`bearer`, with `changes`) or change what the two share (`partnerSpells`, `pairRanks`).
GENERIC_OPTION_FIELDS = (
    *OPTION_FIELDS,
    "bearer",
    "changes",
    "partnerSpells",
    "pairRanks",
    "category",
    "frequency",
    "repeatable",
    *OPTION_TRAILING_FIELDS,
    "spellcasting",
)

# Kinds exported as arrays of opaque token strings rather than definition objects. Each token is authored
# as its own file so it can carry a presentation entry.
VOCABULARY_KINDS = ("creatureTraits", "creatureTypes")
# A token may carry `identification`: the skills that identify a creature with the trait and the difficulty the
# trait adds to the check. It is authored on the token's own file and exported as the engine's
# `creatureIdentification` table, which is keyed by trait and is not a directory of its own.
VOCABULARY_FIELDS = ("id", "identification")
IDENTIFICATION_KIND = "creatureIdentification"
IDENTIFICATION_FIELDS = ("skills", "difficulty")
IDENTIFICATION_SKILLS = (
    "acrobatics",
    "arcana",
    "athletics",
    "crafting",
    "deception",
    "diplomacy",
    "intimidation",
    "medicine",
    "nature",
    "occultism",
    "performance",
    "religion",
    "society",
    "stealth",
    "survival",
    "thievery",
)
IDENTIFICATION_DIFFICULTIES = ("hard", "veryHard", "incrediblyHard")

DEFINITION_FIELDS = {
    "items": ITEM_FIELDS,
    "actors": ACTOR_FIELDS,
    "actions": (
        "id",
        "cost",
        "traits",
        "trigger",
        "requirements",
        "upkeep",
        "target",
        "destroys",
        "effects",
        "forms",
        "rangeFeet",
        "frequency",
        "ruleExceptions",
        "allowInEncounter",
        "familiarAllowed",
        "check",
        "outcomes",
        "maneuver",
        "duration",
        "exclusiveGroup",
        "exclusiveGroupScope",
        "endsWhen",
        "endsTurn",
        "turnChange",
        "requiresHands",
        "disrupts",
        "appliesToTriggeringAttack",
        "fallCatch",
        "subordinateActions",
        "spellshape",
        "dismissible",
        "sustain",
        "displayOnly",
        "standalone",
        "parameters",
        "recovery",
        "withholds",
        "afterSteps",
        "area",
        "inscribes",
        "invokes",
    ),
    "ancestries": (
        *OPTION_FIELDS,
        "hitPoints",
        "size",
        "speedFeet",
        "boosts",
        "flaws",
        "languages",
        "senses",
        *OPTION_TRAILING_FIELDS,
        "spellcasting",
    ),
    "heritages": GENERIC_OPTION_FIELDS,
    "backgrounds": (
        *OPTION_FIELDS,
        "boosts",
        "flaws",
        "skills",
        "lore",
        *OPTION_TRAILING_FIELDS,
    ),
    "classes": (
        *OPTION_FIELDS,
        "hitPoints",
        "keyAttribute",
        "featTrait",
        "proficiencies",
        "featureRows",
        "featSlots",
        "attributeBoosts",
        "skillIncreases",
        "apprentice",
        "spellcasting",
        "classOptions",
        *OPTION_TRAILING_FIELDS,
    ),
    "archetypes": (*OPTION_FIELDS, "dedication", "featList", "additionalFeatList", "skillSubstitute", *OPTION_TRAILING_FIELDS),
    "classOptions": (*OPTION_FIELDS, "class", "choice", "keyAttribute", "domains", "spellcasting", *OPTION_TRAILING_FIELDS),
    "feats": (*GENERIC_OPTION_FIELDS, "limits"),
    # A feature may carry an aura; one an actor template grants may also bind parameters, and one a build reaches declares none.
    "features": (*GENERIC_OPTION_FIELDS, "joins", "parameters", "aura", "inscription"),
    "familiarAbilities": (
        "id",
        "level",
        "traits",
        "creatureTraits",
        "removedCreatureTraits",
        "living",
        "voidHealing",
        "zeroHitPoints",
        "prerequisites",
        "requirements",
        "effects",
        "ruleExceptions",
        "parameter",
        "requiresAbilities",
        "minimumLevel",
        "changesCreatureTrait",
        "scope",
        "activity",
        "spellDelivery",
        "minimumSpellRank",
        "requiresCantrips",
        "requiresFocusPool",
        "requiresInnateSpells",
        "requiresCreatureTraits",
        "narrative",
        "repeatable",
    ),
    "deities": (
        "id",
        "domains",
        "divineFont",
        "sanctification",
        "divineSkill",
        "favoredWeapon",
        "spells",
        "traits",
    ),
    "domains": ("id", "initialSpell", "advancedSpell", "classOptions"),
    "languages": ("id", "labels", "access"),
    "traditions": ("id", "skill"),
    "spells": (
        "id",
        "joins",
        "rank",
        "cantrip",
        "focus",
        "traditions",
        "traits",
        "access",
        "components",
        "cast",
        "rangeFeet",
        "origin",
        "target",
        "area",
        "destroysInArea",
        "duration",
        "defense",
        "effects",
        "forms",
        "outcomes",
        "heightening",
        "ruleExceptions",
        "dismissible",
        "parameters",
        "repetitions",
        "concurrent",
        "sustain",
    ),
    "rituals": (
        "id",
        "rank",
        "castTimeMinutes",
        "cost",
        "primaryCaster",
        "secondaryCasters",
        "secondaryChecks",
        "checks",
        "effects",
        "outcomes",
        "dc",
        "secondaryDc",
        "rangeFeet",
        "area",
        "target",
        "targetRequirements",
        "duration",
        "mythic",
        "heightening",
        "traits",
        "targetLevelLimit",
        "subjectLevel",
    ),
    "spellLists": ("id", "tradition", "rows", "access"),
    "conditions": (
        "id",
        "valued",
        "grants",
        "overrides",
        "turnChange",
        "actionLoss",
        "effects",
        "ruleExceptions",
        "maxHitPointChange",
        "conditionalFlatCheck",
        "rest",
        "role",
        "level",
    ),
    "afflictions": ("id", "level", "traits", "save", "dc", "onset", "maximumDuration", "virulent", "stages"),
    "manifestations": (
        "id",
        "kind",
        "geometry",
        "squares",
        "statistics",
        "defenses",
        "blocksLineOfEffect",
        "blocksMovement",
        "blocksSight",
        "darkness",
        "obscures",
        "conceals",
        "concealsCanHide",
        "light",
        "cover",
        "allowsTakeCover",
        "requiresOpenSpace",
        "interaction",
        "duration",
        "area",
        "effectArea",
        "movementCost",
        "entryCheck",
        "zoneTriggers",
        "effectsEndOnLeaving",
        "movementChecks",
        "material",
        "surface",
        "passage",
        "hazardous",
        "aura",
        "onDestroyed",
        "trigger",
        "triggers",
        "actionType",
        "program",
        "save",
        "check",
        "attack",
        "targets",
        "targetFilter",
        "disable",
        "consumed",
        "parts",
        "effectAreas",
        "effectOrigin",
        "objectDamage",
        "level",
        "traits",
        "stealth",
        "detectionProficiency",
        "detectMagic",
        "initiativeModifier",
        "counteractRank",
        "counteractDc",
        "repairable",
        "oncePerRound",
        "immunityRounds",
        "reset",
        "detection",
        "routine",
        "routineActions",
        "visibility",
        "visibilityCause",
        "atmosphere",
        "schedule",
    ),
    "creatureTraits": VOCABULARY_FIELDS,
    "creatureTypes": VOCABULARY_FIELDS,
    # A material may declare labels (its rarity is read from them) and, on each grade, what an object, a weapon, armor and
    # each kind of shield made of it are (ADR 0376); the engine validates the grade members.
    "specialMaterials": ("id", "appliesTo", "labels", "immunity", "treatedAs", "grades"),
    # A setting slot stands for a place or group of a game's setting. It carries no rules; its presentation name
    # is the generic fallback phrase a host shows when no game binds the slot.
    "settingSlots": ("id", "kind"),
}

COMPANION_ENTITY_FIELD = "presentation"
PRESENTATION_FIELDS = ("name", "slug", "icon", "description", "slots", "forms")
OPTIONAL_PRESENTATION_FIELDS = ("slug", "icon", "description")
# 1.2 adds the optional description: the text printed inside a definition's stat block. 1.3 adds setting slots:
# an entry's `slots` map of aliases, the `{{slot:<alias>}}` placeholder, and a slot entry's fallback `forms`.
PRESENTATION_INDEX_VERSION = "1.3"
SLOT_FORMS = ("adjective", "demonym", "plural")
SLOT_ALIAS = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
SLOT_MARK = re.compile(r"\{\{slot:([^{}]*)\}\}")
LICENSE_FIELDS = ("identifier", "attribution", "url")
DEPENDENCY_FIELDS = ("packId", "packVersions")

IDENTIFIER = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

POLICY_FILE = "eng/policy.json"
ALLOWLIST_FILE = "eng/license-allowlist.txt"
RESERVED_TERMS_FILE = "eng/reserved-terms.txt"
SETTING_TERMS_FILE = "eng/setting-terms.yaml"
SETTING_SLOT_KINDS = frozenset(
    {"organization", "region", "settlement", "plane", "language", "people", "deity", "other"}
)
SETTING_SLOT_FIELDS = frozenset({"slot", "kind", "fallback", "terms", "unscannedTerms", "sources"})


class PackError(Exception):
    """The authored content cannot be exported."""


@dataclass
class Pack:
    directory: Path
    envelope: dict[str, Any]
    definitions: dict[str, list[dict[str, Any]]]
    presentation: list[dict[str, Any]]
    source: str | None
    provenance: dict[str, Any]

    @property
    def pack_id(self) -> str:
        return self.envelope["packId"]


def repository_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _load_yaml(path: Path, problems: list[str]) -> Any | None:
    try:
        text = path.read_text(encoding="utf-8")
        value = yaml.safe_load(text)
    except OSError as error:
        problems.append(f"{path}: {error}")
        return None
    except yaml.YAMLError as error:
        problems.append(f"{path}: not valid YAML: {error}")
        return None

    if not isinstance(value, dict):
        problems.append(f"{path}: the document must be a YAML mapping.")
        return None

    return value


def _require_text(
    mapping: dict[str, Any], field: str, path: Path, problems: list[str]
) -> str | None:
    value = mapping.get(field)

    if not isinstance(value, str) or not value.strip():
        problems.append(f"{path}: '{field}' must be a non-blank string.")
        return None

    return value


def _reject_unknown(
    mapping: dict[str, Any], allowed: set[str], path: Path, problems: list[str]
) -> None:
    for key in mapping:
        if key not in allowed:
            problems.append(f"{path}: unknown member '{key}'.")


def _identifier(value: Any, path: Path, field: str, problems: list[str]) -> str | None:
    if not isinstance(value, str) or not value.strip():
        problems.append(f"{path}: '{field}' must be a non-blank string.")
        return None

    if len(value) < 2 or not IDENTIFIER.fullmatch(value):
        problems.append(
            f"{path}: '{field}' value '{value}' must contain at least two lowercase "
            "alphanumeric characters, with only internal hyphens."
        )
        return None

    return value


def _load_provenance(directory: Path, problems: list[str]) -> dict[str, Any]:
    path = directory / PROVENANCE_FILE

    if not path.is_file():
        problems.append(f"{path}: missing {PROVENANCE_FILE}.")
        return {}

    data = _load_yaml(path, problems)

    if data is None:
        return {}

    _reject_unknown(data, set(PROVENANCE_FIELDS), path, problems)
    return data


def load_pack(directory: Path, problems: list[str]) -> Pack | None:
    pack_file = directory / PACK_FILE

    if not pack_file.is_file():
        problems.append(f"{directory}: missing {PACK_FILE}.")
        return None

    data = _load_yaml(pack_file, problems)

    if data is None:
        return None

    _reject_unknown(
        data, set(ENVELOPE_FIELDS) | set(COMPANION_PACK_FIELDS), pack_file, problems
    )

    for field in ("schemaVersion", "ruleset", "packVersion", "source"):
        _require_text(data, field, pack_file, problems)

    pack_id = _identifier(data.get("packId"), pack_file, "packId", problems)

    if pack_id is not None and pack_id != directory.name:
        problems.append(
            f"{pack_file}: pack id '{pack_id}' must match the directory name "
            f"'{directory.name}'."
        )

    provenance = _load_provenance(directory, problems)
    license_value = data.get("license")

    if not isinstance(license_value, dict):
        problems.append(f"{pack_file}: 'license' must be a mapping.")
        license_value = {}

    _reject_unknown(license_value, set(LICENSE_FIELDS), pack_file, problems)
    _require_text(license_value, "identifier", pack_file, problems)

    attribution = license_value.get("attribution")

    if not isinstance(attribution, list) or not attribution:
        problems.append(f"{pack_file}: license attribution must be a non-empty list.")

    else:
        for index, entry in enumerate(attribution):
            if not isinstance(entry, str) or not entry.strip():
                problems.append(
                    f"{pack_file}: license attribution entry {index} must be a "
                    "non-blank string."
                )

    if "url" in license_value:
        _require_text(license_value, "url", pack_file, problems)

    dependencies_value = data.get("dependencies", [])

    if not isinstance(dependencies_value, list):
        problems.append(f"{pack_file}: 'dependencies' must be a list.")
        dependencies_value = []

    dependencies: list[dict[str, Any]] = []
    seen_dependencies: set[str] = set()

    for index, entry in enumerate(dependencies_value):
        location = f"{pack_file}: dependency {index}"

        if not isinstance(entry, dict):
            problems.append(f"{location} must be a mapping.")
            continue

        _reject_unknown(entry, set(DEPENDENCY_FIELDS), pack_file, problems)
        dependency_id = _identifier(entry.get("packId"), pack_file, "packId", problems)
        versions = entry.get("packVersions")

        if not isinstance(versions, list) or not versions:
            problems.append(f"{location}: 'packVersions' must be a non-empty list.")
            continue

        for version_index, version in enumerate(versions):
            if not isinstance(version, str) or not version.strip():
                problems.append(
                    f"{location}: accepted version {version_index} must be a non-blank "
                    "string."
                )

        if dependency_id is not None:
            if dependency_id in seen_dependencies:
                problems.append(f"{location}: dependency '{dependency_id}' is repeated.")
            seen_dependencies.add(dependency_id)

            dependencies.append(
                {"packId": dependency_id, "packVersions": list(versions)}
            )

    try:
        pack_entries = list(directory.iterdir())
    except OSError as error:
        problems.append(f"{directory}: {error}")
        pack_entries = []

    for path in pack_entries:
        if path.is_dir() and path.name not in DEFINITION_FIELDS:
            problems.append(f"{path}: unknown definition kind directory.")

    definitions: dict[str, list[dict[str, Any]]] = {}
    presentation: list[dict[str, Any]] = []

    for kind, allowed_fields in DEFINITION_FIELDS.items():
        entities, kind_presentation = _load_entities(
            directory / kind, kind, allowed_fields, pack_id, problems
        )

        if entities:
            definitions[kind] = entities
        presentation.extend(kind_presentation)

    # Definition ids are unique across definition kinds, as the engine requires. Vocabulary tokens are not
    # definitions: a creature type is also a creature trait, so tokens are unique across both vocabulary
    # kinds but may share a spelling with a definition id (an ancestry and its trait, for example).
    ids: set[str] = set()
    tokens: set[str] = set()

    for kind, entities in definitions.items():
        seen = tokens if kind in VOCABULARY_KINDS else ids
        noun = "vocabulary token" if kind in VOCABULARY_KINDS else "definition id"

        for definition in entities:
            definition_id = definition.get("id")

            if isinstance(definition_id, str):
                if definition_id in seen:
                    problems.append(
                        f"{directory}: {noun} '{definition_id}' is declared "
                        f"more than once in pack '{pack_id}'."
                    )
                seen.add(definition_id)

    exported_definitions: dict[str, list[Any]] = {
        kind: (
            [entity["id"] for entity in entities]
            if kind in VOCABULARY_KINDS
            else entities
        )
        for kind, entities in definitions.items()
    }
    identification = _identification_table(directory, definitions, problems)

    if identification:
        exported_definitions[IDENTIFICATION_KIND] = identification

    envelope = {
        "schemaVersion": data.get("schemaVersion"),
        "ruleset": data.get("ruleset"),
        "packId": pack_id,
        "packVersion": data.get("packVersion"),
        "license": {
            "identifier": license_value.get("identifier"),
            "attribution": list(attribution) if isinstance(attribution, list) else [],
        },
        "dependencies": dependencies,
        "definitions": exported_definitions,
    }

    if "url" in license_value:
        envelope["license"]["url"] = license_value.get("url")

    return Pack(
        directory=directory,
        envelope=envelope,
        definitions=definitions,
        presentation=presentation,
        source=data.get("source") if isinstance(data.get("source"), str) else None,
        provenance=provenance,
    )


def _identification_table(
    directory: Path,
    definitions: dict[str, list[dict[str, Any]]],
    problems: list[str],
) -> list[dict[str, Any]]:
    """Collects the `identification` members of the vocabulary tokens into the engine's table, in kind then file
    order. An entry names its token as `trait` and carries `skills`, `difficulty`, or both."""
    table: list[dict[str, Any]] = []

    for kind in VOCABULARY_KINDS:
        for entity in definitions.get(kind, []):
            if "identification" not in entity:
                continue

            token = entity.get("id")
            where = f"{directory / kind}: '{token}' identification"
            value = entity["identification"]

            if not isinstance(value, dict) or not value:
                problems.append(f"{where} must be a mapping with 'skills', 'difficulty', or both.")
                continue

            for key in value:
                if key not in IDENTIFICATION_FIELDS:
                    problems.append(f"{where} has unknown member '{key}'.")

            entry: dict[str, Any] = {"trait": token}

            if "skills" in value:
                skills = value["skills"]

                if (
                    not isinstance(skills, list)
                    or not skills
                    or any(skill not in IDENTIFICATION_SKILLS for skill in skills)
                    or len(set(skills)) != len(skills)
                ):
                    problems.append(
                        f"{where}: 'skills' must be a non-empty list of distinct skills other than Lore."
                    )
                else:
                    entry["skills"] = list(skills)

            if "difficulty" in value:
                if value["difficulty"] not in IDENTIFICATION_DIFFICULTIES:
                    problems.append(
                        f"{where}: 'difficulty' must be one of {', '.join(IDENTIFICATION_DIFFICULTIES)}."
                    )
                else:
                    entry["difficulty"] = value["difficulty"]

            if len(entry) > 1:
                table.append(entry)

    return table


def _load_entities(
    directory: Path,
    kind: str,
    allowed_fields: tuple[str, ...],
    pack_id: str | None,
    problems: list[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if not directory.exists():
        return [], []

    if not directory.is_dir():
        problems.append(f"{directory}: must be a directory.")
        return [], []

    entities: list[dict[str, Any]] = []
    presentation: list[dict[str, Any]] = []
    try:
        entries = list(directory.iterdir())
    except OSError as error:
        problems.append(f"{directory}: {error}")
        return entities, presentation

    files: list[Path] = []

    for path in entries:
        if path.is_dir():
            problems.append(f"{path}: definitions must be YAML files, not subdirectories.")
        elif path.is_file() and path.suffix in (".yaml", ".yml"):
            files.append(path)
        elif path.is_file():
            problems.append(f"{path}: definition files must use .yaml or .yml.")

    files.sort(key=lambda path: path.name)

    for path in files:
        data = _load_yaml(path, problems)

        if data is None:
            continue

        _reject_unknown(
            data,
            set(allowed_fields) | {COMPANION_ENTITY_FIELD},
            path,
            problems,
        )
        definition_id = _identifier(data.get("id"), path, "id", problems)
        presentation_value = data.get(COMPANION_ENTITY_FIELD)

        if not isinstance(presentation_value, dict):
            problems.append(f"{path}: '{COMPANION_ENTITY_FIELD}' must be a mapping.")
            presentation_value = {}

        _reject_unknown(
            presentation_value, set(PRESENTATION_FIELDS), path, problems
        )
        name = _require_text(presentation_value, "name", path, problems)

        for optional in OPTIONAL_PRESENTATION_FIELDS:
            if optional in presentation_value:
                _require_text(presentation_value, optional, path, problems)

        description = presentation_value.get("description")
        slots = _slot_aliases(presentation_value, path, problems)
        forms = _slot_forms(presentation_value, kind, path, problems)

        if isinstance(description, str):
            _check_placeholders(
                _check_slot_marks(description, slots, path, problems), data, path, problems, kind
            )

        if isinstance(name, str):
            leftover = _check_slot_marks(name, slots, path, problems)

            if "{{" in leftover or "}}" in leftover:
                problems.append(f"{path}: a name may carry only {{{{slot:<alias>}}}} placeholders.")

        for alias in slots:
            texts = (name or "", description if isinstance(description, str) else "")

            if not any(f"{{{{slot:{alias}{end}" in text for end in ("}}", ".") for text in texts):
                problems.append(f"{path}: the slot alias '{alias}' is declared and never used.")

        if definition_id is not None and name is not None and pack_id is not None:
            entry = {
                "packId": pack_id,
                "kind": kind,
                "id": definition_id,
                "name": name,
            }

            for optional in OPTIONAL_PRESENTATION_FIELDS:
                if optional in presentation_value:
                    entry[optional] = presentation_value[optional]

            if slots:
                entry["slots"] = slots

            if forms:
                entry["forms"] = forms

            presentation.append(entry)

        if definition_id is not None:
            engine = {
                key: value
                for key, value in data.items()
                if key != COMPANION_ENTITY_FIELD
            }
            entities.append(engine)

    return entities, presentation


def _slot_aliases(
    presentation: dict[str, Any], path: Path, problems: list[str]
) -> dict[str, dict[str, str]]:
    """An entry's `slots`: each alias names a setting slot by `{ packId?, id }`."""
    value = presentation.get("slots")

    if value is None:
        return {}

    if not isinstance(value, dict) or not value:
        problems.append(
            f"{path}: presentation 'slots' must be a non-empty mapping of alias to slot reference."
        )
        return {}

    aliases: dict[str, dict[str, str]] = {}

    for alias, reference in value.items():
        if not isinstance(alias, str) or not SLOT_ALIAS.match(alias):
            problems.append(f"{path}: the slot alias '{alias}' must match [A-Za-z_][A-Za-z0-9_]*.")
            continue

        if (
            not isinstance(reference, dict)
            or not set(reference) <= {"packId", "id"}
            or not isinstance(reference.get("id"), str)
            or not IDENTIFIER.match(reference["id"])
            or (
                "packId" in reference
                and (not isinstance(reference["packId"], str) or not IDENTIFIER.match(reference["packId"]))
            )
        ):
            problems.append(f"{path}: the slot alias '{alias}' must name a slot as {{ packId?, id }}.")
            continue

        aliases[alias] = dict(reference)

    return aliases


def _slot_forms(
    presentation: dict[str, Any], kind: str, path: Path, problems: list[str]
) -> dict[str, str]:
    """A setting slot's fallback forms; no other kind carries them."""
    value = presentation.get("forms")

    if value is None:
        return {}

    if kind != "settingSlots":
        problems.append(f"{path}: only a setting slot's presentation may carry 'forms'.")
        return {}

    if (
        not isinstance(value, dict)
        or not value
        or not set(value) <= set(SLOT_FORMS)
        or not all(isinstance(form, str) and form.strip() for form in value.values())
    ):
        problems.append(f"{path}: 'forms' allows only non-empty {', '.join(SLOT_FORMS)}.")
        return {}

    return dict(value)


def _check_slot_marks(
    text: str, slots: dict[str, dict[str, str]], path: Path, problems: list[str]
) -> str:
    """Check each {{slot:<alias>}} or {{slot:<alias>.<form>}} and return the text without them.

    The form carries no inline fallback: the fallback is the slot's own entry. A host leaves a malformed
    placeholder as literal text, so the gate is what refuses one.
    """
    for match in SLOT_MARK.finditer(text):
        alias, dot, form = match.group(1).partition(".")

        if alias not in slots:
            problems.append(
                f"{path}: placeholder '{match.group(0)}' names a slot alias the entry does not declare."
            )
        elif dot and form not in SLOT_FORMS:
            problems.append(
                f"{path}: placeholder '{match.group(0)}' names an unknown form; use {', '.join(SLOT_FORMS)}."
            )

    return SLOT_MARK.sub("", text)


PLACEHOLDER = re.compile(r"\{\{([^{}|]*)\|([^{}]*)\}\}")
PLACEHOLDER_PATH = re.compile(r"^[A-Za-z][A-Za-z0-9]*(?:\.(?:[A-Za-z][A-Za-z0-9]*|\d+))*$")
# The paths the engine's resolved-spell projection publishes (content contract, "Resolved spell display"). A spell
# placeholder outside them, such as one into a heightening entry the projection folds away, never resolves. An
# operation is one of the spell's own program, of a degree's outcome program, or of a cast variant's program, and
# a branch of a `when` operation is reached through `effects.<j>` or `otherwise.<j>` after it.
_SPELL_OPERATION_MEMBER = (
    r"\.\d+(?:\.(?:effects|otherwise)\.\d+)?\.[A-Za-z][A-Za-z0-9]*(?:\.[A-Za-z][A-Za-z0-9]*)*"
)
SPELL_PROJECTION_PATH = re.compile(
    r"^(?:rank|rangeFeet|target\.(?:kind|count|minimum|maximum)|duration\.(?:kind|amount)|area\.(?:kind|sizeFeet)"
    r"|(?:(?:cast\.variants\.\d+\.)?effects|outcomes\.(?:criticalSuccess|success|failure|criticalFailure))"
    + _SPELL_OPERATION_MEMBER
    + r")$"
)


def _check_placeholders(
    description: str, definition: dict[str, Any], path: Path, problems: list[str], kind: str | None = None
) -> None:
    """Each {{path|printed}} must name a member of the definition and carry a printed fallback.

    A host resolves the path against the definition as the engine resolves it (heightening applied) and shows
    the printed value when it cannot, so the path is checked here against the authored definition's shape.
    """
    for match in PLACEHOLDER.finditer(description):
        member, printed = match.group(1), match.group(2)

        if not PLACEHOLDER_PATH.match(member):
            problems.append(f"{path}: placeholder '{match.group(0)}' has a malformed member path.")
            continue

        if not printed.strip():
            problems.append(f"{path}: placeholder '{match.group(0)}' needs the printed value after '|'.")

        if kind == "spells" and not SPELL_PROJECTION_PATH.match(member):
            problems.append(
                f"{path}: placeholder '{match.group(0)}' names '{member}', which the engine's spell projection does not publish."
            )
            continue

        node: Any = definition
        for segment in member.split("."):
            if isinstance(node, list) and segment.isdigit() and int(segment) < len(node):
                node = node[int(segment)]
            elif isinstance(node, dict) and segment in node:
                node = node[segment]
            else:
                problems.append(
                    f"{path}: placeholder '{match.group(0)}' names '{member}', which the definition does not have."
                )
                break

    leftover = PLACEHOLDER.sub("", description)

    if "{{" in leftover or "}}" in leftover:
        problems.append(f"{path}: description has a '{{{{' or '}}}}' that is not a {{{{path|printed}}}} placeholder.")


def collect(root: Path) -> tuple[list[Pack], list[str]]:
    problems: list[str] = []
    packs: list[Pack] = []
    packs_directory = root / "content" / "packs"

    if not packs_directory.is_dir():
        problems.append(f"{packs_directory}: missing content packs directory.")
        return packs, problems

    directories = sorted(
        (path for path in packs_directory.iterdir() if path.is_dir()),
        key=lambda path: path.name,
    )

    if not directories:
        problems.append(f"{packs_directory}: no packs found.")
        return packs, problems

    for directory in directories:
        pack = load_pack(directory, problems)

        if pack is not None:
            packs.append(pack)

    _validate_references(packs, problems)
    _validate_pack_ids(packs, problems)
    return packs, problems


def _validate_pack_ids(packs: list[Pack], problems: list[str]) -> None:
    seen: set[str] = set()

    for pack in packs:
        if pack.pack_id in seen:
            problems.append(
                f"{pack.directory}: pack id '{pack.pack_id}' is declared by more than "
                "one pack."
            )
        seen.add(pack.pack_id)


def _validate_references(packs: list[Pack], problems: list[str]) -> None:
    item_ids = {
        pack.pack_id: {
            item["id"]
            for item in pack.definitions.get("items", [])
            if isinstance(item.get("id"), str)
        }
        for pack in packs
    }
    actor_ids = {
        pack.pack_id: {
            actor["id"]
            for actor in pack.definitions.get("actors", [])
            if isinstance(actor.get("id"), str)
        }
        for pack in packs
    }
    dependencies = {
        pack.pack_id: {
            dependency["packId"] for dependency in pack.envelope["dependencies"]
        }
        for pack in packs
    }

    for pack in packs:
        for actor in pack.definitions.get("actors", []):
            starting_items = actor.get("startingItems")

            if not isinstance(starting_items, list):
                continue

            for index, starting in enumerate(starting_items):
                location = (
                    f"{pack.directory}: actor '{actor.get('id')}' starting item {index}"
                )

                if not isinstance(starting, dict):
                    problems.append(f"{location} must be a mapping.")
                    continue

                reference = starting.get("definition")

                if not isinstance(reference, dict):
                    problems.append(f"{location} needs a 'definition' mapping.")
                    continue

                target_pack = reference.get("packId", pack.pack_id)
                target_id = reference.get("id")

                if not isinstance(target_pack, str) or not isinstance(target_id, str):
                    problems.append(
                        f"{location}: the reference needs text 'id' and optional "
                        "'packId'."
                    )
                    continue

                if target_pack != pack.pack_id and target_pack not in dependencies.get(
                    pack.pack_id, set()
                ):
                    problems.append(
                        f"{location}: pack '{target_pack}' is not a declared dependency "
                        f"of '{pack.pack_id}'."
                    )
                    continue

                if target_id in item_ids.get(target_pack, set()):
                    continue

                if target_id in actor_ids.get(target_pack, set()):
                    problems.append(
                        f"{location}: '{target_pack}/{target_id}' is an actor, not an "
                        "item."
                    )
                else:
                    problems.append(
                        f"{location}: '{target_pack}/{target_id}' is not defined in the "
                        "supplied pack set."
                    )

    slot_ids = {
        pack.pack_id: {
            slot["id"]
            for slot in pack.definitions.get("settingSlots", [])
            if isinstance(slot.get("id"), str)
        }
        for pack in packs
    }

    for pack in packs:
        for entry in pack.presentation:
            for alias, reference in entry.get("slots", {}).items():
                location = f"{pack.directory}: {entry['kind']} '{entry['id']}' slot alias '{alias}'"
                target_pack = reference.get("packId", pack.pack_id)

                if target_pack != pack.pack_id and target_pack not in dependencies.get(
                    pack.pack_id, set()
                ):
                    problems.append(
                        f"{location}: pack '{target_pack}' is not a declared dependency of '{pack.pack_id}'."
                    )
                elif reference["id"] not in slot_ids.get(target_pack, set()):
                    problems.append(
                        f"{location}: '{target_pack}/{reference['id']}' is not a setting slot in the "
                        "supplied pack set."
                    )


def build_export(root: Path) -> dict[str, bytes]:
    packs, problems = collect(root)

    if problems:
        raise PackError("\n".join(problems))

    files: dict[str, bytes] = {}
    presentation: list[dict[str, Any]] = []

    for pack in packs:
        presentation.extend(pack.presentation)
        path = f"export/packs/{pack.pack_id}.json"

        try:
            text = json.dumps(pack.envelope, indent=2, ensure_ascii=False)
        except TypeError as error:
            raise PackError(
                f"{pack.directory}: a value cannot be written as JSON ({error}). "
                "Quote dates and similar YAML values."
            ) from error

        files[path] = (text + "\n").encode("utf-8")

    # 1.1 adds "kind" to each entry, so a vocabulary token and a definition with one spelling stay distinct.
    index = {"schemaVersion": PRESENTATION_INDEX_VERSION, "entries": presentation}
    files["export/indexes/presentation.json"] = (
        json.dumps(index, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    return files


def write_export(root: Path) -> list[str]:
    policy_problems = check_policy(root)

    if policy_problems:
        raise PackError("policy checks failed:\n" + "\n".join(policy_problems))

    files = build_export(root)
    written: list[str] = []
    export_directory = root / "export"

    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        written.append(relative)

    expected = set(files)
    packs_directory = export_directory / "packs"

    if packs_directory.is_dir():
        for path in sorted(packs_directory.glob("*.json")):
            relative = path.relative_to(root).as_posix()

            if relative not in expected:
                path.unlink()
                written.append(f"removed {relative}")

    return written


def check_export(root: Path) -> list[str]:
    policy_problems = check_policy(root)

    if policy_problems:
        return policy_problems

    files = build_export(root)
    problems: list[str] = []

    for relative, content in files.items():
        path = root / relative

        if not path.is_file():
            problems.append(f"{relative}: missing from export/; run preflight with --fix.")
        elif path.read_bytes() != content:
            problems.append(f"{relative}: stale; run preflight with --fix.")

    expected = set(files)
    export_directory = root / "export"

    if export_directory.is_dir():
        for path in sorted(export_directory.rglob("*.json")):
            relative = path.relative_to(root).as_posix()

            if relative not in expected:
                problems.append(f"{relative}: no authored pack produces this file.")

    return problems


# A release tag is the ORC packs' shared packVersion, a dot, and a build number counted from 1.
RELEASE_TAG = re.compile(r"^(?P<version>.+)\.(?P<build>[1-9][0-9]*)$")
RELEASE_CHECKSUMS = "SHA256SUMS"
RELEASE_PRESENTATION = "presentation.json"
# Copied into a release unchanged, so the license and the ORC notice travel with the packs.
RELEASE_NOTICE_FILES = ("LICENSE", "NOTICE.md")


def build_release(root: Path, tag: str | None = None) -> dict[str, bytes]:
    """Build the files published with a release, keyed by asset name.

    The assets are every ORC pack, the presentation index, the license and notice files, and a
    checksums file that lists the others. The synthetic fixture is not published. With a tag, the
    tag must name the packVersion that every ORC pack declares.
    """
    policy_problems = check_policy(root)

    if policy_problems:
        raise PackError("policy checks failed:\n" + "\n".join(policy_problems))

    packs, problems = collect(root)

    if problems:
        raise PackError("\n".join(problems))

    published = [pack for pack in packs if pack.provenance.get("role") == "orc"]

    if not published:
        raise PackError("no ORC pack to release.")

    if tag is not None:
        match = RELEASE_TAG.match(tag)

        if match is None:
            raise PackError(
                f"release tag '{tag}' is not <packVersion>.<build>, such as draft-1.1."
            )

        mismatched = [
            f"{pack.pack_id} declares packVersion '{pack.envelope.get('packVersion')}'"
            for pack in published
            if pack.envelope.get("packVersion") != match["version"]
        ]

        if mismatched:
            raise PackError(
                f"release tag '{tag}' names packVersion '{match['version']}', but "
                + "; ".join(mismatched)
                + "."
            )

    files = build_export(root)
    assets: dict[str, bytes] = {
        f"{pack.pack_id}.json": files[f"export/packs/{pack.pack_id}.json"] for pack in published
    }
    reserved = {RELEASE_PRESENTATION, RELEASE_CHECKSUMS, *RELEASE_NOTICE_FILES}
    clashes = sorted(reserved.intersection(assets))

    if clashes:
        raise PackError(f"a pack's file name collides with a release asset: {', '.join(clashes)}.")

    assets[RELEASE_PRESENTATION] = files["export/indexes/presentation.json"]

    for name in RELEASE_NOTICE_FILES:
        try:
            assets[name] = (root / name).read_bytes()
        except OSError as error:
            raise PackError(f"{name}: cannot be read for the release ({error}).") from error

    # The format sha256sum writes and `sha256sum --check` reads: digest, two spaces, file name.
    assets[RELEASE_CHECKSUMS] = "".join(
        f"{hashlib.sha256(content).hexdigest()}  {name}\n" for name, content in sorted(assets.items())
    ).encode("utf-8")
    return assets


def write_release(root: Path, output: Path, tag: str | None = None) -> list[str]:
    """Write the release assets into an empty or absent directory and return their names."""
    assets = build_release(root, tag)

    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise PackError(f"{output}: must be an empty or absent directory.")

    output.mkdir(parents=True, exist_ok=True)

    for name, content in assets.items():
        (output / name).write_bytes(content)

    return list(assets)


def load_policy(root: Path) -> dict[str, Any]:
    path = root / POLICY_FILE

    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise PackError(f"{path}: {error}") from error
    except json.JSONDecodeError as error:
        raise PackError(f"{path}: not valid JSON: {error}") from error

    if not isinstance(value, dict):
        raise PackError(f"{path}: the policy must be a JSON object.")

    return value


def load_allowlist(root: Path) -> set[str]:
    path = root / ALLOWLIST_FILE

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise PackError(f"{path}: {error}") from error

    allowed: set[str] = set()

    for line in lines:
        text = line.strip()

        if not text or text.startswith("#"):
            continue

        allowed.add(text)

    return allowed


def load_reserved_terms(root: Path, problems: list[str]) -> list[str]:
    """Read the shared reserved-material terms; a missing file reads as an empty list."""
    path = root / RESERVED_TERMS_FILE

    if not path.exists():
        return []

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise PackError(f"{path}: {error}") from error

    terms: list[str] = []
    seen: set[str] = set()

    for line in lines:
        text = line.strip()

        if not text or text.startswith("#"):
            continue

        if text.casefold() in seen:
            problems.append(f"{RESERVED_TERMS_FILE}: the term '{text}' is repeated.")
            continue

        seen.add(text.casefold())
        terms.append(text)

    return terms


def load_setting_slots(
    root: Path, reserved_terms: list[str], problems: list[str]
) -> list[dict[str, Any]]:
    """Read the setting-term slots; a missing file reads as no slots.

    Each slot maps the printed names of one setting element to a neutral id and a generic fallback phrase.
    The printed names join the reserved-material scan, so a term is listed here or in the reserved terms,
    never both.
    """
    path = root / SETTING_TERMS_FILE

    if not path.exists():
        return []

    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise PackError(f"{path}: {error}") from error

    entries = document.get("slots") if isinstance(document, dict) else None

    if not isinstance(entries, list) or (isinstance(document, dict) and set(document) != {"slots"}):
        problems.append(f"{SETTING_TERMS_FILE}: expected one top-level member, 'slots', holding a list.")
        return []

    slots: list[dict[str, Any]] = []
    seen_slots: set[str] = set()
    seen_terms = {term.casefold() for term in reserved_terms}

    for index, entry in enumerate(entries):
        where = f"{SETTING_TERMS_FILE}: slots[{index}]"

        if not isinstance(entry, dict):
            problems.append(f"{where}: expected a mapping.")
            continue

        slot = entry.get("slot")
        valid = True

        for member in sorted(set(entry) - SETTING_SLOT_FIELDS):
            problems.append(f"{where}: unknown member '{member}'.")
            valid = False

        if not isinstance(slot, str) or not IDENTIFIER.match(slot):
            problems.append(f"{where}: 'slot' must be a lowercase hyphenated id.")
            valid = False
        elif slot in seen_slots:
            problems.append(f"{where}: the slot '{slot}' is repeated.")
            valid = False
        else:
            seen_slots.add(slot)
            where = f"{SETTING_TERMS_FILE}: slot '{slot}'"

        if entry.get("kind") not in SETTING_SLOT_KINDS:
            problems.append(
                f"{where}: 'kind' must be one of {', '.join(sorted(SETTING_SLOT_KINDS))}."
            )
            valid = False

        fallback = entry.get("fallback")

        if not isinstance(fallback, str) or not fallback.strip():
            problems.append(f"{where}: 'fallback' must be a non-empty phrase.")
            valid = False

        # A printed name that is an ordinary word is listed under 'unscannedTerms': the mapping records it, and the
        # scan leaves it alone because it would refuse ordinary text. The authors screen such a name by hand.
        unscanned = entry.get("unscannedTerms", [])

        if not isinstance(unscanned, list) or not all(
            isinstance(term, str) and term.strip() for term in unscanned
        ):
            problems.append(f"{where}: 'unscannedTerms' must be a list of printed names.")
            unscanned = []
            valid = False

        terms = entry.get("terms", [] if unscanned else None)

        if not isinstance(terms, list) or not (terms or unscanned) or not all(
            isinstance(term, str) and term.strip() for term in terms
        ):
            problems.append(
                f"{where}: 'terms' must be a non-empty list of printed names, unless 'unscannedTerms' lists them."
            )
            terms = []
            valid = False

        entry["terms"] = terms

        for term in terms + unscanned:
            if term.casefold() in seen_terms:
                problems.append(
                    f"{where}: the term '{term}' is repeated, here or in {RESERVED_TERMS_FILE}."
                )
                valid = False
            else:
                seen_terms.add(term.casefold())

        sources = entry.get("sources")

        if not isinstance(sources, list) or not sources or not all(
            isinstance(source, dict)
            and set(source) == {"book", "pages"}
            and isinstance(source["book"], str)
            and source["book"].strip()
            and isinstance(source["pages"], list)
            and source["pages"]
            and all(isinstance(page, int) and page > 0 for page in source["pages"])
            for source in sources
        ):
            problems.append(
                f"{where}: 'sources' must be a non-empty list of {{book, pages}} with positive page numbers."
            )
            valid = False

        if valid:
            slots.append(entry)

    all_terms = list(reserved_terms) + [term for entry in slots for term in entry["terms"]]

    for entry in slots:
        for term in all_terms:
            if re.search(rf"(?<!\w){re.escape(term)}(?!\w)", entry["fallback"], re.IGNORECASE) or re.search(
                rf"(?<!\w){re.escape(term)}(?!\w)", entry["slot"].replace("-", " "), re.IGNORECASE
            ):
                problems.append(
                    f"{SETTING_TERMS_FILE}: slot '{entry['slot']}': its id or fallback uses the reserved term '{term}'."
                )

    return slots


def _validate_provenance(
    pack: Pack, repository_kinds: set[str], problems: list[str]
) -> tuple[set[str], str | None]:
    path = pack.directory / PROVENANCE_FILE
    provenance = pack.provenance
    role = _require_text(provenance, "role", path, problems)
    source = _require_text(provenance, "source", path, problems)

    if source is not None and source != pack.source:
        problems.append(
            f"{path}: source must match the source declared in {PACK_FILE}."
        )

    if role not in {"orc", "fixture"}:
        problems.append(f"{path}: role must be 'orc' or 'fixture'.")
    elif role == "fixture" and pack.pack_id != "test-pack":
        problems.append(
            f"{path}: the fixture role is reserved for the synthetic test-pack."
        )

    list_fields = ("pagesReviewed", "categoriesExcluded")
    lists: dict[str, list[str]] = {}

    for field in list_fields:
        value = provenance.get(field)

        if not isinstance(value, list):
            problems.append(f"{path}: '{field}' must be a list.")
            lists[field] = []
            continue

        valid_values: list[str] = []

        for index, entry in enumerate(value):
            if not isinstance(entry, str) or not entry.strip():
                problems.append(
                    f"{path}: '{field}' entry {index} must be a non-blank string."
                )
            else:
                valid_values.append(entry.strip())

        lists[field] = valid_values

    if role == "orc":
        for field in list_fields:
            if not lists[field]:
                problems.append(
                    f"{path}: ORC packs require a non-empty '{field}' list."
                )

    allowed_value = provenance.get("allowedDefinitionKinds")
    pack_kinds: set[str] = set()

    if not isinstance(allowed_value, list) or not allowed_value:
        problems.append(
            f"{path}: 'allowedDefinitionKinds' must be a non-empty list."
        )
    else:
        for index, kind in enumerate(allowed_value):
            if not isinstance(kind, str) or kind not in DEFINITION_FIELDS:
                problems.append(
                    f"{path}: definition kind {index} is not a FourDegrees kind."
                )
                continue

            if kind in pack_kinds:
                problems.append(f"{path}: definition kind '{kind}' is repeated.")
                continue

            if kind not in repository_kinds:
                problems.append(
                    f"{path}: definition kind '{kind}' is prohibited by repository policy."
                )
                continue

            pack_kinds.add(kind)

    for kind in pack.definitions:
        if kind not in pack_kinds:
            problems.append(
                f"{pack.directory}: definition kind '{kind}' is not allowed by its "
                "provenance manifest."
            )

    expected_counts = provenance.get("expectedCounts")

    if not isinstance(expected_counts, dict):
        problems.append(f"{path}: 'expectedCounts' must be a mapping.")
    else:
        missing_counts = set(DEFINITION_FIELDS) - set(expected_counts)

        for kind in sorted(missing_counts):
            problems.append(f"{path}: expectedCounts is missing '{kind}'.")

        for kind in expected_counts:
            if kind not in DEFINITION_FIELDS:
                problems.append(f"{path}: expectedCounts has unknown kind '{kind}'.")

        for kind in DEFINITION_FIELDS:
            count = expected_counts.get(kind)

            if type(count) is not int or count < 0:
                problems.append(
                    f"{path}: expectedCounts.{kind} must be a non-negative integer."
                )
            elif count != len(pack.definitions.get(kind, [])):
                problems.append(
                    f"{path}: expectedCounts.{kind} is {count}, but "
                    f"{len(pack.definitions.get(kind, []))} definitions were found."
                )

    return pack_kinds, role


def _scan_reserved_material(
    pack: Pack, terms: list[str], problems: list[str]
) -> None:
    if not terms:
        return

    patterns = [
        (term, re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE))
        for term in terms
    ]
    # Most text holds no term at all: one search for any of them decides that before each is looked for by name.
    any_term = re.compile(
        rf"(?<!\w)(?:{'|'.join(re.escape(term) for term in terms)})(?!\w)", re.IGNORECASE
    )

    def found(text: str) -> list[str]:
        if not any_term.search(text):
            return []
        return [term for term, pattern in patterns if pattern.search(text)]

    source_files = [pack.directory / PACK_FILE]

    for kind in DEFINITION_FIELDS:
        kind_directory = pack.directory / kind

        if kind_directory.is_dir():
            try:
                entries = list(kind_directory.iterdir())
            except OSError as error:
                problems.append(f"{kind_directory}: {error}")
                continue

            source_files.extend(
                sorted(
                    (
                        path
                        for path in entries
                        if path.is_file() and path.suffix in (".yaml", ".yml")
                    ),
                    key=lambda path: path.name,
                )
            )

    def visit(node: Any, path: Path, root: bool = False) -> None:
        if isinstance(node, MappingNode):
            for key, value in node.value:
                if (
                    root
                    and isinstance(key, ScalarNode)
                    and key.value in {"license", "source"}
                ):
                    continue
                visit(value, path)
        elif isinstance(node, SequenceNode):
            for value in node.value:
                visit(value, path)
        elif isinstance(node, ScalarNode) and node.tag == "tag:yaml.org,2002:str":
            for term in found(node.value):
                problems.append(
                    f"{path}:{node.start_mark.line + 1}: reserved material "
                    f"term '{term}' found."
                )

    for path in source_files:
        try:
            text = path.read_text(encoding="utf-8")
            document = yaml.compose(text, Loader=yaml.SafeLoader)
        except OSError as error:
            problems.append(f"{path}: {error}")
            continue
        except yaml.YAMLError as error:
            problems.append(f"{path}: not valid YAML: {error}")
            continue

        if document is not None:
            visit(document, path, root=path == pack.directory / PACK_FILE)

    for entry in pack.presentation:
        for field, value in entry.items():
            if not isinstance(value, str):
                continue

            for term in found(value):
                problems.append(
                    f"export/indexes/presentation.json: {pack.pack_id}/"
                    f"{entry['id']}/{field}: reserved material term '{term}' found."
                )


def _check_declared_slots(
    pack: Pack, setting_slots: list[dict[str, Any]], problems: list[str]
) -> None:
    """An ORC pack declares only slots that the setting-terms file lists, with that file's kind and fallback.

    The file is where a printed name and its slot meet, so a slot it does not list stands for nothing a game's
    author could look up, and a fallback that differs would give one slot two generic phrases.
    """
    listed = {entry["slot"]: entry for entry in setting_slots}
    names = {
        entry["id"]: entry["name"] for entry in pack.presentation if entry["kind"] == "settingSlots"
    }

    for slot in pack.definitions.get("settingSlots", []):
        slot_id = slot.get("id")
        where = f"{pack.directory}: setting slot '{slot_id}'"
        entry = listed.get(slot_id)

        if slot.get("kind") not in SETTING_SLOT_KINDS:
            problems.append(f"{where}: 'kind' must be one of {', '.join(sorted(SETTING_SLOT_KINDS))}.")

        if entry is None:
            problems.append(f"{where} is not listed in {SETTING_TERMS_FILE}.")
            continue

        if slot.get("kind") != entry["kind"]:
            problems.append(f"{where}: its kind differs from the '{entry['kind']}' in {SETTING_TERMS_FILE}.")

        if names.get(slot_id) != entry["fallback"]:
            problems.append(
                f"{where}: its presentation name must be the fallback in {SETTING_TERMS_FILE}, "
                f"'{entry['fallback']}'."
            )


def _check_feat_levels(pack: Pack, problems: list[str]) -> None:
    """Every feat states its printed level, from 1 to 20.

    The engine reads a feat without a level as level 0, which no book prints, so the omission loads without an
    issue and shows only where a game lists the feat.
    """
    for feat in pack.definitions.get("feats", []):
        level = feat.get("level")

        if type(level) is not int or not 1 <= level <= 20:
            problems.append(
                f"{pack.directory}: feat '{feat.get('id')}' must state its printed 'level', "
                "a whole number from 1 to 20."
            )


def check_policy(root: Path) -> list[str]:
    problems: list[str] = []
    packs, shape_problems = collect(root)
    problems.extend(shape_problems)

    try:
        policy = load_policy(root)
        allowlist = load_allowlist(root)
        reserved_terms = load_reserved_terms(root, problems)
        setting_slots = load_setting_slots(root, reserved_terms, problems)
        reserved_terms = reserved_terms + [
            term for entry in setting_slots for term in entry["terms"]
        ]
    except PackError as error:
        problems.append(str(error))
        return problems

    ruleset = policy.get("ruleset")
    schema_version = policy.get("schemaVersion")
    _reject_unknown(
        policy,
        {
            "ruleset",
            "schemaVersion",
            "allowedDefinitionKinds",
        },
        root / POLICY_FILE,
        problems,
    )

    if not isinstance(ruleset, str) or not ruleset.strip():
        problems.append(f"{POLICY_FILE}: 'ruleset' must be a non-blank string.")

    if not isinstance(schema_version, str) or not schema_version.strip():
        problems.append(f"{POLICY_FILE}: 'schemaVersion' must be a non-blank string.")

    allowed_kinds_value = policy.get("allowedDefinitionKinds")
    allowed_kinds: set[str] = set()

    if not isinstance(allowed_kinds_value, list) or not allowed_kinds_value:
        problems.append(
            f"{POLICY_FILE}: 'allowedDefinitionKinds' must be a non-empty list."
        )
    else:
        for index, kind in enumerate(allowed_kinds_value):
            if not isinstance(kind, str) or not kind.strip():
                problems.append(
                    f"{POLICY_FILE}: allowed definition kind {index} must be a "
                    "non-blank string."
                )
                continue

            if kind not in DEFINITION_FIELDS:
                problems.append(
                    f"{POLICY_FILE}: '{kind}' is not a FourDegrees definition kind."
                )
                continue

            if kind in allowed_kinds:
                problems.append(
                    f"{POLICY_FILE}: definition kind '{kind}' is repeated."
                )
            allowed_kinds.add(kind)

    packs_by_id = {pack.pack_id: pack for pack in packs}
    pack_roles: dict[str, str | None] = {}

    for pack in packs:
        if pack.envelope["ruleset"] != ruleset:
            problems.append(
                f"{pack.directory}: ruleset '{pack.envelope['ruleset']}' does not match "
                f"the pinned '{ruleset}'."
            )

        _, role = _validate_provenance(
            pack, allowed_kinds, problems
        )
        pack_roles[pack.pack_id] = role
        if pack.envelope["schemaVersion"] != schema_version:
            problems.append(
                f"{pack.directory}: schema version "
                f"'{pack.envelope['schemaVersion']}' does not match the pinned "
                f"'{schema_version}'."
            )

        for kind in pack.definitions:
            if kind not in allowed_kinds:
                problems.append(
                    f"{pack.directory}: definition kind '{kind}' is not permitted "
                    "by policy."
                )

        _check_feat_levels(pack, problems)

        if role == "orc":
            _check_declared_slots(pack, setting_slots, problems)

            if reserved_terms:
                _scan_reserved_material(pack, reserved_terms, problems)
            else:
                problems.append(
                    f"{pack.directory}: ORC packs require a non-empty {RESERVED_TERMS_FILE}."
                )

        identifier = pack.envelope["license"].get("identifier")

        if identifier not in allowlist:
            problems.append(
                f"{pack.directory}: license identifier '{identifier}' is not on "
                f"{ALLOWLIST_FILE}."
            )

    for pack in packs:
        role = pack_roles.get(pack.pack_id)

        for dependency in pack.envelope["dependencies"]:
            dependency_id = dependency["packId"]

            if role == "fixture":
                problems.append(
                    f"{pack.directory}: the synthetic test fixture cannot declare "
                    "dependencies."
                )
                continue

            if dependency_id == pack.pack_id:
                problems.append(
                    f"{pack.directory}: a pack cannot depend on itself."
                )
            elif dependency_id not in packs_by_id:
                problems.append(
                    f"{pack.directory}: dependency '{dependency_id}' is not an "
                    "ORC pack in this repository."
                )
            elif pack_roles.get(dependency_id) != "orc":
                problems.append(
                    f"{pack.directory}: an ORC pack may depend only on another ORC "
                    "pack in this repository."
                )
            elif (
                packs_by_id[dependency_id].envelope["packVersion"]
                not in dependency["packVersions"]
            ):
                problems.append(
                    f"{pack.directory}: dependency '{dependency_id}' does not accept "
                    f"version '{packs_by_id[dependency_id].envelope['packVersion']}'."
                )

    return problems
