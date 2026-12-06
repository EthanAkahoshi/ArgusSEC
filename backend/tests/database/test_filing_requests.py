import pytest

from app.database.filings import DAILY_LIMIT_PER_USER, MAX_ACTIVE, refusal

FREE = {"stored": False, "being_added": False, "active": 0, "today": 0}


def refused(**changes):
    result = refusal("TSLA", 2023, **{**FREE, **changes})
    return result and (result.status_code, str(result))


def test_a_new_filing_with_room_is_accepted():
    assert refused() is None
    assert refused(active=MAX_ACTIVE - 1, today=DAILY_LIMIT_PER_USER - 1) is None


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"stored": True}, (409, "TSLA FY2023 is already in the filings.")),
        ({"being_added": True}, (409, "TSLA FY2023 is already being added.")),
        ({"active": MAX_ACTIVE}, (429, "Several filings are being added already. Try again in a few minutes.")),
        ({"today": DAILY_LIMIT_PER_USER}, (429, "You can add 5 filings a day. Try again tomorrow.")),
    ],
)
def test_duplicates_and_caps_are_refused(changes, expected):
    assert refused(**changes) == expected


def test_a_duplicate_is_reported_before_a_full_queue():
    assert refused(stored=True, active=MAX_ACTIVE, today=DAILY_LIMIT_PER_USER)[0] == 409
