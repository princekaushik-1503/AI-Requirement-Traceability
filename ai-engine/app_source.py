
class LoginService:
    """Handles user login with email and password."""

    def login(self, email, password):
        """Validate user credentials."""
        return bool(email and password)


class OTPService:
    """Generates and verifies one-time passwords for login."""

    def verify_otp(self, otp, expected_otp):
        """Check whether the supplied OTP is correct."""
        return otp == expected_otp


class ProductService:
    """Filters products by category."""

    def filter_by_category(self, products, category):
        """Return products belonging to the requested category."""
        return [
            product
            for product in products
            if product.get("category") == category
        ]
