"""Décision de maintenance à partir de mesures et d'un périmètre approuvé."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Evaluation:
    tests_passed: bool
    security_passed: bool
    latency_ms: int
    cost_cents: int


def review(candidate, baseline, *, affected_areas, allowed_areas):
    """Évalue une proposition de maintenance sans modifier la version active."""
    reasons = []
    if not affected_areas or not set(affected_areas).issubset(allowed_areas):
        reasons.append("périmètre à valider")
    if not candidate.tests_passed or not candidate.security_passed:
        reasons.append("contrôles en échec")
    if candidate.latency_ms > baseline.latency_ms:
        reasons.append("latence en hausse")
    if candidate.cost_cents > baseline.cost_cents:
        reasons.append("coût en hausse")
    return {"ready_for_review": not reasons, "reasons": reasons}


def review_files(changed_paths, *, allowed_files):
    """Contrôle des chemins exacts avant la recette d'une proposition."""
    from pathlib import PurePosixPath

    denied = []
    for raw in sorted(set(changed_paths)):
        path = PurePosixPath(raw)
        if (path.is_absolute() or ".." in path.parts or "\\" in raw
                or str(path) != raw or raw not in allowed_files):
            denied.append(raw)
    return {"ready_for_review": bool(changed_paths) and not denied, "denied": denied}
