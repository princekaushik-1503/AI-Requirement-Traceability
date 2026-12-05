import json
from impact.code_parser import extract_code_components
from pathlib import Path

from drift.drift_detector import detect_requirement_drift
from impact.impact_analyzer import analyze_impact
from requirements.requirement_processor import normalize_terms

# Project data folder ka path
DATA_DIR = Path(__file__).parent / "data"


def load_json(filename):
    """Load project data from a JSON file."""
    file_path = DATA_DIR / filename

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def analyze_requirement_change(
    old_requirement,
    new_requirement,
    code_components=None,
    test_cases=None,
):
    """Analyze a requirement change.

    code_components: {component_name: description}. If None, the bundled
    sample file (app_source.py) is used.
    test_cases: {test_name: description}. If None, the bundled sample
    data/test_cases.json is used.
    """
    # Step 1: Detect requirement changes
    drift = detect_requirement_drift(
        old_requirement, new_requirement
    )

    # Step 2: Use the supplied project data, else fall back to sample data
    if code_components is None:
        code_components = extract_code_components(
            Path(__file__).parent / "app_source.py"
        )

    if test_cases is None:
        test_cases = load_json("test_cases.json")

    # Step 3: Analyze impact
    new_terms = set(
        normalize_terms(new_requirement)
        - normalize_terms(old_requirement)
    )

    impact = analyze_impact(
        new_terms,
        code_components,
        test_cases,
        old_requirement=old_requirement,
        new_requirement=new_requirement
    )

    return {
        "drift": drift,
        "impact": impact
    }


if __name__ == "__main__":
    old_req = "User can login using email and password"
    new_req = "User can login using email, password and OTP"

    report = analyze_requirement_change(old_req, new_req)

    print("INTELLIGENT REQUIREMENT ANALYSIS")
    print("=" * 40)
    print("Drift report:", report["drift"])
    print("Impact report:", report["impact"])
    print("Component evidence:", report["impact"]["component_evidence"])
