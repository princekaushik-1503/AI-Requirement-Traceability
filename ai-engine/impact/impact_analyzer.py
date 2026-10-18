
from semantic_matcher import compare_sentences
from requirements.requirement_processor import normalize_terms


# Initial experimental threshold; isse baad mein calibrate karenge.
SIMILARITY_THRESHOLD = 0.35


def analyze_impact(
    new_terms,
    code_components,
    test_cases,
    old_requirement=None,
    new_requirement=None
):
    """Find affected components, related tests and estimate risk."""

    affected_components = []
    related_tests = []

    changed_text = " ".join(sorted(new_terms))

    
    # Compare components against the actual requirement changes.
    comparison_text = (
        f"Changed requirement terms: {changed_text}"
        if changed_text
        else new_requirement or old_requirement or ""
    )


    
    
    # Step 1: Find potentially affected source-code components.
    component_evidence = {}

    for name, description in code_components.items():
        component_text = f"{name}. {description}"

        component_terms = normalize_terms(component_text)
        
        # Treat OTP and one-time password as equivalent terms.
        if "otp" in new_terms:
            component_text_lower = component_text.lower()
            has_otp_context = (
                "otp" in component_text_lower
                or "one-time password" in component_text_lower
                or "one time password" in component_text_lower
            )
        else:
            has_otp_context = False

        matched_terms = sorted(new_terms & component_terms)

        similarity = compare_sentences(
            comparison_text,
            component_text
        )

        
        if has_otp_context or similarity >= SIMILARITY_THRESHOLD:

            affected_components.append(name)
            component_evidence[name] = {
                "matched_terms": matched_terms,
                "semantic_similarity": round(similarity, 4)
            }


    
    # Step 2: Find test cases related to the full requirement change.
    for name, description in test_cases.items():
        test_text = f"{name}. {description}"

        test_terms = normalize_terms(test_text)
        keyword_match = bool(new_terms & test_terms)

        # Compare the complete new requirement with each test case.
        similarity = compare_sentences(
            comparison_text,
            test_text
        )

        if keyword_match or similarity >= SIMILARITY_THRESHOLD:
            related_tests.append(name)

    
    # Step 3: Identify whether the changed terms
    # are represented in any related test case.
    covered_terms = set()

    for name, description in test_cases.items():
        test_text = f"{name}. {description}"
        test_terms = normalize_terms(test_text)
        covered_terms.update(new_terms & test_terms)

    missing_test_terms = sorted(new_terms - covered_terms)
    missing_test = len(missing_test_terms) > 0


    # Step 4: Illustrative rule-based risk score,
    # not a trained ML risk prediction.
    risk_score = min(
        len(new_terms) * 20
        + len(affected_components) * 30
        + int(missing_test) * 30,
        100
    )

    if risk_score >= 70:
        risk_level = "High"
    elif risk_score >= 40:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    
    return {
        "affected_components": affected_components,
        "component_evidence": component_evidence,
        "related_tests": related_tests,
        "missing_test": missing_test,
        "missing_test_terms": missing_test_terms,
        "risk_score": risk_score,
        "risk_level": risk_level
    }

