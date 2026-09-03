"""Safe, deterministic normalization of LLM-generated output envelopes.

The tool-using agents (Knowledge, Dataset, Architecture) ask the model for a
free-form answer first and try to parse it locally, falling back to a
structured-output LLM call only when local parsing fails. Real model output
(proven in forensic runs) does not always match the frozen Pydantic contract
exactly. Rather than weakening the schemas or fabricating fields, this module
applies ONLY transformations that map an unambiguous generated envelope to the
existing schema:

  Knowledge    ``{"ResearchResult": [...]}``   ->  validate as ``papers``
  Dataset      bare ``[...]`` array of entries ->  wrap as ``{"datasets": [...]}``

Each rule is guarded: it must be unambiguous (the payload must validate against
the target field type) before it is applied. Nothing is invented and nothing
is dropped. Ambiguous or malformed output is left untouched so the caller can
run the existing structured-output fallback.
"""

from __future__ import annotations

import json
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.utils.parse import _extract_candidates

ModelT = TypeVar("ModelT", bound=BaseModel)

# Deterministic synonym map for CLOSED string enums in the frozen schemas.
# Keyed by the offending field's dotted path (loc); the inner map translates an
# offending label to a valid enum member. Applies ONLY when strict validation
# fails and the sole reason is closed-enum label drift with a clean, unique
# synonym. The corrected JSON is re-validated against the enum before it is
# returned, so the frozen schema is never weakened and no content is invented.
_ENUM_SYNONYMS: dict[str, dict[str, str]] = {
    "papers.source_type": {
        "dataset": "other",
    },
}


def normalize_and_validate(content: Any, model: type[ModelT]) -> ModelT | None:
    """Try to recover ``model`` from ``content``.

    Order of attempts:
      1. A direct JSON parse of the whole response (or its markdown fence),
         validated exactly against ``model`` — i.e. the original strict path.
      2. Deterministic envelope normalization where the payload unambiguously
         represents the model's single top-level list field.

    Returns ``None`` when nothing can be recovered safely, leaving the caller's
    structured-output fallback to handle genuinely invalid output.
    """
    if not isinstance(content, str) or not content.strip():
        return None

    for candidate in _extract_candidates(content):
        try:
            payload: Any = json.loads(candidate)
        except json.JSONDecodeError:
            continue

        # 1. Strict: the payload is already shaped like ``model``.
        validated = _validate(payload, model)
        if validated is not None:
            return validated

        # 1b. Enum-synonym recovery: only when strict validation failed solely
        # due to closed-enum label drift with an obvious, unique synonym.
        validated = _validate_with_synonyms(payload, model)
        if validated is not None:
            return validated

        # 2. Deterministic envelope normalization (single-list-field models).
        norm = _normalize_envelope(payload, model)
        if norm is not None:
            validated = _validate(norm, model)
            if validated is not None:
                return validated

    return None


def _validate(payload: Any, model: type[ModelT]) -> ModelT | None:
    try:
        return model.model_validate(payload)
    except ValidationError:
        return None


def _validate_with_synonyms(payload: Any, model: type[ModelT]) -> ModelT | None:
    """Revalidate ``payload`` after mapping obvious closed-enum synonym drift.

    Fires only when (a) strict validation fails, (b) EVERY error is an ``enum``
    error on a string field covered by ``_ENUM_SYNONYMS``, and (c) each
    offending value has a known synonym mapping to a valid member. Nothing is
    dropped or invented; the corrected JSON is re-validated before returning.
    """
    try:
        model.model_validate(payload)
        return None
    except ValidationError as exc:
        errors = exc.errors()

    replacements: dict[str, Any] = {}
    for err in errors:
        if err.get("type") not in ("enum", "enum_errors"):
            return None
        loc = err.get("loc", ())
        if not loc:
            return None
        loc_path = ".".join(str(x) for x in loc)
        # Drop integer segments (array indices) to recover the field path.
        field_path = ".".join(str(x) for x in loc if not isinstance(x, int))
        rule = _ENUM_SYNONYMS.get(field_path)
        if rule is None:
            return None
        value = err.get("input")
        if not isinstance(value, str):
            return None
        replacement = rule.get(value.lower())
        if replacement is None:
            return None
        replacements[loc_path] = replacement

    fixed = _replace_at_paths(payload, replacements)
    try:
        return model.model_validate(fixed)
    except ValidationError:
        return None


def _replace_at_paths(payload: Any, replacements: dict[str, Any]) -> Any:
    """Deep-copy ``payload`` and replace the value at each dotted path."""
    if not replacements:
        return payload

    import copy

    obj = copy.deepcopy(payload)

    def walk(node: Any, parts: list[str], replacement: Any) -> None:  # noqa: ANN001
        key = parts[0]
        if len(parts) == 1:
            node[key] = replacement
            return
        child = node[int(key)] if str(key).isdigit() else node[key]
        walk(child, parts[1:], replacement)

    for path, repl in replacements.items():
        parts = path.split(".")
        walk(obj[parts[0]], parts[1:], repl)
    return obj


def _list_field(model: type[BaseModel]) -> str | None:
    """Name of the model's required list field if it has exactly one, else None.

    Used by envelope normalization: a bare array can only unambiguously map to
    a model whose single required field is a list. Models with extra required
    fields (e.g. ArchitectureResult) are never touched here.
    """
    list_fields: list[str] = []
    for name, field in model.model_fields.items():
        ann = field.annotation
        if getattr(ann, "__origin__", None) is list:
            list_fields.append(name)
    if len(list_fields) == 1:
        return list_fields[0]
    return None


def _normalize_envelope(payload: Any, model: type[BaseModel]) -> Any | None:
    """Map unambiguous envelopes to ``model``'s shape. Never fabricates."""
    # A bare array: only unambiguous when the model targets a single list field
    # and that field is required (i.e. must be present anyway).
    if isinstance(payload, list):
        field = _list_field(model)
        if field is None:
            return None
        target_type = model.model_fields[field].annotation
        items = getattr(target_type, "__args__", (None,))[0]
        if not all(_is_instance_of(item, items) for item in payload):
            return None
        return {field: payload}

    # A dict missing the model's single-list field but whose top-level value for
    # a schema-named key is the list (e.g. Knowledge ``{"ResearchResult": [...]}``
    # while the schema field is ``papers``). The root key must not collide with a
    # real schema field and the value must conform to the list element type.
    if isinstance(payload, dict):
        field = _list_field(model)
        if field is None:
            return None
        # Root wrapper already has the correct field -> caller's strict path won.
        if field in payload:
            return None
        if len(payload) != 1:
            return None
        (value,) = payload.values()
        if not isinstance(value, list):
            return None
        target_type = model.model_fields[field].annotation
        items = getattr(target_type, "__args__", (None,))[0]
        if not all(_is_instance_of(item, items) for item in value):
            return None
        return {field: value}

    return None


def _is_instance_of(value: Any, model: type[BaseModel] | None) -> bool:
    """True if ``value`` is a mapping that could validate against ``model``."""
    if model is None or not hasattr(model, "model_validate"):
        return isinstance(value, dict)
    if not isinstance(value, dict):
        return False
    try:
        model.model_validate(value)
        return True
    except ValidationError:
        return False
