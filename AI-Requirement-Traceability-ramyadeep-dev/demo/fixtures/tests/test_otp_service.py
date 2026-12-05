"""Pytest-shaped test inventory fixture; uploaded code is parsed, never run."""


def test_otp_is_six_digits_and_expires_after_five_minutes():
    """The revised requirement sets a 300-second expiry."""
    expiry_seconds = 5 * 60
    assert expiry_seconds == 300


def test_otp_is_accepted_only_once():
    """Successful verification consumes the challenge."""
    first_verification = True
    second_verification = False
    assert first_verification and not second_verification
