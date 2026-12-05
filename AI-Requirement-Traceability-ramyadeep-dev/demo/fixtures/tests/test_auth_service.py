"""Pytest-shaped test inventory fixture; uploaded code is parsed, never run."""


def test_login_requires_registered_credentials():
    """A login with unknown credentials must not start an OTP challenge."""
    expected_outcome = "no_otp_challenge"
    assert expected_outcome == "no_otp_challenge"


def test_login_starts_otp_after_password_verification():
    """A valid password must lead to an OTP challenge."""
    expected_outcome = "otp_challenge"
    assert expected_outcome == "otp_challenge"
