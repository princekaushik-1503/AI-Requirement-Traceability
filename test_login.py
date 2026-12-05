
def test_authenticate_user_with_valid_credentials():
    """Verify login succeeds when email and password are provided."""
    assert authenticate_user("user@example.com", "valid_password") is True


def test_authenticate_user_without_password():
    """Verify login fails when password is missing."""
    assert authenticate_user("user@example.com", "") is False
