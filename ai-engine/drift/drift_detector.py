
from requirements.requirement_processor import normalize_terms


def detect_requirement_drift(old_requirement, new_requirement):
    """Detect terms added to or removed from a requirement."""

    old_terms = normalize_terms(old_requirement)
    new_terms = normalize_terms(new_requirement)

    added_terms = new_terms - old_terms
    removed_terms = old_terms - new_terms

    return {
        "added_terms": sorted(added_terms),
        "removed_terms": sorted(removed_terms)
    }


if __name__ == "__main__":
    old_requirement = "User can login using email and password"
    new_requirement = "User can login using email, password and OTP"

    result = detect_requirement_drift(
        old_requirement,
        new_requirement
    )

    print("REQUIREMENT DRIFT REPORT")
    print("-" * 30)
    print("Added terms:", result["added_terms"])
    print("Removed terms:", result["removed_terms"])
