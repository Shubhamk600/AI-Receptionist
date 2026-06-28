from fastapi import APIRouter, Depends, Form, Response
from twilio.twiml.voice_response import Gather, VoiceResponse

from config import get_settings
from modules.logger import logger
from services.receptionist_service import ReceptionistService


router = APIRouter(prefix="/twilio", tags=["Twilio Voice"])


def get_receptionist_service() -> ReceptionistService:
    """FastAPI dependency for call processing."""
    return ReceptionistService()


@router.post("/voice")
def answer_call() -> Response:
    """Initial Twilio webhook that greets the caller and gathers speech."""
    settings = get_settings()
    voice_response = VoiceResponse()

    gather = Gather(
        input="speech",
        action="/twilio/process-speech",
        method="POST",
        speech_timeout="auto",
        language="en-IN",
    )
    gather.say(
        f"Hello, thank you for calling {settings.clinic_name}. "
        "I am your AI receptionist. How can I help you with your dental appointment today?",
        voice="alice",
        language="en-IN",
    )
    voice_response.append(gather)

    voice_response.say(
        "I did not hear anything. Please call again when you are ready. Thank you.",
        voice="alice",
        language="en-IN",
    )
    voice_response.hangup()

    return _twiml_response(voice_response)


@router.post("/process-speech")
def process_speech(
    SpeechResult: str = Form(default=""),
    From: str = Form(default=""),
    receptionist_service: ReceptionistService = Depends(get_receptionist_service),
) -> Response:
    """Process Twilio speech recognition text through the AI receptionist."""
    logger.info(f"Incoming call speech from {From or 'unknown caller'}: {SpeechResult}")

    voice_response = VoiceResponse()
    if not SpeechResult.strip():
        voice_response.say(
            "Sorry, I could not hear you clearly. Please call again and speak after the greeting.",
            voice="alice",
            language="en-IN",
        )
        voice_response.hangup()
        return _twiml_response(voice_response)

    result = receptionist_service.handle_patient_message(SpeechResult)
    voice_response.say(result.message, voice="alice", language="en-IN")

    if result.status == "needs_more_info":
        gather = Gather(
            input="speech",
            action="/twilio/process-speech",
            method="POST",
            speech_timeout="auto",
            language="en-IN",
        )
        gather.say(
            "Please provide the missing details now.",
            voice="alice",
            language="en-IN",
        )
        voice_response.append(gather)
    else:
        voice_response.say(
            "Thank you for calling. Have a nice day.",
            voice="alice",
            language="en-IN",
        )
        voice_response.hangup()

    return _twiml_response(voice_response)


def _twiml_response(voice_response: VoiceResponse) -> Response:
    return Response(content=str(voice_response), media_type="application/xml")
