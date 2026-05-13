"""Tests for media processor service."""

import os
import pytest
from unittest.mock import patch, MagicMock
from apps.documents.services.media_processor import (
    transcribe_audio,
    extract_audio_from_video,
    group_segments_into_topics,
    get_file_type,
    process_media,
)


class TestGetFileType:
    def test_pdf(self):
        assert get_file_type("doc.pdf") == "pdf"
        assert get_file_type("DOC.PDF") == "pdf"

    def test_audio(self):
        assert get_file_type("song.mp3") == "audio"
        assert get_file_type("audio.wav") == "audio"
        assert get_file_type("file.flac") == "audio"
        assert get_file_type("file.ogg") == "audio"
        assert get_file_type("file.m4a") == "audio"

    def test_video(self):
        assert get_file_type("video.mp4") == "video"
        assert get_file_type("movie.mkv") == "video"
        assert get_file_type("clip.webm") == "video"
        assert get_file_type("vid.avi") == "video"
        assert get_file_type("mov.mov") == "video"

    def test_unknown(self):
        assert get_file_type("file.txt") is None
        assert get_file_type("file.doc") is None
        assert get_file_type("file") is None


class TestGroupSegments:
    def test_group_basic(self):
        segments = [
            {"id": i, "start": i * 10.0, "end": (i + 1) * 10.0, "text": f"Segment {i}"}
            for i in range(10)
        ]
        topics = group_segments_into_topics(segments, group_size=5)
        assert len(topics) == 2
        assert topics[0]["start"] == 0.0
        assert topics[0]["end"] == 50.0
        assert "Segment 0" in topics[0]["text"]

    def test_group_empty(self):
        assert group_segments_into_topics([]) == []

    def test_group_single_segment(self):
        segments = [{"id": 0, "start": 0.0, "end": 5.0, "text": "Hello"}]
        topics = group_segments_into_topics(segments, group_size=5)
        assert len(topics) == 1
        assert topics[0]["text"] == "Hello"

    def test_group_custom_size(self):
        segments = [
            {"id": i, "start": float(i), "end": float(i + 1), "text": f"S{i}"}
            for i in range(12)
        ]
        topics = group_segments_into_topics(segments, group_size=3)
        assert len(topics) == 4


class TestTranscribeAudio:
    @patch("apps.documents.services.media_processor._get_whisper_model")
    def test_transcribe_success(self, mock_get_model):
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {
            "text": "Hello world",
            "language": "en",
            "segments": [
                {
                    "id": 0,
                    "start": 0.0,
                    "end": 2.5,
                    "text": "Hello world",
                    "words": [
                        {"word": "Hello", "start": 0.0, "end": 0.8},
                        {"word": "world", "start": 0.9, "end": 2.5},
                    ],
                }
            ],
        }
        mock_get_model.return_value = mock_model

        result = transcribe_audio("test.mp3", is_video=False)
        assert result["text"] == "Hello world"
        assert result["language"] == "en"
        assert len(result["segments"]) == 1
        assert result["segments"][0]["start"] == 0.0
        assert len(result["segments"][0]["words"]) == 2

    @patch("apps.documents.services.media_processor._get_whisper_model")
    def test_transcribe_empty_result(self, mock_get_model):
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {
            "text": "",
            "language": "en",
            "segments": [],
        }
        mock_get_model.return_value = mock_model

        result = transcribe_audio("silent.mp3")
        assert result["text"] == ""
        assert result["segments"] == []
        assert result["duration"] == 0

    @patch("apps.documents.services.media_processor.extract_audio_from_video")
    @patch("apps.documents.services.media_processor._get_whisper_model")
    def test_transcribe_video(self, mock_get_model, mock_extract):
        mock_extract.return_value = "/tmp/audio.wav"
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {
            "text": "Video content",
            "language": "en",
            "segments": [{"id": 0, "start": 0, "end": 3, "text": "Video content", "words": []}],
        }
        mock_get_model.return_value = mock_model

        with patch("os.path.exists", return_value=True), \
             patch("os.remove"):
            result = transcribe_audio("video.mp4", is_video=True)
            assert result["text"] == "Video content"
            mock_extract.assert_called_once()


class TestExtractAudioFromVideo:
    @patch("subprocess.run")
    def test_extract_success(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        result = extract_audio_from_video("video.mp4")
        assert result.endswith(".wav")
        mock_run.assert_called_once()

    @patch("subprocess.run")
    def test_extract_failure(self, mock_run):
        from subprocess import CalledProcessError
        mock_run.side_effect = CalledProcessError(1, "ffmpeg", stderr="Error")
        with pytest.raises(ValueError, match="Failed to extract"):
            extract_audio_from_video("bad_video.mp4")


class TestProcessMedia:
    @patch("apps.documents.services.media_processor.transcribe_audio")
    @patch("apps.documents.services.media_processor.group_segments_into_topics")
    def test_process_media_audio(self, mock_group, mock_transcribe):
        mock_transcribe.return_value = {
            "text": "Hello world test content " * 50,
            "segments": [{"id": 0, "start": 0, "end": 5, "text": "Hello world"}],
            "language": "en",
            "duration": 5.0,
        }
        mock_group.return_value = [{"start": 0, "end": 5, "text": "Hello world"}]

        result = process_media("test.mp3", "doc1", is_video=False)
        assert "full_text" in result
        assert "segments" in result
        assert "topics" in result
        assert "chunks" in result
        assert result["language"] == "en"
