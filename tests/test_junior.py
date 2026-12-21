"""Tests for the rule that decides if an ad is a junior job."""

import pytest

from load_to_db import is_junior


@pytest.mark.parametrize("headline, experience_required, expected", [
    ("Junior Data Engineer", True, True),             # the headline says junior
    ("Trainee inom data & analys", True, True),
    ("Data Engineer – nyexaminerad", None, True),
    ("Graduate Programme Data", True, True),
    ("Dataanalytiker", False, True),                  # no experience required
    ("Dataanalytiker", True, False),                  # experience required
    ("Dataanalytiker", None, False),                  # not stated -> not junior
    ("Senior Data Engineer", False, False),           # senior wins over "no experience"
    ("Lead Data Engineer", False, False),
    ("Data Architect", False, False),
    ("Senior/Junior Data Engineer", True, False),     # mixed -> treated as senior
    ("", None, False),
    (None, None, False),
])
def test_is_junior(headline, experience_required, expected):
    assert is_junior(headline, experience_required) is expected
