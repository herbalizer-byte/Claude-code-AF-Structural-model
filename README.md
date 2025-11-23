# WENDI Core Vision - Voice Processing Pipeline

Backend pipeline for voice-first sessions using Whisper API, designed for up to 8-hour sessions with strict privacy and data protection.

## Overview

This implementation provides a complete voice processing pipeline with three core components:

1. **WhisperProcessor** - Audio transcription using OpenAI's Whisper API
2. **SessionManager** - 8-hour bounded session management
3. **PrivacyHandler** - Privacy-first data handling and deletion

## Features

- ✅ Voice-first sessions up to 8 hours
- ✅ Whisper API integration (local Whisper ready)
- ✅ Session context management
- ✅ AI router integration hooks
- ✅ Strict privacy controls
- ✅ Configurable retention policies
- ✅ Secure audio deletion
- ✅ Privacy-preserving logging
- ✅ Comprehensive test coverage (35 tests)

## Architecture

```
backend/
├── voice/
│   ├── whisper_processor.py   # Whisper API integration
│   ├── session_manager.py     # Session lifecycle management
│   └── privacy_handler.py     # Privacy and data protection
├── tests/
│   └── test_voice_pipeline.py # Comprehensive test suite
└── example_api.py              # FastAPI endpoint examples
```

## Quick Start

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment
export OPENAI_API_KEY="your-api-key"
```

### Run Tests

```bash
# Run all tests
python -m pytest backend/tests/test_voice_pipeline.py -v

# Run with coverage
python -m pytest backend/tests/test_voice_pipeline.py --cov=backend/voice
```

### Start API Server

```bash
# Run FastAPI server
uvicorn backend.example_api:app --reload --port 8000

# Visit API docs
open http://localhost:8000/docs
```

## Usage Examples

### 1. Basic Voice Session

```python
from backend.voice import WhisperProcessor, SessionManager, PrivacyHandler

# Initialize components
whisper = WhisperProcessor(api_key="your-key")
sessions = SessionManager(max_session_hours=8.0)
privacy = PrivacyHandler()

# Start session
session_id = sessions.start_session(user_id="user123")

# Process audio
result = whisper.transcribe("audio.mp3")
sessions.append_audio(
    session_id=session_id,
    audio_reference="audio.mp3",
    transcript_text=result.text,
    language=result.language
)

# Clean up audio
privacy.cleanup_after_transcription("audio.mp3")

# Get summary
summary = sessions.get_session_summary(session_id)
print(f"Transcript: {summary['full_transcript']}")
```

### 2. AI Router Integration

```python
# Get transcript for routing
routing_data = sessions.get_transcript_for_routing(session_id)

# Example: Route to AI (Phase 7.2 router)
# router_response = ai_router.route(routing_data['text'])
# model = router_response  # "claude" or "gpt5"

# Then call the selected model
# if model == "claude":
#     response = call_claude(routing_data['text'])
# else:
#     response = call_gpt5(routing_data['text'])
```

### 3. FastAPI Endpoint

```python
# Example workflow with API

# 1. Start session
POST /sessions
{
  "user_id": "user123",
  "metadata": {"device": "iOS"}
}

# 2. Upload audio
POST /sessions/{session_id}/audio
Files: audio_file=<recording.mp3>

# 3. Get transcript for routing
POST /sessions/{session_id}/routing
{}

# 4. Close session
POST /sessions/{session_id}/close
```

## Component Details

### WhisperProcessor

Handles audio transcription with:
- OpenAI Whisper API integration
- Pluggable backend (local Whisper ready)
- Timestamp extraction
- Language detection
- Privacy-safe hashing

```python
processor = WhisperProcessor(
    api_key="your-key",
    model="whisper-1",
    backend="openai"  # or "local"
)

result = processor.transcribe("audio.mp3")
# result.text - full transcript
# result.segments - timestamped segments
# result.language - detected language
```

### SessionManager

Manages voice sessions with:
- 8-hour session boundaries
- Multi-segment tracking
- Automatic expiration
- Session summaries
- AI routing integration

```python
manager = SessionManager(max_session_hours=8.0)

session_id = manager.start_session(user_id="user123")
manager.append_audio(session_id, audio_ref, transcript)
summary = manager.get_session_summary(session_id)
manager.close_session(session_id)
```

### PrivacyHandler

Privacy-first data handling:
- Configurable retention policies
- Secure file deletion (overwrite + delete)
- Privacy-preserving logging
- Compliance tracking

```python
handler = PrivacyHandler(
    default_audio_retention=RetentionPolicy.IMMEDIATE,
    default_transcript_retention=RetentionPolicy.SHORT_TERM
)

handler.cleanup_after_transcription("audio.mp3")
handler.delete_audio_file("audio.mp3", secure=True)
```

## Privacy & Security

### Retention Policies

- **IMMEDIATE** - Delete immediately after processing
- **SHORT_TERM** - Keep for hours/days (configurable)
- **MEDIUM_TERM** - Keep for weeks (configurable)
- **LONG_TERM** - Keep for months (configurable)
- **PERMANENT** - Keep indefinitely

### Security Features

1. **No hardcoded secrets** - All API keys via environment variables
2. **Minimal storage** - Raw audio deleted immediately by default
3. **Secure deletion** - File overwrite before deletion
4. **Privacy logging** - Only hashes logged, not content
5. **Configurable retention** - Easy compliance with data regulations

## Testing

Comprehensive test suite with 35 tests covering:

- ✅ WhisperProcessor (8 tests)
- ✅ SessionManager (12 tests)
- ✅ PrivacyHandler (12 tests)
- ✅ Integration scenarios (3 tests)

All tests use mocks - no real API calls required.

```bash
# Run tests
python -m pytest backend/tests/test_voice_pipeline.py -v

# Expected output:
# 35 passed in 0.14s
```

## Configuration

### Environment Variables

```bash
# Required for Whisper
export OPENAI_API_KEY="sk-..."

# Optional configuration
export WHISPER_MODEL="whisper-1"
export MAX_SESSION_HOURS="8"
export AUDIO_RETENTION="immediate"
export TRANSCRIPT_RETENTION="short_term"
```

### Docker Support

Works on Windows and in containers:
- No OS-specific dependencies
- Configurable file paths
- Portable implementation

## AI Router Integration

The pipeline provides a clean hook for AI routing:

```python
# Get transcript for routing
routing_data = sessions.get_transcript_for_routing(session_id)

# Route to appropriate model (Phase 7.2)
# This is decoupled - voice module doesn't call models directly
model_choice = route_to_ai(routing_data['text'])  # "claude" or "gpt5"

# Caller decides how to use the model
if model_choice == "claude":
    # Call Claude
    pass
else:
    # Call GPT-5
    pass
```

## Future Enhancements

- [ ] Local Whisper backend implementation
- [ ] Speaker diarization
- [ ] Real-time streaming transcription
- [ ] Storage backend integration
- [ ] Advanced privacy compliance (GDPR, HIPAA)
- [ ] Multi-language session support

## License

Part of WENDI Core Vision project.

## Support

For issues or questions, please refer to the WENDI documentation.
