"""
SpeakOpsX — Voice WebSocket Route
WS /api/voice/stream — browser mic audio in, transcript + execution result out
"""
import sys
import json
import tempfile
import os
import pathlib
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from engine.listener  import get_model, DEVOPS_PROMPT   # fixed: file is listener.py, not voice.py
from engine.intent    import parse_intent
from security.engine  import security_check
from api.routes.execute import execute_connector          # reuse — no duplicate logic

router = APIRouter()


def transcribe_bytes(audio_bytes: bytes, suffix: str = ".webm"):
    """Accepts browser-encoded audio (webm/opus). faster-whisper uses
    ffmpeg internally so it decodes webm/opus directly — no PCM conversion needed."""
    if not audio_bytes:
        return None

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
        tmp_path = f.name
        f.write(audio_bytes)

    try:
        model = get_model()
        segments, info = model.transcribe(
            tmp_path,
            language="en",
            beam_size=5,
            initial_prompt=DEVOPS_PROMPT,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=300, speech_pad_ms=200),
            temperature=[0.0, 0.2, 0.4],
            word_timestamps=False,
            condition_on_previous_text=False,
        )
        text = " ".join(seg.text.strip() for seg in segments).strip()
        return text if text else None
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


@router.websocket("/voice/stream")
async def voice_stream(websocket: WebSocket):
    await websocket.accept()

    config = websocket.app.state.config
    logger = websocket.app.state.logger

    audio_buffer = bytearray()
    session_env  = "staging"
    session_role = "senior_engineer"

    try:
        while True:
            message = await websocket.receive()

            # graceful disconnect handling — prevents the crash you saw
            if message.get("type") == "websocket.disconnect":
                break

            if "bytes" in message and message["bytes"] is not None:
                audio_buffer.extend(message["bytes"])
                continue

            if "text" in message and message["text"] is not None:
                payload = json.loads(message["text"])
                event = payload.get("event")

                if event == "start":
                    session_env  = payload.get("environment", "staging")
                    session_role = payload.get("user_role", "senior_engineer")
                    audio_buffer.clear()
                    continue

                if event != "final":
                    continue

                if not audio_buffer:
                    await websocket.send_json({"type": "error", "message": "No audio received"})
                    continue

                transcript = transcribe_bytes(bytes(audio_buffer))
                audio_buffer.clear()

                if not transcript:
                    await websocket.send_json({"type": "error", "message": "Could not hear anything, try again"})
                    continue

                await websocket.send_json({"type": "transcript", "text": transcript})

                try:
                    intent = parse_intent(transcript, environment=session_env, user_role=session_role)
                except PermissionError as e:
                    await websocket.send_json({"type": "error", "message": str(e), "code": 403})
                    continue
                except ValueError as e:
                    await websocket.send_json({"type": "error", "message": str(e), "code": 422})
                    continue

                try:
                    decision = security_check(intent)
                except PermissionError as e:
                    await websocket.send_json({"type": "error", "message": str(e), "code": 403})
                    continue

                if decision.get("dry_run"):
                    await websocket.send_json({
                        "type": "dry_run",
                        "preview": decision.get("preview"),
                        "operation": intent.get("operation"),
                        "connector": intent.get("connector"),
                        "risk_level": decision.get("summary", {}).get("risk_level"),
                        "warnings": decision.get("summary", {}).get("warnings", []),
                    })
                    continue

                if decision.get("needs_confirmation"):
                    await websocket.send_json({
                        "type": "needs_confirmation",
                        "confirmation_reasons": decision.get("confirmation_reasons", []),
                        "operation": intent.get("operation"),
                        "connector": intent.get("connector"),
                        "risk_level": decision.get("summary", {}).get("risk_level"),
                        "warnings": decision.get("summary", {}).get("warnings", []),
                    })

                    confirm_msg = await websocket.receive()

                    if confirm_msg.get("type") == "websocket.disconnect":
                        break
                    if "text" not in confirm_msg or confirm_msg["text"] is None:
                        continue

                    confirm_payload = json.loads(confirm_msg["text"])
                    if confirm_payload.get("event") != "confirm":
                        await websocket.send_json({"type": "info", "message": "Cancelled"})
                        continue

                if not decision.get("approved") and not decision.get("needs_confirmation"):
                    logger.log_security_event(
                        "BLOCKED", session_role,
                        intent.get("operation", ""),
                        decision.get("rejection_reason", ""),
                        session_env,
                    )
                    await websocket.send_json({
                        "type": "error",
                        "message": decision.get("rejection_reason", "Blocked by security policy"),
                        "code": 403,
                    })
                    continue

                result     = execute_connector(intent, config)
                request_id = logger.log(intent, decision, result)

                await websocket.send_json({
                    "type": "result",
                    "success": result.get("success", False),
                    "request_id": request_id,
                    "operation": intent.get("operation"),
                    "connector": intent.get("connector"),
                    "result_summary": result.get("summary"),
                    "data": result.get("data"),
                    "risk_level": decision.get("summary", {}).get("risk_level"),
                    "blast_radius": decision.get("summary", {}).get("blast_radius"),
                    "warnings": decision.get("summary", {}).get("warnings", []),
                    "error": result.get("error"),
                })

    except WebSocketDisconnect:
        pass
