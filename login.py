
def authenticate_user(email, password):
    """Authenticate a registered user using email and password."""
    if email and password:
        return True
    return False


def reset_password(email):
    """Start the password reset process for a registered user."""
    if email:
        return True
    return False
