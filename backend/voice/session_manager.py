"""
Session Manager for WENDI Core Vision Voice Processing

Manages voice sessions with 8-hour boundaries, tracking audio segments,
transcripts, and metadata for multi-hour voice-first interactions.
"""

import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from enum import Enum
import uuid

logger = logging.getLogger(__name__)


class SessionStatus(Enum):
    """Voice session status"""
    ACTIVE = "active"
    CLOSED = "closed"
    EXPIRED = "expired"
    ERROR = "error"


@dataclass
class AudioSegment:
    """Represents a single audio segment in a session"""
    segment_id: str
    timestamp: datetime
    audio_reference: str  # File path, URL, or storage key
    transcript_text: Optional[str] = None
    transcript_segments: Optional[List[Dict[str, Any]]] = None
    language: Optional[str] = None
    duration: Optional[float] = None
    audio_hash: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return data


@dataclass
class VoiceSession:
    """Represents a voice processing session"""
    session_id: str
    user_id: str
    start_time: datetime
    status: SessionStatus = SessionStatus.ACTIVE
    end_time: Optional[datetime] = None
    segments: List[AudioSegment] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'session_id': self.session_id,
            'user_id': self.user_id,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'status': self.status.value,
            'segments': [seg.to_dict() for seg in self.segments],
            'metadata': self.metadata,
            'total_segments': len(self.segments),
            'duration_hours': self.get_duration_hours()
        }

    def get_duration_hours(self) -> float:
        """Get session duration in hours"""
        end = self.end_time or datetime.utcnow()
        duration = end - self.start_time
        return duration.total_seconds() / 3600

    def is_expired(self, max_hours: float = 8.0) -> bool:
        """Check if session has exceeded maximum duration"""
        return self.get_duration_hours() >= max_hours

    def get_full_transcript(self) -> str:
        """Get concatenated transcript from all segments"""
        return " ".join(
            seg.transcript_text
            for seg in self.segments
            if seg.transcript_text
        )


class SessionManager:
    """
    Manages voice processing sessions with 8-hour boundaries.

    Features:
    - Create and track sessions per user
    - Append audio segments with transcripts
    - Automatic session expiration after 8 hours
    - Session summary and statistics
    - Integration hooks for AI routing
    """

    def __init__(
        self,
        max_session_hours: float = 8.0,
        storage_backend: Optional[Any] = None
    ):
        """
        Initialize session manager.

        Args:
            max_session_hours: Maximum session duration (default: 8 hours)
            storage_backend: Optional storage backend for persistence
        """
        self.max_session_hours = max_session_hours
        self.storage_backend = storage_backend
        self._sessions: Dict[str, VoiceSession] = {}

        logger.info(f"SessionManager initialized with max_session_hours={max_session_hours}")

    def start_session(
        self,
        user_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Start a new voice session.

        Args:
            user_id: Unique user identifier
            metadata: Optional metadata for the session

        Returns:
            session_id: Unique session identifier
        """
        session_id = str(uuid.uuid4())
        session = VoiceSession(
            session_id=session_id,
            user_id=user_id,
            start_time=datetime.utcnow(),
            status=SessionStatus.ACTIVE,
            metadata=metadata or {}
        )

        self._sessions[session_id] = session

        logger.info(f"Started session {session_id} for user {user_id}")

        # Persist to storage if available
        if self.storage_backend:
            self._save_session(session)

        return session_id

    def append_audio(
        self,
        session_id: str,
        audio_reference: str,
        transcript_text: Optional[str] = None,
        transcript_segments: Optional[List[Dict[str, Any]]] = None,
        language: Optional[str] = None,
        duration: Optional[float] = None,
        audio_hash: Optional[str] = None
    ) -> str:
        """
        Append an audio segment to a session.

        Args:
            session_id: Session identifier
            audio_reference: Reference to audio (file path, URL, storage key)
            transcript_text: Full transcript text
            transcript_segments: Detailed segments with timestamps
            language: Detected language
            duration: Audio duration in seconds
            audio_hash: SHA256 hash of audio for privacy logging

        Returns:
            segment_id: Unique segment identifier

        Raises:
            ValueError: If session not found or expired
        """
        session = self._get_session(session_id)

        # Check if session is expired
        if session.is_expired(self.max_session_hours):
            logger.warning(f"Session {session_id} has exceeded {self.max_session_hours} hours")
            session.status = SessionStatus.EXPIRED
            raise ValueError(f"Session {session_id} has expired")

        # Create audio segment
        segment_id = str(uuid.uuid4())
        segment = AudioSegment(
            segment_id=segment_id,
            timestamp=datetime.utcnow(),
            audio_reference=audio_reference,
            transcript_text=transcript_text,
            transcript_segments=transcript_segments,
            language=language,
            duration=duration,
            audio_hash=audio_hash
        )

        session.segments.append(segment)

        logger.info(
            f"Appended segment {segment_id} to session {session_id} "
            f"(total segments: {len(session.segments)}, "
            f"hash: {audio_hash[:16] if audio_hash else 'N/A'}...)"
        )

        # Persist to storage if available
        if self.storage_backend:
            self._save_session(session)

        return segment_id

    def close_session(self, session_id: str) -> VoiceSession:
        """
        Close a voice session.

        Args:
            session_id: Session identifier

        Returns:
            VoiceSession: The closed session

        Raises:
            ValueError: If session not found
        """
        session = self._get_session(session_id)

        session.end_time = datetime.utcnow()
        session.status = SessionStatus.CLOSED

        logger.info(
            f"Closed session {session_id} "
            f"(duration: {session.get_duration_hours():.2f}h, "
            f"segments: {len(session.segments)})"
        )

        # Persist to storage if available
        if self.storage_backend:
            self._save_session(session)

        return session

    def get_session(self, session_id: str) -> VoiceSession:
        """
        Get session by ID.

        Args:
            session_id: Session identifier

        Returns:
            VoiceSession

        Raises:
            ValueError: If session not found
        """
        return self._get_session(session_id)

    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """
        Get session summary with statistics.

        Args:
            session_id: Session identifier

        Returns:
            Dictionary with session summary

        Raises:
            ValueError: If session not found
        """
        session = self._get_session(session_id)

        total_duration = sum(
            seg.duration for seg in session.segments if seg.duration
        ) or 0.0

        languages = list(set(
            seg.language for seg in session.segments if seg.language
        ))

        full_transcript = session.get_full_transcript()

        summary = {
            'session_id': session.session_id,
            'user_id': session.user_id,
            'status': session.status.value,
            'start_time': session.start_time.isoformat(),
            'end_time': session.end_time.isoformat() if session.end_time else None,
            'duration_hours': session.get_duration_hours(),
            'total_segments': len(session.segments),
            'total_audio_duration': total_duration,
            'languages': languages,
            'full_transcript': full_transcript,
            'transcript_length': len(full_transcript),
            'metadata': session.metadata
        }

        logger.info(f"Generated summary for session {session_id}")

        return summary

    def get_transcript_for_routing(
        self,
        session_id: str,
        segment_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get transcript data formatted for AI routing.

        This provides a clean interface to pass transcript data to the
        AI router without coupling to specific model implementations.

        Args:
            session_id: Session identifier
            segment_id: Optional specific segment (None = full session)

        Returns:
            Dictionary with text and metadata for routing

        Raises:
            ValueError: If session or segment not found
        """
        session = self._get_session(session_id)

        if segment_id:
            # Get specific segment
            segment = next(
                (seg for seg in session.segments if seg.segment_id == segment_id),
                None
            )
            if not segment:
                raise ValueError(f"Segment {segment_id} not found in session {session_id}")

            return {
                'text': segment.transcript_text or "",
                'session_id': session_id,
                'segment_id': segment_id,
                'language': segment.language,
                'timestamp': segment.timestamp.isoformat(),
                'user_id': session.user_id
            }
        else:
            # Get full session transcript
            return {
                'text': session.get_full_transcript(),
                'session_id': session_id,
                'language': session.segments[0].language if session.segments else None,
                'timestamp': session.start_time.isoformat(),
                'user_id': session.user_id,
                'total_segments': len(session.segments)
            }

    def cleanup_expired_sessions(self) -> int:
        """
        Clean up expired sessions from memory.

        Returns:
            Number of sessions cleaned up
        """
        expired_sessions = [
            sid for sid, session in self._sessions.items()
            if session.is_expired(self.max_session_hours) and session.status == SessionStatus.ACTIVE
        ]

        for session_id in expired_sessions:
            session = self._sessions[session_id]
            session.status = SessionStatus.EXPIRED
            session.end_time = datetime.utcnow()

            logger.info(f"Marked session {session_id} as expired")

            # Persist to storage if available
            if self.storage_backend:
                self._save_session(session)

        logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")

        return len(expired_sessions)

    def _get_session(self, session_id: str) -> VoiceSession:
        """
        Internal method to get session with error handling.

        Args:
            session_id: Session identifier

        Returns:
            VoiceSession

        Raises:
            ValueError: If session not found
        """
        if session_id not in self._sessions:
            # Try to load from storage if available
            if self.storage_backend:
                session = self._load_session(session_id)
                if session:
                    self._sessions[session_id] = session
                    return session

            raise ValueError(f"Session {session_id} not found")

        return self._sessions[session_id]

    def _save_session(self, session: VoiceSession) -> None:
        """
        Save session to storage backend.

        Args:
            session: Session to save
        """
        if self.storage_backend and hasattr(self.storage_backend, 'save_session'):
            try:
                self.storage_backend.save_session(session.to_dict())
            except Exception as e:
                logger.error(f"Failed to save session {session.session_id}: {e}")

    def _load_session(self, session_id: str) -> Optional[VoiceSession]:
        """
        Load session from storage backend.

        Args:
            session_id: Session identifier

        Returns:
            VoiceSession or None if not found
        """
        if self.storage_backend and hasattr(self.storage_backend, 'load_session'):
            try:
                data = self.storage_backend.load_session(session_id)
                if data:
                    # Reconstruct session from dict
                    # This is a simplified version - would need proper deserialization
                    return None  # TODO: Implement proper deserialization
            except Exception as e:
                logger.error(f"Failed to load session {session_id}: {e}")

        return None
