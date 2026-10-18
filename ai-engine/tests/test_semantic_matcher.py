
import unittest

from semantic_matcher import compare_sentences


class TestSemanticMatcher(unittest.TestCase):

    def test_similar_password_requirements(self):
        score = compare_sentences(
            "User can reset their password.",
            "The system allows customers to change a forgotten password."
        )
        self.assertGreater(score, 0.50)

    def test_unrelated_requirements(self):
        score = compare_sentences(
            "User can login using OTP.",
            "Products can be filtered by category."
        )
        self.assertLess(score, 0.30)

    
    def test_similar_otp_requirements(self):
        score = compare_sentences(
            "User can login using OTP.",
            "User identity is verified using a one-time code."
        )
        self.assertGreater(score, 0.30)


if __name__ == "__main__":
    unittest.main()
