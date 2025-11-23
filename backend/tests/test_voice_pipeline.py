"""
Comprehensive tests for WENDI Core Vision voice processing pipeline.

Tests cover:
- WhisperProcessor with mocked API calls
- SessionManager with full session lifecycle
- PrivacyHandler with deletion verification
- End-to-end integration scenarios
"""

import pytest
from unittest.mock import Mock, patch, mock_open, MagicMock
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import os

from backend.voice.whisper_processor import (
    WhisperProcessor,
    TranscriptSegment,
    TranscriptionResult
)
from backend.voice.session_manager import (
    SessionManager,
    VoiceSession,
    AudioSegment,
    SessionStatus
)
from backend.voice.privacy_handler import (
    PrivacyHandler,
    RetentionPolicy,
    DataType
)


# ============================================================================
# WhisperProcessor Tests
# ============================================================================

class TestWhisperProcessor:
    """Test suite for WhisperProcessor"""

    def test_initialization(self):
        """Test processor initialization"""
        processor = WhisperProcessor(
            api_key="test_key",
            model="whisper-1",
            backend="openai"
        )

        assert processor.api_key == "test_key"
        assert processor.model == "whisper-1"
        assert processor.backend == "openai"

    def test_initialization_from_env(self):
        """Test API key from environment variable"""
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'env_key'}):
            processor = WhisperProcessor()
            assert processor.api_key == "env_key"

    def test_compute_audio_hash(self):
        """Test audio hash computation"""
        processor = WhisperProcessor(api_key="test")
        audio_data = b"test audio content"

        hash1 = processor._compute_audio_hash(audio_data)
        hash2 = processor._compute_audio_hash(audio_data)

        # Same content should produce same hash
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA256 produces 64 char hex string

        # Different content should produce different hash
        hash3 = processor._compute_audio_hash(b"different content")
        assert hash1 != hash3

    @patch('backend.voice.whisper_processor.openai')
    def test_transcribe_openai_success(self, mock_openai_module):
        """Test successful OpenAI transcription"""
        # Mock OpenAI client and response
        mock_client = Mock()
        mock_openai_module.OpenAI.return_value = mock_client

        mock_response = Mock()
        mock_response.text = "This is a test transcription"
        mock_response.language = "en"
        mock_response.duration = 10.5
        mock_response.segments = [
            {
                "text": "This is a test",
                "start": 0.0,
                "end": 2.5
            },
            {
                "text": "transcription",
                "start": 2.5,
                "end": 5.0
            }
        ]

        mock_client.audio.transcriptions.create.return_value = mock_response

        # Create processor and test transcription
        processor = WhisperProcessor(api_key="test_key", backend="openai")

        # Create temporary audio file
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tmp.write(b"fake audio data")
            tmp_path = tmp.name

        try:
            result = processor.transcribe(tmp_path, response_format="verbose_json")

            assert isinstance(result, TranscriptionResult)
            assert result.text == "This is a test transcription"
            assert result.language == "en"
            assert result.duration == 10.5
            assert len(result.segments) == 2
            assert result.segments[0].text == "This is a test"
            assert result.segments[0].start == 0.0
            assert result.segments[0].end == 2.5
            assert result.audio_hash is not None

        finally:
            os.unlink(tmp_path)

    @patch('backend.voice.whisper_processor.openai')
    def test_transcribe_file_not_found(self, mock_openai_module):
        """Test transcription with non-existent file"""
        # Mock openai module to exist
        mock_openai_module.OpenAI = Mock()

        processor = WhisperProcessor(api_key="test_key", backend="openai")

        with pytest.raises(FileNotFoundError):
            processor.transcribe("/nonexistent/file.mp3")

    def test_transcribe_unsupported_backend(self):
        """Test transcription with unsupported backend"""
        processor = WhisperProcessor(api_key="test_key", backend="unsupported")

        with pytest.raises(ValueError, match="Unsupported backend"):
            processor.transcribe("test.mp3")

    def test_transcribe_local_not_implemented(self):
        """Test local backend raises NotImplementedError"""
        processor = WhisperProcessor(api_key="test_key", backend="local")

        with pytest.raises(NotImplementedError):
            processor.transcribe("test.mp3")

    def test_transcription_result_to_dict(self):
        """Test TranscriptionResult serialization"""
        segments = [
            TranscriptSegment(id=0, text="Hello", start=0.0, end=1.0),
            TranscriptSegment(id=1, text="World", start=1.0, end=2.0)
        ]

        result = TranscriptionResult(
            text="Hello World",
            segments=segments,
            language="en",
            duration=2.0,
            audio_hash="abc123"
        )

        result_dict = result.to_dict()

        assert result_dict['text'] == "Hello World"
        assert result_dict['language'] == "en"
        assert result_dict['duration'] == 2.0
        assert result_dict['audio_hash'] == "abc123"
        assert len(result_dict['segments']) == 2
        assert result_dict['segments'][0]['text'] == "Hello"


# ============================================================================
# SessionManager Tests
# ============================================================================

class TestSessionManager:
    """Test suite for SessionManager"""

    def test_initialization(self):
        """Test session manager initialization"""
        manager = SessionManager(max_session_hours=8.0)

        assert manager.max_session_hours == 8.0
        assert len(manager._sessions) == 0

    def test_start_session(self):
        """Test starting a new session"""
        manager = SessionManager()

        session_id = manager.start_session(
            user_id="user123",
            metadata={"device": "iOS"}
        )

        assert session_id is not None
        assert len(session_id) > 0

        session = manager.get_session(session_id)
        assert session.user_id == "user123"
        assert session.status == SessionStatus.ACTIVE
        assert session.metadata["device"] == "iOS"
        assert len(session.segments) == 0

    def test_append_audio_segment(self):
        """Test appending audio to session"""
        manager = SessionManager()
        session_id = manager.start_session(user_id="user123")

        segment_id = manager.append_audio(
            session_id=session_id,
            audio_reference="/path/to/audio1.mp3",
            transcript_text="Hello world",
            language="en",
            duration=5.0,
            audio_hash="abc123"
        )

        assert segment_id is not None

        session = manager.get_session(session_id)
        assert len(session.segments) == 1
        assert session.segments[0].transcript_text == "Hello world"
        assert session.segments[0].language == "en"
        assert session.segments[0].audio_hash == "abc123"

    def test_append_multiple_segments(self):
        """Test appending multiple audio segments"""
        manager = SessionManager()
        session_id = manager.start_session(user_id="user123")

        # Add 3 segments
        for i in range(3):
            manager.append_audio(
                session_id=session_id,
                audio_reference=f"/path/to/audio{i}.mp3",
                transcript_text=f"Segment {i}",
                duration=5.0
            )

        session = manager.get_session(session_id)
        assert len(session.segments) == 3
        assert session.segments[0].transcript_text == "Segment 0"
        assert session.segments[2].transcript_text == "Segment 2"

    def test_close_session(self):
        """Test closing a session"""
        manager = SessionManager()
        session_id = manager.start_session(user_id="user123")

        manager.append_audio(
            session_id=session_id,
            audio_reference="/path/to/audio.mp3",
            transcript_text="Test"
        )

        closed_session = manager.close_session(session_id)

        assert closed_session.status == SessionStatus.CLOSED
        assert closed_session.end_time is not None
        assert closed_session.end_time > closed_session.start_time

    def test_session_expiration(self):
        """Test session expiration after 8 hours"""
        manager = SessionManager(max_session_hours=8.0)
        session_id = manager.start_session(user_id="user123")

        session = manager.get_session(session_id)

        # Manually set start time to 9 hours ago
        session.start_time = datetime.utcnow() - timedelta(hours=9)

        # Should raise error when trying to append
        with pytest.raises(ValueError, match="expired"):
            manager.append_audio(
                session_id=session_id,
                audio_reference="/path/to/audio.mp3",
                transcript_text="Should fail"
            )

        # Session should be marked as expired
        assert session.status == SessionStatus.EXPIRED

    def test_get_session_summary(self):
        """Test session summary generation"""
        manager = SessionManager()
        session_id = manager.start_session(user_id="user123")

        # Add some segments
        manager.append_audio(
            session_id=session_id,
            audio_reference="/audio1.mp3",
            transcript_text="First segment",
            language="en",
            duration=5.0
        )

        manager.append_audio(
            session_id=session_id,
            audio_reference="/audio2.mp3",
            transcript_text="Second segment",
            language="en",
            duration=3.0
        )

        summary = manager.get_session_summary(session_id)

        assert summary['session_id'] == session_id
        assert summary['user_id'] == "user123"
        assert summary['total_segments'] == 2
        assert summary['total_audio_duration'] == 8.0
        assert "First segment Second segment" in summary['full_transcript']
        assert summary['languages'] == ["en"]

    def test_get_transcript_for_routing_full_session(self):
        """Test getting full session transcript for routing"""
        manager = SessionManager()
        session_id = manager.start_session(user_id="user123")

        manager.append_audio(
            session_id=session_id,
            audio_reference="/audio1.mp3",
            transcript_text="Hello",
            language="en"
        )

        manager.append_audio(
            session_id=session_id,
            audio_reference="/audio2.mp3",
            transcript_text="World",
            language="en"
        )

        routing_data = manager.get_transcript_for_routing(session_id)

        assert routing_data['text'] == "Hello World"
        assert routing_data['session_id'] == session_id
        assert routing_data['user_id'] == "user123"
        assert routing_data['language'] == "en"
        assert routing_data['total_segments'] == 2

    def test_get_transcript_for_routing_specific_segment(self):
        """Test getting specific segment transcript for routing"""
        manager = SessionManager()
        session_id = manager.start_session(user_id="user123")

        segment_id = manager.append_audio(
            session_id=session_id,
            audio_reference="/audio1.mp3",
            transcript_text="Specific segment text",
            language="en"
        )

        routing_data = manager.get_transcript_for_routing(
            session_id=session_id,
            segment_id=segment_id
        )

        assert routing_data['text'] == "Specific segment text"
        assert routing_data['segment_id'] == segment_id
        assert routing_data['language'] == "en"

    def test_cleanup_expired_sessions(self):
        """Test cleanup of expired sessions"""
        manager = SessionManager(max_session_hours=1.0)

        # Create active session
        active_id = manager.start_session(user_id="active_user")

        # Create expired session
        expired_id = manager.start_session(user_id="expired_user")
        expired_session = manager.get_session(expired_id)
        expired_session.start_time = datetime.utcnow() - timedelta(hours=2)

        # Run cleanup
        cleaned = manager.cleanup_expired_sessions()

        assert cleaned == 1
        assert manager.get_session(expired_id).status == SessionStatus.EXPIRED
        assert manager.get_session(active_id).status == SessionStatus.ACTIVE

    def test_session_not_found(self):
        """Test getting non-existent session"""
        manager = SessionManager()

        with pytest.raises(ValueError, match="not found"):
            manager.get_session("nonexistent_session_id")

    def test_session_to_dict(self):
        """Test session serialization"""
        manager = SessionManager()
        session_id = manager.start_session(user_id="user123")

        manager.append_audio(
            session_id=session_id,
            audio_reference="/audio.mp3",
            transcript_text="Test",
            duration=5.0
        )

        session = manager.get_session(session_id)
        session_dict = session.to_dict()

        assert session_dict['session_id'] == session_id
        assert session_dict['user_id'] == "user123"
        assert session_dict['status'] == "active"
        assert session_dict['total_segments'] == 1
        assert 'duration_hours' in session_dict


# ============================================================================
# PrivacyHandler Tests
# ============================================================================

class TestPrivacyHandler:
    """Test suite for PrivacyHandler"""

    def test_initialization(self):
        """Test privacy handler initialization"""
        handler = PrivacyHandler(
            default_audio_retention=RetentionPolicy.IMMEDIATE,
            default_transcript_retention=RetentionPolicy.SHORT_TERM
        )

        assert handler.default_audio_retention == RetentionPolicy.IMMEDIATE
        assert handler.default_transcript_retention == RetentionPolicy.SHORT_TERM

    def test_should_delete_audio_immediate(self):
        """Test immediate deletion policy for audio"""
        handler = PrivacyHandler(
            default_audio_retention=RetentionPolicy.IMMEDIATE
        )

        # Should always delete with immediate policy
        assert handler.should_delete_audio(datetime.utcnow())
        assert handler.should_delete_audio(datetime.utcnow() - timedelta(hours=1))

    def test_should_delete_audio_short_term(self):
        """Test short-term deletion policy"""
        handler = PrivacyHandler(
            default_audio_retention=RetentionPolicy.SHORT_TERM,
            short_term_hours=24
        )

        # Recent audio should not be deleted
        recent = datetime.utcnow() - timedelta(hours=1)
        assert not handler.should_delete_audio(recent)

        # Old audio should be deleted
        old = datetime.utcnow() - timedelta(hours=25)
        assert handler.should_delete_audio(old)

    def test_should_delete_transcript_medium_term(self):
        """Test medium-term deletion policy for transcripts"""
        handler = PrivacyHandler(
            default_transcript_retention=RetentionPolicy.MEDIUM_TERM,
            medium_term_days=7
        )

        # Recent transcript should not be deleted
        recent = datetime.utcnow() - timedelta(days=3)
        assert not handler.should_delete_transcript(recent)

        # Old transcript should be deleted
        old = datetime.utcnow() - timedelta(days=8)
        assert handler.should_delete_transcript(old)

    def test_delete_audio_file(self):
        """Test audio file deletion"""
        handler = PrivacyHandler()

        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            tmp.write(b"fake audio data")
            tmp_path = tmp.name

        try:
            # File should exist
            assert os.path.exists(tmp_path)

            # Delete file
            success = handler.delete_audio_file(tmp_path, secure=False)

            assert success
            assert not os.path.exists(tmp_path)

            # Check deletion was logged
            metadata = handler.get_privacy_metadata()
            assert metadata['total_deletions'] == 1

        finally:
            # Cleanup if deletion failed
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def test_delete_audio_file_secure(self):
        """Test secure audio file deletion with overwrite"""
        handler = PrivacyHandler()

        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            tmp.write(b"sensitive audio data" * 100)
            tmp_path = tmp.name

        try:
            # Delete file securely
            success = handler.delete_audio_file(tmp_path, secure=True)

            assert success
            assert not os.path.exists(tmp_path)

        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def test_delete_nonexistent_file(self):
        """Test deleting non-existent file"""
        handler = PrivacyHandler()

        success = handler.delete_audio_file("/nonexistent/file.mp3")

        assert not success

    def test_delete_transcript_data(self):
        """Test transcript data deletion"""
        handler = PrivacyHandler()

        success = handler.delete_transcript_data("transcript_123")

        assert success

        metadata = handler.get_privacy_metadata()
        assert metadata['total_deletions'] == 1

    def test_anonymize_for_logging(self):
        """Test text anonymization for logging"""
        handler = PrivacyHandler()

        text = "This is sensitive user data that should not be logged in full"
        anonymized = handler.anonymize_for_logging(text, max_length=20)

        # Should contain character count and hash
        assert "61 chars" in anonymized
        assert "hash=" in anonymized

        # Should contain preview
        assert "This is sensitive" in anonymized

        # Should not contain full text
        assert len(anonymized) < len(text) + 100

    def test_get_privacy_metadata(self):
        """Test privacy metadata generation"""
        handler = PrivacyHandler(
            default_audio_retention=RetentionPolicy.IMMEDIATE,
            default_transcript_retention=RetentionPolicy.SHORT_TERM,
            short_term_hours=48
        )

        metadata = handler.get_privacy_metadata()

        assert metadata['retention_policies']['audio'] == "immediate"
        assert metadata['retention_policies']['transcript'] == "short_term"
        assert metadata['retention_periods']['short_term_hours'] == 48
        assert metadata['total_deletions'] == 0

    def test_cleanup_after_transcription_immediate(self):
        """Test cleanup after transcription with immediate policy"""
        handler = PrivacyHandler(
            default_audio_retention=RetentionPolicy.IMMEDIATE
        )

        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            tmp.write(b"audio data")
            tmp_path = tmp.name

        try:
            # Should delete immediately
            cleaned = handler.cleanup_after_transcription(tmp_path)

            assert cleaned
            assert not os.path.exists(tmp_path)

        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def test_cleanup_after_transcription_keep(self):
        """Test cleanup keeps file with non-immediate policy"""
        handler = PrivacyHandler(
            default_audio_retention=RetentionPolicy.SHORT_TERM
        )

        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            tmp.write(b"audio data")
            tmp_path = tmp.name

        try:
            # Should not delete with short-term policy
            cleaned = handler.cleanup_after_transcription(tmp_path)

            assert not cleaned
            assert os.path.exists(tmp_path)

        finally:
            os.unlink(tmp_path)


# ============================================================================
# Integration Tests
# ============================================================================

class TestVoicePipelineIntegration:
    """End-to-end integration tests for voice pipeline"""

    @patch('backend.voice.whisper_processor.openai')
    def test_full_session_workflow(self, mock_openai_module):
        """Test complete workflow from audio to session summary"""
        # Setup mocks
        mock_client = Mock()
        mock_openai_module.OpenAI.return_value = mock_client

        mock_response = Mock()
        mock_response.text = "Test transcription"
        mock_response.language = "en"
        mock_response.duration = 5.0
        mock_response.segments = [
            {"text": "Test transcription", "start": 0.0, "end": 5.0}
        ]
        mock_client.audio.transcriptions.create.return_value = mock_response

        # Initialize components
        whisper = WhisperProcessor(api_key="test_key", backend="openai")
        session_manager = SessionManager()
        privacy_handler = PrivacyHandler(
            default_audio_retention=RetentionPolicy.IMMEDIATE
        )

        # Create temporary audio file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            tmp.write(b"fake audio data")
            tmp_path = tmp.name

        try:
            # 1. Start session
            session_id = session_manager.start_session(user_id="user123")

            # 2. Transcribe audio
            result = whisper.transcribe(tmp_path)

            # 3. Add to session
            segment_id = session_manager.append_audio(
                session_id=session_id,
                audio_reference=tmp_path,
                transcript_text=result.text,
                transcript_segments=[seg.to_dict() for seg in result.segments],
                language=result.language,
                duration=result.duration,
                audio_hash=result.audio_hash
            )

            # 4. Clean up audio per privacy policy
            privacy_handler.cleanup_after_transcription(tmp_path)

            # 5. Get session summary
            summary = session_manager.get_session_summary(session_id)

            # Verify workflow
            assert summary['total_segments'] == 1
            assert "Test transcription" in summary['full_transcript']
            assert not os.path.exists(tmp_path)  # Audio deleted

            # 6. Get transcript for AI routing
            routing_data = session_manager.get_transcript_for_routing(session_id)
            assert routing_data['text'] == "Test transcription"

            # 7. Close session
            session_manager.close_session(session_id)

            final_summary = session_manager.get_session_summary(session_id)
            assert final_summary['status'] == "closed"

        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def test_multi_segment_session_with_privacy(self):
        """Test session with multiple segments and privacy controls"""
        session_manager = SessionManager()
        privacy_handler = PrivacyHandler(
            default_audio_retention=RetentionPolicy.IMMEDIATE
        )

        # Start session
        session_id = session_manager.start_session(user_id="user456")

        # Simulate 3 audio segments
        audio_files = []
        for i in range(3):
            # Create temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
                tmp.write(f"audio segment {i}".encode())
                audio_files.append(tmp.name)

            # Add to session
            session_manager.append_audio(
                session_id=session_id,
                audio_reference=audio_files[i],
                transcript_text=f"Segment {i} transcript",
                language="en",
                duration=5.0
            )

            # Delete audio immediately per privacy policy
            privacy_handler.cleanup_after_transcription(audio_files[i])

        # Verify session state
        summary = session_manager.get_session_summary(session_id)
        assert summary['total_segments'] == 3
        assert "Segment 0 transcript Segment 1 transcript Segment 2 transcript" in summary['full_transcript']

        # Verify all audio files deleted
        for audio_file in audio_files:
            assert not os.path.exists(audio_file)

        # Verify privacy logging
        privacy_metadata = privacy_handler.get_privacy_metadata()
        assert privacy_metadata['total_deletions'] == 3

    def test_session_expiration_and_cleanup(self):
        """Test session expiration and cleanup workflow"""
        session_manager = SessionManager(max_session_hours=1.0)

        # Create active session
        active_id = session_manager.start_session(user_id="active_user")
        session_manager.append_audio(
            session_id=active_id,
            audio_reference="/audio1.mp3",
            transcript_text="Active session"
        )

        # Create expired session
        expired_id = session_manager.start_session(user_id="expired_user")
        session_manager.append_audio(
            session_id=expired_id,
            audio_reference="/audio2.mp3",
            transcript_text="Expired session"
        )

        # Manually expire the session
        expired_session = session_manager.get_session(expired_id)
        expired_session.start_time = datetime.utcnow() - timedelta(hours=2)

        # Run cleanup
        cleaned = session_manager.cleanup_expired_sessions()

        assert cleaned == 1

        # Verify states
        active_session = session_manager.get_session(active_id)
        assert active_session.status == SessionStatus.ACTIVE

        expired_session = session_manager.get_session(expired_id)
        assert expired_session.status == SessionStatus.EXPIRED


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
