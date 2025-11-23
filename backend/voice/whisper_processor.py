"""
Whisper Processor Module for WENDI Core Vision

Handles audio transcription using OpenAI's Whisper API or local Whisper models.
Provides a clean interface for converting audio to text with timestamps.
"""

import os
import logging
from typing import Optional, Dict, Any, List, BinaryIO, Union
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib

# Try to import openai, but don't fail if not installed
try:
    import openai
except ImportError:
    openai = None

logger = logging.getLogger(__name__)


@dataclass
class TranscriptSegment:
    """Represents a single segment of transcribed text with timing information"""
    id: int
    text: str
    start: float
    end: float

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)


@dataclass
class TranscriptionResult:
    """Complete transcription result from Whisper"""
    text: str
    segments: List[TranscriptSegment]
    language: str
    duration: Optional[float] = None
    audio_hash: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'text': self.text,
            'segments': [seg.to_dict() for seg in self.segments],
            'language': self.language,
            'duration': self.duration,
            'audio_hash': self.audio_hash
        }


class WhisperProcessor:
    """
    Handles audio transcription using Whisper API.

    Supports both OpenAI's hosted Whisper API and local Whisper models.
    Designed for privacy-first processing with configurable backends.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "whisper-1",
        backend: str = "openai",
        temperature: float = 0.0,
        language: Optional[str] = None
    ):
        """
        Initialize Whisper processor.

        Args:
            api_key: OpenAI API key (if None, reads from OPENAI_API_KEY env var)
            model: Whisper model to use (default: whisper-1)
            backend: Processing backend ('openai' or 'local')
            temperature: Sampling temperature (0.0 = deterministic)
            language: Target language code (None = auto-detect)
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.backend = backend
        self.temperature = temperature
        self.language = language

        if self.backend == "openai" and not self.api_key:
            logger.warning("OpenAI API key not provided. Set OPENAI_API_KEY environment variable.")

        logger.info(f"WhisperProcessor initialized with backend={backend}, model={model}")

    def _compute_audio_hash(self, audio_data: bytes) -> str:
        """
        Compute SHA256 hash of audio data for privacy logging.

        Args:
            audio_data: Raw audio bytes

        Returns:
            Hex string of SHA256 hash
        """
        return hashlib.sha256(audio_data).hexdigest()

    def transcribe(
        self,
        audio_file: Union[str, Path, BinaryIO],
        prompt: Optional[str] = None,
        response_format: str = "verbose_json"
    ) -> TranscriptionResult:
        """
        Transcribe audio file using Whisper.

        Args:
            audio_file: Path to audio file or file-like object
            prompt: Optional prompt to guide transcription
            response_format: Response format ('json', 'text', 'verbose_json')

        Returns:
            TranscriptionResult with text, segments, and metadata

        Raises:
            ValueError: If backend is not supported
            RuntimeError: If transcription fails
        """
        if self.backend == "openai":
            return self._transcribe_openai(audio_file, prompt, response_format)
        elif self.backend == "local":
            return self._transcribe_local(audio_file, prompt, response_format)
        else:
            raise ValueError(f"Unsupported backend: {self.backend}")

    def _transcribe_openai(
        self,
        audio_file: Union[str, Path, BinaryIO],
        prompt: Optional[str],
        response_format: str
    ) -> TranscriptionResult:
        """
        Transcribe using OpenAI's Whisper API.

        Args:
            audio_file: Path to audio file or file-like object
            prompt: Optional prompt
            response_format: Response format

        Returns:
            TranscriptionResult
        """
        if openai is None:
            raise RuntimeError(
                "openai package not installed. Install with: pip install openai"
            )

        client = openai.OpenAI(api_key=self.api_key)

        # Open audio file if path provided
        if isinstance(audio_file, (str, Path)):
            audio_path = Path(audio_file)
            if not audio_path.exists():
                raise FileNotFoundError(f"Audio file not found: {audio_path}")

            with open(audio_path, "rb") as f:
                audio_data = f.read()

            # Compute hash for privacy logging
            audio_hash = self._compute_audio_hash(audio_data)
            logger.info(f"Transcribing audio file: hash={audio_hash[:16]}... size={len(audio_data)} bytes")

            # Reopen for API call
            audio_handle = open(audio_path, "rb")
        else:
            # File-like object
            audio_data = audio_file.read()
            audio_hash = self._compute_audio_hash(audio_data)
            logger.info(f"Transcribing audio stream: hash={audio_hash[:16]}... size={len(audio_data)} bytes")

            # Reset to beginning
            audio_file.seek(0)
            audio_handle = audio_file

        try:
            # Call Whisper API
            params = {
                "model": self.model,
                "file": audio_handle,
                "response_format": response_format,
                "temperature": self.temperature
            }

            if self.language:
                params["language"] = self.language

            if prompt:
                params["prompt"] = prompt

            response = client.audio.transcriptions.create(**params)

            # Parse response based on format
            if response_format == "verbose_json":
                segments = [
                    TranscriptSegment(
                        id=i,
                        text=seg["text"],
                        start=seg["start"],
                        end=seg["end"]
                    )
                    for i, seg in enumerate(response.segments)
                ]

                return TranscriptionResult(
                    text=response.text,
                    segments=segments,
                    language=response.language,
                    duration=response.duration,
                    audio_hash=audio_hash
                )
            else:
                # Simple text response
                return TranscriptionResult(
                    text=response if isinstance(response, str) else response.text,
                    segments=[],
                    language=self.language or "unknown",
                    audio_hash=audio_hash
                )

        except Exception as e:
            logger.error(f"Whisper API transcription failed: {e}")
            raise RuntimeError(f"Transcription failed: {e}")

        finally:
            # Close file handle if we opened it
            if isinstance(audio_file, (str, Path)):
                audio_handle.close()

    def _transcribe_local(
        self,
        audio_file: Union[str, Path, BinaryIO],
        prompt: Optional[str],
        response_format: str
    ) -> TranscriptionResult:
        """
        Transcribe using local Whisper model.

        This is a placeholder for local Whisper integration.
        Can be implemented using faster-whisper, whisper.cpp, or similar.

        Args:
            audio_file: Path to audio file or file-like object
            prompt: Optional prompt
            response_format: Response format

        Returns:
            TranscriptionResult
        """
        raise NotImplementedError(
            "Local Whisper backend not yet implemented. "
            "Consider using faster-whisper or whisper.cpp for local processing."
        )

    async def transcribe_async(
        self,
        audio_file: Union[str, Path, BinaryIO],
        prompt: Optional[str] = None,
        response_format: str = "verbose_json"
    ) -> TranscriptionResult:
        """
        Async version of transcribe for use with FastAPI.

        Args:
            audio_file: Path to audio file or file-like object
            prompt: Optional prompt
            response_format: Response format

        Returns:
            TranscriptionResult
        """
        import asyncio

        # Run synchronous transcription in thread pool
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self.transcribe,
            audio_file,
            prompt,
            response_format
        )
