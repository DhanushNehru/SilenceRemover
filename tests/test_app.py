from unittest.mock import patch

import pytest

from app import compute_non_silent_intervals, detect_silences, parse_silence_output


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


def test_parse_ffmpeg_log_prefixes_and_crlf():
    output = (
        "[silencedetect @ 0x1234] silence_start: 0\r\n"
        "[silencedetect @ 0x1234] silence_end: 1.25 | "
        "silence_duration: 1.25\r\n"
        "[silencedetect @ 0x1234] silence_start: 4.5\r\n"
        "[silencedetect @ 0x1234] silence_end: 5.75 | "
        "silence_duration: 1.25\r\n"
    )

    assert parse_silence_output(output) == [(0.0, 1.25), (4.5, 5.75)]


def test_detect_silences_probes_duration_for_trailing_start():
    ffmpeg_output = (
        "[silencedetect @ 0x1234] silence_start: 9.25\r\n"
    )

    with patch("app.subprocess.run") as mock_run, patch(
        "app.get_video_duration", return_value=12.5
    ) as mock_duration:
        mock_run.return_value.stderr = ffmpeg_output
        silences = detect_silences("input.mp4", threshold=-35, min_duration=0.75)

    assert silences == [(9.25, 12.5)]
    mock_duration.assert_called_once_with("input.mp4")
    command = mock_run.call_args.args[0]
    assert command[:4] == ["ffmpeg", "-i", "input.mp4", "-af"]
    assert command[4] == "silencedetect=noise=-35dB:d=0.75"


def test_detect_silences_does_not_probe_duration_for_closed_silence():
    ffmpeg_output = (
        "[silencedetect @ 0x1234] silence_start: 1.0\r\n"
        "[silencedetect @ 0x1234] silence_end: 2.0 | "
        "silence_duration: 1.0\r\n"
    )

    with patch("app.subprocess.run") as mock_run, patch(
        "app.get_video_duration"
    ) as mock_duration:
        mock_run.return_value.stderr = ffmpeg_output
        silences = detect_silences("input.mp4")

    assert silences == [(1.0, 2.0)]
    mock_duration.assert_not_called()