"""Tests for role detection and email generation helpers."""
import pytest
from app.services.email_gen import detect_role


class TestDetectRole:
    def test_ceo_titles(self):
        assert detect_role("CEO") == "CEO"
        assert detect_role("Chief Executive Officer") == "CEO"
        assert detect_role("Founder") == "CEO"
        assert detect_role("Co-Founder") == "CEO"
        assert detect_role("Founder & CEO") == "CEO"
        assert detect_role("President") == "CEO"
        assert detect_role("Owner") == "CEO"
        assert detect_role("Managing Director") == "CEO"

    def test_cto_titles(self):
        assert detect_role("CTO") == "CTO"
        assert detect_role("Chief Technology Officer") == "CTO"
        assert detect_role("VP of Engineering") == "CTO"
        assert detect_role("VP Engineering") == "CTO"
        assert detect_role("Head of Engineering") == "CTO"
        assert detect_role("Director of Engineering") == "CTO"
        assert detect_role("Engineering Director") == "CTO"

    def test_hr_titles(self):
        assert detect_role("HR Director") == "HR"
        assert detect_role("Head of HR") == "HR"
        assert detect_role("Recruiter") == "HR"
        assert detect_role("Technical Recruiter") == "HR"
        assert detect_role("Chief People Officer") == "HR"
        assert detect_role("Head of People & Talent") == "HR"
        assert detect_role("People Operations Manager") == "HR"
        assert detect_role("Talent Acquisition Lead") == "HR"

    def test_general_titles(self):
        assert detect_role("Director of Product") == "General"
        assert detect_role("Software Engineer") == "General"
        assert detect_role("Product Manager") == "General"
        assert detect_role("Marketing Director") == "General"

    def test_edge_cases(self):
        assert detect_role(None) == "General"
        assert detect_role("") == "General"

    def test_no_substring_false_positives(self):
        # "cto" must not match "director" (substring "cto" in "dire**cto**r")
        assert detect_role("Director") == "General"
        assert detect_role("Marketing Director") == "General"
        # "hr" must not match random words containing those letters
        assert detect_role("Share Holder") == "General"
