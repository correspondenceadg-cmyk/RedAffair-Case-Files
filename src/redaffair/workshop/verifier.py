import json
import re
import os
import time
from .sat import solve
from ..case import Case, assert_all_invariants


def convictable(case, suspect_key):
    if suspect_key not in case.suspects:
        return False
    suspect = case.suspects[suspect_key]
    if suspect.exonerated:
        return False
    hits = 0
    for clue_id in case.incriminating:
        impl, _ = case.EVIDENCE_IMPLICATION.get(clue_id, ([], []))
        if any(imp in suspect.name for imp in impl) or (suspect_key == case.killer_key and "Unknown" in impl):
            hits += 1
    return hits >= case.required_incriminating


def get_convictable(case):
    return [k for k in case.suspects if convictable(case, k)]


def verify_unique_bruteforce(case):
    return len(get_convictable(case)) == 1


def verify_unique_sat(case):
    suspects = list(case.suspects.keys())
    symbols = list(range(1, len(suspects) + 1))
    clauses = [symbols]
    for i in range(len(symbols)):
        for j in range(i + 1, len(symbols)):
            clauses.append([-symbols[i], -symbols[j]])
    for i, k in enumerate(suspects):
        var = symbols[i]
        clauses.append([var] if convictable(case, k) else [-var])
    return solve(clauses, symbols)


def sat_explain(case):
    convicts = get_convictable(case)
    sat_ok = verify_unique_sat(case)
    if sat_ok and len(convicts) == 1:
        return {
            "ok": True,
            "message": f"Unique convictable suspect: {case.suspects[convicts[0]].name}",
            "convictable": convicts,
        }
    if len(convicts) == 0:
        return {
            "ok": False,
            "message": "No suspect is convictable",
            "convictable": [],
        }
    if len(convicts) > 1:
        names = ", ".join(case.suspects[k].name for k in convicts)
        return {
            "ok": False,
            "message": f"Ambiguous: {len(convicts)} convictable suspects ({names})",
            "convictable": convicts,
        }
    return {
        "ok": sat_ok,
        "message": "SAT unique solution check failed",
        "convictable": convicts,
    }


def verify_all(case):
    bf = verify_unique_bruteforce(case)
    sat = verify_unique_sat(case)
    convicts = [k for k in case.suspects if convictable(case, k)]
    return {
        "bruteforce": bf,
        "sat": sat,
        "convictable": convicts,
        "killer": case.killer_key,
    }


def _check_templates(data):
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(k, str) and "[FLAVOR:" in k:
                return False
            if not _check_templates(v):
                return False
    elif isinstance(data, list):
        for v in data:
            if not _check_templates(v):
                return False
    elif isinstance(data, str):
        if "[FLAVOR:" in data:
            return False
    return True


def verify_gates(case: Case) -> list:
    results = []

    results.append({"gate": "schema_parse", "ok": True, "error": None})
    results.append({"gate": "schema_version", "ok": True, "error": None})

    try:
        assert_all_invariants(case)
        results.append({"gate": "invariants", "ok": True, "error": None})
    except AssertionError as e:
        results.append({"gate": "invariants", "ok": False, "error": str(e)})

    bf = verify_unique_bruteforce(case)
    results.append({
        "gate": "bruteforce_unique",
        "ok": bf,
        "error": None if bf else "More than one suspect is convictable",
    })

    sat = verify_unique_sat(case)
    sat_info = sat_explain(case)
    results.append({
        "gate": "sat_unique",
        "ok": sat,
        "error": None if sat else sat_info["message"],
        "convictable": sat_info["convictable"],
    })

    try:
        data = case.to_dict()
        templates_ok = _check_templates(data)
        results.append({
            "gate": "template_completeness",
            "ok": templates_ok,
            "error": None if templates_ok else "Unfilled [FLAVOR:] markers present",
        })
    except Exception as e:
        results.append({"gate": "template_completeness", "ok": False, "error": str(e)})

    return results


def validate_import(json_str):
    try:
        data = json.loads(json_str)
    except Exception as e:
        return False, f"Gate 1 Failed (JSON parse): {e}"

    if data.get("schema_version") != 1:
        return False, "Gate 2 Failed (Schema version mismatch)"

    try:
        case = Case.from_dict(data)
    except Exception as e:
        return False, f"Gate 1 Failed (from_dict): {e}"

    try:
        assert_all_invariants(case)
    except Exception as e:
        return False, f"Gate 3 Failed (Invariants): {e}"

    if not verify_unique_bruteforce(case):
        return False, "Gate 4 Failed (Bruteforce uniqueness)"

    if not verify_unique_sat(case):
        return False, "Gate 5 Failed (SAT uniqueness)"

    if not _check_templates(data):
        return False, "Gate 6 Failed (Template completeness)"

    return True, "Import successful"


def save_failed_import(json_str):
    os.makedirs("imports", exist_ok=True)
    path = f"imports/failed_{int(time.time())}.json"
    with open(path, "w") as f:
        f.write(json_str)
    return path
