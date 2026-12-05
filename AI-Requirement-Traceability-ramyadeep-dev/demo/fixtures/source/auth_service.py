"""Illustrative login service used as static-analysis demo input."""

from .otp_service import OtpService


class CredentialStore:
    def __init__(self, credentials: dict[str, str]) -> None:
        self._credentials = credentials

    def verify(self, email: str, password: str) -> bool:
        return self._credentials.get(email) == password


class LoginService:
    def __init__(self, credential_store: CredentialStore, otp_service: OtpService) -> None:
        self._credential_store = credential_store
        self._otp_service = otp_service

    def authenticate(self, email: str, password: str) -> str | None:
        if not self._credential_store.verify(email, password):
            return None
        return self._otp_service.issue(email)
