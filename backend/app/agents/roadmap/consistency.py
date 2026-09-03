"""Deterministic consistency guard for the Roadmap Agent.

Even when the prompt is followed, the model can occasionally drift on a few
specific, discrete facts. These post-processing rules mechanically enforce the
reported invariants so the roadmap never contradicts the project idea or the
selected architecture:

1. One consistent frontend framework (never mix, e.g., create-react-app + Next.js).
2. Exact preservation of a class count stated in the project idea.
3. No PostGIS / geospatial functionality unless the selected architecture
   already includes it.

Every rule is a pure function over the roadmap text + the supplied context, so
they are deterministic and unit-testable.
"""

import re
from copy import deepcopy

from app.agents.roadmap.context import RoadmapContext
from app.schemas.roadmap_detail import RoadmapResult

# Recognised frontend scaffolding/framework families, canonical form -> family.
FRONTEND_FAMILIES = {
    "create-react-app": "react",
    "cra": "react",
    "react": "react",
    "next.js": "next",
    "nextjs": "next",
    "next js": "next",
    "vue": "vue",
    "vue.js": "vue",
    "angular": "angular",
    "svelte": "svelte",
}

# Geospatial terms that must only appear when the architecture is geospatial.
GEO_TERMS = [
    "postgis",
    "geoserver",
    "geo server",
    "geospatial",
]

_CLASS_COUNT_RE = re.compile(r"(\d+)\s+(?:[a-z][a-z\-]*\s+)?class\w*", re.IGNORECASE)
_GEOSPATIAL_RE = re.compile(r"\bgeospatial\b\s+", re.IGNORECASE)


def _iter_text_fields(roadmap: RoadmapResult):
    """Yield (phase_idx, step_idx, field, value) for every text field.

    phase_idx/step_idx are 0-based indices into the lists, or None when the
    field lives at the roadmap or phase level directly.
    """
    yield None, None, "project_goal", roadmap.project_goal
    yield None, None, "overview", roadmap.overview
    for pi, ph in enumerate(roadmap.phases):
        yield pi, None, "title", ph.title
        yield pi, None, "description", ph.description
        yield pi, None, "goal", ph.goal
        yield pi, None, "reason", ph.reason
        yield pi, None, "completion_criteria", ph.completion_criteria
        for ri, pre in enumerate(ph.prerequisites):
            yield pi, ("prereq", ri), None, pre
        for si, st in enumerate(ph.steps):
            yield pi, ("step", si), "title", st.title
            yield pi, ("step", si), "explanation", st.explanation
            yield pi, ("step", si), "reason", st.reason
            yield pi, ("step", si), "expected_result", st.expected_result
            yield pi, ("step", si), "completion_criteria", st.completion_criteria
            for ti, task in enumerate(st.tasks):
                yield pi, ("task", si, ti), None, task


def _set_field(roadmap: RoadmapResult, phase_idx, step_info, field, value):
    if phase_idx is None:
        setattr(roadmap, field, value)
        return
    phase = roadmap.phases[phase_idx]
    if step_info is None:
        setattr(phase, field, value)
        return
    kind = step_info[0]
    if kind == "prereq":
        phase.prerequisites[step_info[1]] = value
    elif kind == "step":
        setattr(phase.steps[step_info[1]], field, value)
    elif kind == "task":
        phase.steps[step_info[1]].tasks[step_info[2]] = value


def _normalize_class_count(text: str, expected: int) -> str:
    """Replace any stated class count in text with the expected count."""
    return _CLASS_COUNT_RE.sub(lambda m: f"{expected} class", text)


def _strip_geospatial(text: str) -> str:
    """Remove PostGIS/geospatial mentions when geospatial is not required."""
    text = re.sub(r"\bPostGIS\b", "database", text, flags=re.IGNORECASE)
    text = re.sub(r"\bGeoServer\b|\bgeo server\b", "server", text, flags=re.IGNORECASE)
    text = _GEOSPATIAL_RE.sub("", text)
    return text


def _chosen_frontend_family(architecture) -> str | None:
    """Return the canonical frontend family present in the selected architecture."""
    if architecture is None:
        return None
    for comp in architecture.components:
        layer = (comp.layer or "").lower()
        if not ("frontend" in layer or "presentation" in layer or "ui" in layer):
            continue
        for tech in sorted(comp.technologies, key=len, reverse=True):
            for canon in sorted(FRONTEND_FAMILIES, key=len, reverse=True):
                if canon in tech.lower():
                    return FRONTEND_FAMILIES[canon]
    return None


def _fix_frontend(text: str, keep: str | None) -> str:
    """Rewrite every frontend mention in text to the single kept family.

    ``keep`` is decided globally across the entire roadmap (see
    :func:`normalize_roadmap`) so that mixing across different steps, not just
    within one field, is corrected. When keep is None no rewrite happens.
    """
    if keep is None:
        return text
    result = text
    for k in sorted(FRONTEND_FAMILIES, key=len, reverse=True):
        if FRONTEND_FAMILIES[k] != keep and k in result.lower():
            result = re.sub(
                re.compile(r"\b" + re.escape(k) + r"\b", re.IGNORECASE), keep, result
            )
    return result


def normalize_roadmap(roadmap: RoadmapResult, context: RoadmapContext) -> RoadmapResult:
    """Apply deterministic consistency rules and return a corrected deep copy."""
    result = deepcopy(roadmap)
    arch = context.selected_architecture

    m = _CLASS_COUNT_RE.search(context.idea)
    expected_count = int(m.group(1)) if m else None

    chosen_frontend = _chosen_frontend_family(arch)

    # Does the architecture include geospatial capability? Check component
    # technologies AND the architecture overview + decisions, because a
    # geospatial store may be declared as a decision rather than a per-component
    # technology.
    arch_geo = False
    if arch is not None:
        arch_text = " ".join(
            [
                arch.overview or "",
                " ".join(c.name for c in arch.components),
                " ".join(t for c in arch.components for t in c.technologies),
                " ".join(d.decision for d in arch.decisions),
            ]
        ).lower()
        if any(g in arch_text for g in GEO_TERMS):
            arch_geo = True

    # Detect frontend-family mixing across the WHOLE roadmap, then decide a
    # single keep family and rewrite every mention to it. When the architecture
    # specifies a frontend family, it wins; otherwise the first mentioned family
    # is kept.
    keep_frontend = None
    if chosen_frontend is not None:
        keep_frontend = chosen_frontend
    else:
        all_text = " ".join(
            value.lower() for _, _, _, value in _iter_text_fields(result)
        )
        families = {FRONTEND_FAMILIES[k] for k in FRONTEND_FAMILIES if k in all_text}
        if families:
            keep_frontend = sorted(families)[0] if len(families) > 1 else None

    for ph_idx, step_info, field, value in list(_iter_text_fields(result)):
        new_val = value
        if expected_count is not None:
            new_val = _normalize_class_count(new_val, expected_count)
        if not arch_geo:
            new_val = _strip_geospatial(new_val)
        new_val = _fix_frontend(new_val, keep_frontend)
        if new_val != value:
            _set_field(result, ph_idx, step_info, field, new_val)

    return result
