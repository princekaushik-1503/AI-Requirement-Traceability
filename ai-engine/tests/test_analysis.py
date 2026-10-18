
import unittest

from drift.drift_detector import detect_requirement_drift
from impact.impact_analyzer import analyze_impact


class TestRequirementAnalysis(unittest.TestCase):

    def test_detect_added_otp(self):
        old_req = "User can login using email and password"
        new_req = "User can login using email, password and OTP"

        result = detect_requirement_drift(old_req, new_req)

        self.assertEqual(result["added_terms"], ["otp"])
        self.assertEqual(result["removed_terms"], [])

    def test_detect_removed_term(self):
        old_req = "User can login using email and password"
        new_req = "User can login using email"

        result = detect_requirement_drift(old_req, new_req)

        self.assertIn("password", result["removed_terms"])

    def test_detect_affected_component(self):
        components = {
            "OTPService": "Generates and verifies a one-time password",
            "ProductService": "Filters products by category"
        }

        tests = {
            "Test_Login": "Verify login using email and password"
        }

        result = analyze_impact(
            {"otp"}, components, tests
        )

        self.assertEqual(
            result["affected_components"], ["OTPService"]
        )
        self.assertTrue(result["missing_test"])
        self.assertEqual(result["risk_score"], 80)
        self.assertEqual(result["risk_level"], "High")

    
    def test_unrelated_component_not_affected(self):
        components = {
            "OTPService": "Generates and verifies a one-time password",
            "ProductService": "Filters products by category"
        }

        tests = {
            "Test_OTP_Verification": "Verify user identity using OTP"
        }

        result = analyze_impact(
            {"otp"}, components, tests
        )

        self.assertIn(
            "OTPService",
            result["affected_components"]
        )
        self.assertNotIn(
            "ProductService",
            result["affected_components"]
        )

    
    def test_missing_test_detected(self):
        components = {
            "OTPService": "Generates and verifies a one-time password"
        }

        tests = {
            "Test_Products": "Verify product filtering by category"
        }

        result = analyze_impact(
            {"otp"}, components, tests
        )

        self.assertTrue(result["missing_test"])

    
    def test_otp_removal_does_not_affect_product_service(self):
        from main import analyze_requirement_change

        result = analyze_requirement_change(
            "User can login using email, password and OTP",
            "User can login using email and password"
        )

        self.assertNotIn(
            "ProductService",
            result["impact"]["affected_components"]
        )

    
    def test_facial_recognition_missing_test_detected(self):
        from main import analyze_requirement_change

        result = analyze_requirement_change(
            "User can login using email and password",
            "User can login using email, password and facial recognition"
        )

        self.assertTrue(result["impact"]["missing_test"])
        self.assertEqual(
            result["impact"]["related_tests"],
            []
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
