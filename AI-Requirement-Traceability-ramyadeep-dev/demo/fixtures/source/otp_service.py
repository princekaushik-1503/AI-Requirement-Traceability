"""Illustrative OTP service used as static-analysis demo input."""

import secrets
import time


class OtpService:
    def __init__(self) -> None:
        self._challenges: dict[str, tuple[str, float]] = {}

    def issue(self, account: str) -> str:
        code = f"{secrets.randbelow(1_000_000):06d}"
        self._challenges[account] = (code, time.time() + 300)
        return code

    def verify(self, account: str, candidate: str) -> bool:
        challenge = self._challenges.pop(account, None)
        return (
            challenge is not None
            and time.time() < challenge[1]
            and secrets.compare_digest(challenge[0], candidate)
        )
