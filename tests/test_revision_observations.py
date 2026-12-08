from datetime import datetime, timezone

import pytest

from analyst.domain.channel import Content, DeleteObservation, EditObservation, Photo

NAIVE = datetime(2026, 1, 5, 20, 21, 32)


def test_edit_with_a_naive_time_is_refused() -> None:
    with pytest.raises(ValueError, match="EditObservation"):
        EditObservation("channel", 1, NAIVE, Content("text", None))


def test_delete_with_a_naive_time_is_refused() -> None:
    with pytest.raises(ValueError, match="DeleteObservation"):
        DeleteObservation("channel", 1, NAIVE)


def test_edit_keeps_the_content_it_was_given() -> None:
    content = Content("new text", Photo("photos/a.jpg"))

    edit = EditObservation("channel", 1, NAIVE.replace(tzinfo=timezone.utc), content)

    assert edit.content == content
