"""Shared ElevenLabs voice for /tts and /vgpt (same key, voice and model as the Toji chatbot)."""
import os

import aiohttp

import config

DEFAULT_VOICE_ID = "TX3LPaxmHKxFdv7VOQHJ"  # Liam: premade, works on the free plan
MAX_CHARS = 500  # credits are billed per character


def _key():
    return getattr(config, "ELEVENLABS_API_KEY", None) or os.environ.get("ELEVENLABS_API_KEY")


def enabled() -> bool:
    strict = os.environ.get("CHATBOT_VOICE_STRICT", "true").strip().lower() not in ("0", "false", "no", "off")
    return bool(_key()) and strict


async def save(text: str, path: str, slow: bool = False) -> str:
    if len(text) > MAX_CHARS:
        raise RuntimeError(f"Text is too long for voice (max {MAX_CHARS} characters).")
    voice = (os.environ.get("ELEVENLABS_VOICE_ID") or getattr(config, "ELEVENLABS_VOICE_ID", "")
             or DEFAULT_VOICE_ID)
    body = {
        "text": text,
        "model_id": os.environ.get("ELEVENLABS_MODEL") or "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.25,
                           "speed": 0.8 if slow else 1.0},
    }
    async with aiohttp.ClientSession() as session:
        async with session.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
                                params={"output_format": "mp3_44100_64"},
                                headers={"xi-api-key": _key()}, json=body,
                                timeout=aiohttp.ClientTimeout(total=40)) as resp:
            if resp.status != 200:
                raise RuntimeError(f"ElevenLabs HTTP {resp.status}: {(await resp.text())[:160]}")
            audio = await resp.read()
    if len(audio) < 200:
        raise RuntimeError("ElevenLabs returned no audio.")
    with open(path, "wb") as f:
        f.write(audio)
    return path
