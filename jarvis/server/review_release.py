"""Compare un paquet candidat à une référence à partir de résultats de recette."""

import argparse
import json
from pathlib import Path

from .maintenance import evaluate_runs, review_artifact, review_files


def load_report(path):
    with path.open("rb") as stream:
        raw = stream.read(128_001)
    if len(raw) > 128_000:
        raise ValueError("Rapport de recette trop volumineux")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Rapport de recette invalide")
    scenarios = data.get("scenarios")
    if not isinstance(scenarios, dict) or not 1 <= len(scenarios) <= 300:
        raise ValueError("Scénarios de recette invalides")
    measurements = []
    for item in scenarios.values():
        if not isinstance(item, dict):
            raise ValueError("Mesure de recette invalide")
        measurements.append((item.get("latency_ms"), item.get("cost_cents")))
    result = evaluate_runs(measurements, tests_passed=data.get("tests_passed"),
                           security_passed=data.get("security_passed"))
    return data, scenarios.keys(), result


def inspect(baseline, candidate, artifact, allowed_files):
    _, reference_scenarios, reference = load_report(baseline)
    data, candidate_scenarios, result = load_report(candidate)
    if reference_scenarios != candidate_scenarios:
        raise ValueError("Les scénarios de référence et du candidat doivent être identiques")
    names = data.get("changed_files")
    if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
        raise ValueError("Périmètre de modification invalide")
    scope = review_files(names, allowed_files=allowed_files)
    with artifact.open("rb") as stream:
        payload = stream.read(8_000_001)
    if len(payload) > 8_000_000:
        raise ValueError("Artefact de recette trop volumineux")
    outcome = review_artifact(payload, data.get("artifact_sha256"), result, reference,
                              affected_areas={"release"}, allowed_areas={"release"})
    reasons = outcome["reasons"]
    if not scope["ready_for_review"]:
        reasons.append("périmètre de fichiers non approuvé")
    return {"ready_for_review": not reasons, "reasons": reasons,
            "denied_files": scope["denied"], "sha256": outcome["sha256"],
            "scenarios": len(candidate_scenarios)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--allow-file", action="append", required=True)
    args = parser.parse_args()
    try:
        result = inspect(args.baseline, args.candidate, args.artifact, set(args.allow_file))
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ready_for_review"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
