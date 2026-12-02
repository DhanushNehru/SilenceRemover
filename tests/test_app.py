import pytest

from app import compute_non_silent_intervals, parse_silence_output


@pytest.mark.parametrize(
    "silences, total_duration, padding, expected_intervals",
    [
        ([(0, 1), (2, 3)], 5, 0.5, [(0.5, 2.5), (2.5, 5)]),
        ([(0, 2), (4, 5)], 6, 1, [(1, 5), (4, 6)]),
        ([], 4, 0.2, [(0, 4)]),
        ([(3, 5)], 5, 0.1, [(0, 3.1)]),
        ([(2, 3)], 5, 0.1, [(0, 2.1), (2.9, 5)]),

        # Adjacent silences
        (
            [(2, 3), (3, 4)],
            5,
            0.1,
            [(0, 2.1), (2.9, 3.1), (3.9, 5)],
        ),

        # Padding larger than silence duration
        ([(2, 2.2)], 5, 0.5, [(0, 2.2), (2, 5)]),
    ],
)
def test_compute_non_silent_intervals(
    silences, total_duration, padding, expected_intervals
):
    assert compute_non_silent_intervals(
        silences, total_duration, padding
    ) == expected_intervals


def test_parse_normal_silence():
    output = """
    silence_start: 1.5
    silence_end: 3.0 | silence_duration: 1.5
    """
    assert parse_silence_output(output) == [(1.5, 3.0)]


def test_parse_multiple_silences():
    output = """
    silence_start: 1.0
    silence_end: 2.0
    silence_start: 4.0
    silence_end: 5.0
    """
    assert parse_silence_output(output) == [(1.0, 2.0), (4.0, 5.0)]


def test_parse_unmatched_silence_start():
    output = "silence_start: 3.5"
    assert parse_silence_output(output, duration=6.0) == [(3.5, 6.0)]


def test_parse_empty_output():
    assert parse_silence_output("") == []