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


def review_artifact(content, expected_sha256, candidate, baseline, *, affected_areas, allowed_areas):
    """Lie le résultat d'une revue à l'artefact exact qui a été testé."""
    import hashlib
    import hmac
    import re

    result = review(candidate, baseline, affected_areas=affected_areas, allowed_areas=allowed_areas)
    actual = hashlib.sha256(content).hexdigest()
    if (not isinstance(expected_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256)
            or not hmac.compare_digest(actual, expected_sha256)):
        result["reasons"].append("artefact différent de la version évaluée")
    result["ready_for_review"] = not result["reasons"]
    return {**result, "sha256": actual}


def evaluate_runs(runs, *, tests_passed, security_passed):
    """Calcule une mesure de revue à partir d'un lot de recette tarifé."""
    import math

    if type(tests_passed) is not bool or type(security_passed) is not bool or not runs:
        raise ValueError("Contrôles et mesures de recette requis")
    latencies, cents = [], 0
    for latency, cost in runs:
        if type(latency) is not int or type(cost) is not int or latency < 0 or cost < 0:
            raise ValueError("Mesure invalide")
        latencies.append(latency)
        cents += cost
    latencies.sort()
    return Evaluation(tests_passed, security_passed, latencies[math.ceil(.95 * len(latencies)) - 1], cents)
