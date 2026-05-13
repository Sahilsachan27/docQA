
import os
import logging
import tempfile
import subprocess
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# Lazy-load whisper model to avoid import time overhead
_whisper_model = None


def _get_whisper_model():
    """Lazy-load and cache the Whisper model."""
    global _whisper_model
    if _whisper_model is None:
        import whisper
        from django.conf import settings
        model_name = getattr(settings, "WHISPER_MODEL", "base")
        logger.info(f"Loading Whisper model: {model_name}")
        _whisper_model = whisper.load_model(model_name)
    return _whisper_model


def extract_audio_from_video(video_path: str) -> str:
    """
    Extract audio track from a video file using ffmpeg.

    Args:
        video_path: Path to the video file.

    Returns:
        Path to the extracted WAV audio file.
    """
    audio_path = tempfile.mktemp(suffix=".wav")
    try:
        subprocess.run(
            [
                "ffmpeg", "-i", video_path,
                "-vn",  # No video
                "-acodec", "pcm_s16le",  # WAV format
                "-ar", "16000",  # 16kHz sample rate (optimal for Whisper)
                "-ac", "1",  # Mono
                "-y",  # Overwrite
                audio_path,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        logger.info(f"Extracted audio from video: {audio_path}")
        return audio_path
    except subprocess.CalledProcessError as e:
        logger.error(f"ffmpeg error: {e.stderr}")
        raise ValueError(f"Failed to extract audio from video: {e.stderr}")


def transcribe_audio(file_path: str, is_video: bool = False) -> Dict:
    """
    Transcribe an audio/video file using Whisper.

    Args:
        file_path: Path to the audio or video file.
        is_video: If True, extract audio from video first.

    Returns:
        Dict with 'text', 'segments', and 'language'.
    """
    audio_path = file_path
    temp_audio = None

    try:
        # Extract audio from video if needed
        if is_video:
            audio_path = extract_audio_from_video(file_path)
            temp_audio = audio_path

        # Load model and transcribe
        model = _get_whisper_model()
        result = model.transcribe(
            audio_path,
            word_timestamps=True,
            verbose=False,
        )

        # Process segments with timestamps
        segments = []
        for seg in result.get("segments", []):
            segment_data = {
                "id": seg.get("id", 0),
                "start": round(seg.get("start", 0), 2),
                "end": round(seg.get("end", 0), 2),
                "text": seg.get("text", "").strip(),
            }

            # Include word-level timestamps if available
            words = []
            for word in seg.get("words", []):
                words.append({
                    "word": word.get("word", "").strip(),
                    "start": round(word.get("start", 0), 2),
                    "end": round(word.get("end", 0), 2),
                })
            segment_data["words"] = words
            segments.append(segment_data)

        transcript = {
            "text": result.get("text", "").strip(),
            "segments": segments,
            "language": result.get("language", "unknown"),
            "duration": segments[-1]["end"] if segments else 0,
        }

        logger.info(
            f"Transcribed {transcript['duration']:.1f}s of audio, "
            f"{len(segments)} segments, language: {transcript['language']}"
        )
        return transcript

    finally:
        # Clean up temp audio file
        if temp_audio and os.path.exists(temp_audio):
            os.remove(temp_audio)


def group_segments_into_topics(segments: List[Dict], group_size: int = 5) -> List[Dict]:
    """
    Group transcript segments into topic blocks for easier navigation.

    Args:
        segments: List of transcript segments.
        group_size: Number of segments per topic group.

    Returns:
        List of topic groups with combined text and time range.
    """
    if not segments:
        return []

    topics = []
    for i in range(0, len(segments), group_size):
        group = segments[i:i + group_size]
        combined_text = " ".join(seg["text"] for seg in group)
        topic = {
            "start": group[0]["start"],
            "end": group[-1]["end"],
            "text": combined_text.strip(),
            "segment_ids": [seg["id"] for seg in group],
        }
        topics.append(topic)

    return topics


def get_file_type(filename: str) -> Optional[str]:
    """
    Determine if a file is audio, video, or PDF based on extension.

    Returns:
        'pdf', 'audio', 'video', or None.
    """
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        return "pdf"
    elif ext in (".mp3", ".wav", ".flac", ".ogg", ".m4a", ".wma", ".aac"):
        return "audio"
    elif ext in (".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv", ".flv"):
        return "video"
    return None


def process_media(file_path: str, doc_id: str, is_video: bool = False) -> Dict:
    """
    Full media processing pipeline: transcribe → group into topics → prepare chunks.

    Args:
        file_path: Path to the media file.
        doc_id: Document ID for metadata.
        is_video: Whether the file is a video.

    Returns:
        Dict with transcript data, topics, and text chunks for indexing.
    """
    transcript = transcribe_audio(file_path, is_video=is_video)
    topics = group_segments_into_topics(transcript["segments"])

    # Create text chunks for vector indexing (using segment text)
    from apps.documents.services.pdf_processor import split_text_into_chunks
    chunks = split_text_into_chunks(
        transcript["text"],
        metadata={
            "doc_id": doc_id,
            "source": "media",
            "media_type": "video" if is_video else "audio",
        }
    )

    return {
        "full_text": transcript["text"],
        "segments": transcript["segments"],
        "topics": topics,
        "language": transcript["language"],
        "duration": transcript["duration"],
        "chunks": chunks,
    }
