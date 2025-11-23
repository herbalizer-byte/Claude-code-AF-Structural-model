"""
Example FastAPI endpoints for WENDI Core Vision voice processing pipeline.

This file demonstrates how to integrate the voice processing components
(WhisperProcessor, SessionManager, PrivacyHandler) with FastAPI to create
a production-ready API for voice-first applications.

Usage:
    uvicorn backend.example_api:app --reload --port 8000

Endpoints:
    POST   /sessions          - Start a new voice session
    POST   /sessions/{id}/audio - Upload audio to session
    GET    /sessions/{id}     - Get session summary
    POST   /sessions/{id}/close - Close a session
    DELETE /sessions/{id}     - Delete session data
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import os
import tempfile
from datetime import datetime

from backend.voice.whisper_processor import WhisperProcessor
from backend.voice.session_manager import SessionManager, SessionStatus
from backend.voice.privacy_handler import PrivacyHandler, RetentionPolicy


# ============================================================================
# Configuration
# ============================================================================

# Initialize components (in production, use dependency injection)
whisper_processor = WhisperProcessor(
    api_key=os.getenv("OPENAI_API_KEY"),
    backend="openai",
    model="whisper-1"
)

session_manager = SessionManager(
    max_session_hours=8.0
)

privacy_handler = PrivacyHandler(
    default_audio_retention=RetentionPolicy.IMMEDIATE,
    default_transcript_retention=RetentionPolicy.SHORT_TERM,
    short_term_hours=24
)


# ============================================================================
# FastAPI App
# ============================================================================

app = FastAPI(
    title="WENDI Voice Processing API",
    description="Voice-first session management with Whisper transcription",
    version="1.0.0"
)


# ============================================================================
# Request/Response Models
# ============================================================================

class StartSessionRequest(BaseModel):
    """Request to start a new voice session"""
    user_id: str
    metadata: Optional[Dict[str, Any]] = None


class StartSessionResponse(BaseModel):
    """Response with new session ID"""
    session_id: str
    status: str
    start_time: str


class UploadAudioResponse(BaseModel):
    """Response after uploading audio"""
    segment_id: str
    transcript_text: str
    language: str
    duration: Optional[float]


class SessionSummaryResponse(BaseModel):
    """Session summary with statistics"""
    session_id: str
    user_id: str
    status: str
    start_time: str
    end_time: Optional[str]
    total_segments: int
    total_audio_duration: float
    full_transcript: str
    languages: list


class AIRoutingRequest(BaseModel):
    """Request to get transcript for AI routing"""
    segment_id: Optional[str] = None


class AIRoutingResponse(BaseModel):
    """Response with transcript formatted for AI router"""
    text: str
    session_id: str
    user_id: str
    language: Optional[str]
    timestamp: str


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/")
async def root():
    """API health check"""
    return {
        "service": "WENDI Voice Processing API",
        "status": "healthy",
        "version": "1.0.0"
    }


@app.post("/sessions", response_model=StartSessionResponse)
async def start_session(request: StartSessionRequest):
    """
    Start a new voice processing session.

    A session can last up to 8 hours and tracks multiple audio segments
    with their transcriptions. Use this to begin a voice-first interaction.

    Args:
        request: Session start request with user_id and optional metadata

    Returns:
        Session ID and metadata
    """
    try:
        session_id = session_manager.start_session(
            user_id=request.user_id,
            metadata=request.metadata
        )

        session = session_manager.get_session(session_id)

        return StartSessionResponse(
            session_id=session_id,
            status=session.status.value,
            start_time=session.start_time.isoformat()
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/sessions/{session_id}/audio", response_model=UploadAudioResponse)
async def upload_audio(
    session_id: str,
    audio_file: UploadFile = File(...),
    prompt: Optional[str] = None
):
    """
    Upload and transcribe audio for a session.

    This endpoint:
    1. Receives the audio file
    2. Transcribes it using Whisper
    3. Adds the transcript to the session
    4. Deletes the raw audio per privacy policy
    5. Returns the transcript

    Args:
        session_id: Session identifier
        audio_file: Audio file (mp3, wav, m4a, etc.)
        prompt: Optional prompt to guide transcription

    Returns:
        Transcript text and metadata
    """
    try:
        # Verify session exists and is active
        session = session_manager.get_session(session_id)
        if session.status != SessionStatus.ACTIVE:
            raise HTTPException(
                status_code=400,
                detail=f"Session {session_id} is not active (status: {session.status.value})"
            )

        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
            content = await audio_file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name

        try:
            # Transcribe audio
            transcription = await whisper_processor.transcribe_async(
                audio_file=tmp_path,
                prompt=prompt,
                response_format="verbose_json"
            )

            # Add to session
            segment_id = session_manager.append_audio(
                session_id=session_id,
                audio_reference=tmp_path,
                transcript_text=transcription.text,
                transcript_segments=[seg.to_dict() for seg in transcription.segments],
                language=transcription.language,
                duration=transcription.duration,
                audio_hash=transcription.audio_hash
            )

            # Clean up audio file per privacy policy
            privacy_handler.cleanup_after_transcription(tmp_path)

            return UploadAudioResponse(
                segment_id=segment_id,
                transcript_text=transcription.text,
                language=transcription.language,
                duration=transcription.duration
            )

        finally:
            # Ensure temp file is deleted even if transcription fails
            if os.path.exists(tmp_path):
                privacy_handler.delete_audio_file(tmp_path, secure=True)

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sessions/{session_id}", response_model=SessionSummaryResponse)
async def get_session_summary(session_id: str):
    """
    Get session summary with full transcript and statistics.

    Args:
        session_id: Session identifier

    Returns:
        Session summary including full transcript
    """
    try:
        summary = session_manager.get_session_summary(session_id)

        return SessionSummaryResponse(
            session_id=summary['session_id'],
            user_id=summary['user_id'],
            status=summary['status'],
            start_time=summary['start_time'],
            end_time=summary['end_time'],
            total_segments=summary['total_segments'],
            total_audio_duration=summary['total_audio_duration'],
            full_transcript=summary['full_transcript'],
            languages=summary['languages']
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/sessions/{session_id}/routing", response_model=AIRoutingResponse)
async def get_routing_data(session_id: str, request: AIRoutingRequest):
    """
    Get transcript data formatted for AI router.

    This endpoint prepares the transcript for routing to Claude or GPT-5
    via the multi-AI router. It provides clean text and metadata without
    coupling to specific model implementations.

    Args:
        session_id: Session identifier
        request: Optional segment_id to get specific segment

    Returns:
        Text and metadata for AI routing
    """
    try:
        routing_data = session_manager.get_transcript_for_routing(
            session_id=session_id,
            segment_id=request.segment_id
        )

        return AIRoutingResponse(
            text=routing_data['text'],
            session_id=routing_data['session_id'],
            user_id=routing_data['user_id'],
            language=routing_data.get('language'),
            timestamp=routing_data['timestamp']
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/sessions/{session_id}/close")
async def close_session(session_id: str):
    """
    Close a voice session.

    This marks the session as closed and triggers any final processing.

    Args:
        session_id: Session identifier

    Returns:
        Final session summary
    """
    try:
        session = session_manager.close_session(session_id)

        return {
            "session_id": session.session_id,
            "status": session.status.value,
            "end_time": session.end_time.isoformat(),
            "duration_hours": session.get_duration_hours(),
            "total_segments": len(session.segments)
        }

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """
    Delete session data (privacy-preserving deletion).

    This endpoint would trigger deletion of all session data
    according to privacy policies. Implementation depends on
    storage backend.

    Args:
        session_id: Session identifier

    Returns:
        Deletion confirmation
    """
    try:
        # In production, this would:
        # 1. Delete all audio files
        # 2. Delete transcripts
        # 3. Delete session metadata
        # 4. Log deletion for compliance

        session = session_manager.get_session(session_id)

        # Delete audio files from segments
        deleted_count = 0
        for segment in session.segments:
            if os.path.exists(segment.audio_reference):
                if privacy_handler.delete_audio_file(segment.audio_reference, secure=True):
                    deleted_count += 1

        # In production, also delete from persistent storage
        # storage_backend.delete_session(session_id)

        return {
            "session_id": session_id,
            "deleted": True,
            "audio_files_deleted": deleted_count,
            "timestamp": datetime.utcnow().isoformat()
        }

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/sessions/cleanup")
async def cleanup_expired_sessions():
    """
    Clean up expired sessions (8+ hours old).

    This should be called periodically (e.g., via a cron job)
    to mark expired sessions and trigger cleanup.

    Returns:
        Number of sessions cleaned up
    """
    try:
        cleaned = session_manager.cleanup_expired_sessions()

        return {
            "cleaned_sessions": cleaned,
            "timestamp": datetime.utcnow().isoformat()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Example Usage (for documentation)
# ============================================================================

"""
Example client usage:

1. Start a session:
   POST /sessions
   {
       "user_id": "user123",
       "metadata": {"device": "iOS", "app_version": "1.0"}
   }

   Response:
   {
       "session_id": "abc-123-def",
       "status": "active",
       "start_time": "2024-01-01T10:00:00"
   }

2. Upload audio:
   POST /sessions/abc-123-def/audio
   Files: audio_file=<audio.mp3>

   Response:
   {
       "segment_id": "seg-456",
       "transcript_text": "Hello, how are you?",
       "language": "en",
       "duration": 3.5
   }

3. Get transcript for AI routing:
   POST /sessions/abc-123-def/routing
   {
       "segment_id": "seg-456"  // Optional
   }

   Response:
   {
       "text": "Hello, how are you?",
       "session_id": "abc-123-def",
       "user_id": "user123",
       "language": "en",
       "timestamp": "2024-01-01T10:01:00"
   }

   // Now route this to your AI router to decide between Claude/GPT-5
   // Example: router.route(text) -> "claude" or "gpt5"

4. Get session summary:
   GET /sessions/abc-123-def

   Response:
   {
       "session_id": "abc-123-def",
       "user_id": "user123",
       "status": "active",
       "total_segments": 3,
       "full_transcript": "Hello, how are you? I'm doing well...",
       "languages": ["en"]
   }

5. Close session:
   POST /sessions/abc-123-def/close

   Response:
   {
       "session_id": "abc-123-def",
       "status": "closed",
       "duration_hours": 2.5,
       "total_segments": 15
   }
"""
