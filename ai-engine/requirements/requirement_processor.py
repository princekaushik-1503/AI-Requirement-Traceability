# Module 1: Requirement Text Preprocessing
# Objective: Requirement ke text ko lowercase karna aur words extract karna, taaki aage AI matching mein use ho sake.




import re


def clean_requirement(text):
    """Normalize login requirements involving email, password and OTP."""
    text = text.lower().strip()
    text = re.sub(r"\bone[- ]time passwords?\b", "otp", text)
    return text



def extract_terms(text):
    """Extract meaningful terms related to requirement changes."""
    stop_words = {
        "a", "an", "the", "and", "or", "to", "of", "in",
        "is", "are", "was", "were", "be", "been", "being",
        "can", "shall", "will", "using", "with", "for",
        "user", "users", "system"
    }

    terms = set(re.findall(r"\b[a-zA-Z]+\b", text.lower()))
    return terms - stop_words



def normalize_terms(text):
    """Normalize requirement terms for login and OTP analysis."""
    cleaned_text = clean_requirement(text)
    return extract_terms(cleaned_text)


if __name__ == "__main__":
    requirement1 = "User can login using email and OTP"
    requirement2 = "User can login using email and one-time password"

    print("Requirement 1 terms:", sorted(normalize_terms(requirement1)))
    print("Requirement 2 terms:", sorted(normalize_terms(requirement2)))
    print("Same normalized terms:",
          normalize_terms(requirement1) == normalize_terms(requirement2))
