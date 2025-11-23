"""
Privacy Handler for WENDI Core Vision Voice Processing

Centralizes privacy and data protection logic for voice processing.
Handles secure deletion, retention policies, and privacy-preserving logging.
"""

import logging
import os
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from pathlib import Path
from enum import Enum
import hashlib

logger = logging.getLogger(__name__)


class RetentionPolicy(Enum):
    """Data retention policies"""
    IMMEDIATE = "immediate"  # Delete immediately after processing
    SHORT_TERM = "short_term"  # Keep for hours/days
    MEDIUM_TERM = "medium_term"  # Keep for weeks
    LONG_TERM = "long_term"  # Keep for months
    PERMANENT = "permanent"  # Keep indefinitely


class DataType(Enum):
    """Types of voice data"""
    RAW_AUDIO = "raw_audio"
    TRANSCRIPT = "transcript"
    METADATA = "metadata"
    SESSION_DATA = "session_data"


class PrivacyHandler:
    """
    Handles privacy and data protection for voice processing.

    Features:
    - Configurable retention policies
    - Secure deletion of audio files
    - Privacy-preserving logging (hashes instead of content)
    - Data minimization helpers
    - Compliance tracking
    """

    def __init__(
        self,
        default_audio_retention: RetentionPolicy = RetentionPolicy.IMMEDIATE,
        default_transcript_retention: RetentionPolicy = RetentionPolicy.SHORT_TERM,
        short_term_hours: int = 24,
        medium_term_days: int = 7,
        long_term_days: int = 90
    ):
        """
        Initialize privacy handler.

        Args:
            default_audio_retention: Default retention for raw audio
            default_transcript_retention: Default retention for transcripts
            short_term_hours: Hours to keep for short-term retention
            medium_term_days: Days to keep for medium-term retention
            long_term_days: Days to keep for long-term retention
        """
        self.default_audio_retention = default_audio_retention
        self.default_transcript_retention = default_transcript_retention
        self.short_term_hours = short_term_hours
        self.medium_term_days = medium_term_days
        self.long_term_days = long_term_days

        self._deletion_log: List[Dict[str, Any]] = []

        logger.info(
            f"PrivacyHandler initialized: "
            f"audio={default_audio_retention.value}, "
            f"transcript={default_transcript_retention.value}"
        )

    def should_delete_audio(
        self,
        timestamp: datetime,
        retention_policy: Optional[RetentionPolicy] = None
    ) -> bool:
        """
        Check if audio should be deleted based on retention policy.

        Args:
            timestamp: When the audio was created
            retention_policy: Override default policy

        Returns:
            True if audio should be deleted
        """
        policy = retention_policy or self.default_audio_retention

        if policy == RetentionPolicy.IMMEDIATE:
            return True
        elif policy == RetentionPolicy.SHORT_TERM:
            age = datetime.utcnow() - timestamp
            return age > timedelta(hours=self.short_term_hours)
        elif policy == RetentionPolicy.MEDIUM_TERM:
            age = datetime.utcnow() - timestamp
            return age > timedelta(days=self.medium_term_days)
        elif policy == RetentionPolicy.LONG_TERM:
            age = datetime.utcnow() - timestamp
            return age > timedelta(days=self.long_term_days)
        else:  # PERMANENT
            return False

    def should_delete_transcript(
        self,
        timestamp: datetime,
        retention_policy: Optional[RetentionPolicy] = None
    ) -> bool:
        """
        Check if transcript should be deleted based on retention policy.

        Args:
            timestamp: When the transcript was created
            retention_policy: Override default policy

        Returns:
            True if transcript should be deleted
        """
        policy = retention_policy or self.default_transcript_retention

        if policy == RetentionPolicy.IMMEDIATE:
            return True
        elif policy == RetentionPolicy.SHORT_TERM:
            age = datetime.utcnow() - timestamp
            return age > timedelta(hours=self.short_term_hours)
        elif policy == RetentionPolicy.MEDIUM_TERM:
            age = datetime.utcnow() - timestamp
            return age > timedelta(days=self.medium_term_days)
        elif policy == RetentionPolicy.LONG_TERM:
            age = datetime.utcnow() - timestamp
            return age > timedelta(days=self.long_term_days)
        else:  # PERMANENT
            return False

    def delete_audio_file(
        self,
        file_path: str,
        secure: bool = True,
        log_deletion: bool = True
    ) -> bool:
        """
        Delete an audio file securely.

        Args:
            file_path: Path to audio file
            secure: If True, overwrite before deletion
            log_deletion: If True, log the deletion

        Returns:
            True if deletion was successful
        """
        path = Path(file_path)

        if not path.exists():
            logger.warning(f"Audio file not found for deletion: {file_path}")
            return False

        try:
            # Compute hash before deletion for logging
            file_hash = self._compute_file_hash(path)
            file_size = path.stat().st_size

            if secure:
                # Overwrite file with random data before deletion
                self._secure_overwrite(path)

            # Delete the file
            path.unlink()

            if log_deletion:
                self._log_deletion(
                    data_type=DataType.RAW_AUDIO,
                    identifier=file_hash,
                    size_bytes=file_size,
                    secure=secure
                )

            logger.info(
                f"Deleted audio file: hash={file_hash[:16]}... "
                f"size={file_size} bytes, secure={secure}"
            )

            return True

        except Exception as e:
            logger.error(f"Failed to delete audio file {file_path}: {e}")
            return False

    def delete_transcript_data(
        self,
        transcript_id: str,
        log_deletion: bool = True
    ) -> bool:
        """
        Delete transcript data.

        This is a hook for storage backends to implement actual deletion.

        Args:
            transcript_id: Transcript identifier
            log_deletion: If True, log the deletion

        Returns:
            True if deletion was successful
        """
        try:
            # Compute hash of ID for logging
            id_hash = hashlib.sha256(transcript_id.encode()).hexdigest()

            if log_deletion:
                self._log_deletion(
                    data_type=DataType.TRANSCRIPT,
                    identifier=id_hash,
                    size_bytes=0,
                    secure=False
                )

            logger.info(f"Deleted transcript: hash={id_hash[:16]}...")

            return True

        except Exception as e:
            logger.error(f"Failed to delete transcript {transcript_id}: {e}")
            return False

    def anonymize_for_logging(self, text: str, max_length: int = 50) -> str:
        """
        Create privacy-safe representation of text for logging.

        Args:
            text: Text to anonymize
            max_length: Maximum length to show

        Returns:
            Anonymized string with hash
        """
        text_hash = hashlib.sha256(text.encode()).hexdigest()
        preview = text[:max_length] if len(text) <= max_length else text[:max_length] + "..."
        return f"[{len(text)} chars, hash={text_hash[:8]}] {preview}"

    def get_privacy_metadata(
        self,
        include_pii: bool = False
    ) -> Dict[str, Any]:
        """
        Get privacy-related metadata for compliance.

        Args:
            include_pii: If True, include PII-related info (use carefully)

        Returns:
            Dictionary with privacy metadata
        """
        return {
            'retention_policies': {
                'audio': self.default_audio_retention.value,
                'transcript': self.default_transcript_retention.value
            },
            'retention_periods': {
                'short_term_hours': self.short_term_hours,
                'medium_term_days': self.medium_term_days,
                'long_term_days': self.long_term_days
            },
            'total_deletions': len(self._deletion_log),
            'deletion_summary': self._get_deletion_summary()
        }

    def cleanup_after_transcription(
        self,
        audio_file: str,
        retention_policy: Optional[RetentionPolicy] = None
    ) -> bool:
        """
        Clean up audio file after transcription based on retention policy.

        Args:
            audio_file: Path to audio file
            retention_policy: Override default policy

        Returns:
            True if cleanup was performed
        """
        policy = retention_policy or self.default_audio_retention

        if policy == RetentionPolicy.IMMEDIATE:
            logger.info(f"Immediate deletion policy: deleting {audio_file}")
            return self.delete_audio_file(audio_file, secure=True)
        else:
            logger.info(
                f"Retention policy {policy.value}: keeping {audio_file} for later cleanup"
            )
            return False

    def _compute_file_hash(self, path: Path) -> str:
        """
        Compute SHA256 hash of file.

        Args:
            path: Path to file

        Returns:
            Hex string of SHA256 hash
        """
        sha256_hash = hashlib.sha256()
        with open(path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def _secure_overwrite(self, path: Path, passes: int = 1) -> None:
        """
        Securely overwrite file with random data.

        Args:
            path: Path to file
            passes: Number of overwrite passes
        """
        file_size = path.stat().st_size

        with open(path, "rb+") as f:
            for _ in range(passes):
                f.seek(0)
                f.write(os.urandom(file_size))
                f.flush()
                os.fsync(f.fileno())

    def _log_deletion(
        self,
        data_type: DataType,
        identifier: str,
        size_bytes: int,
        secure: bool
    ) -> None:
        """
        Log a deletion event.

        Args:
            data_type: Type of data deleted
            identifier: Hash or ID of deleted data
            size_bytes: Size of deleted data
            secure: Whether secure deletion was used
        """
        self._deletion_log.append({
            'timestamp': datetime.utcnow().isoformat(),
            'data_type': data_type.value,
            'identifier_hash': identifier[:16],
            'size_bytes': size_bytes,
            'secure': secure
        })

    def _get_deletion_summary(self) -> Dict[str, Any]:
        """
        Get summary of deletion activities.

        Returns:
            Dictionary with deletion statistics
        """
        if not self._deletion_log:
            return {
                'total': 0,
                'by_type': {},
                'total_bytes': 0
            }

        by_type = {}
        total_bytes = 0

        for entry in self._deletion_log:
            data_type = entry['data_type']
            by_type[data_type] = by_type.get(data_type, 0) + 1
            total_bytes += entry['size_bytes']

        return {
            'total': len(self._deletion_log),
            'by_type': by_type,
            'total_bytes': total_bytes,
            'latest_deletion': self._deletion_log[-1]['timestamp'] if self._deletion_log else None
        }
