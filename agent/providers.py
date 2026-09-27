"""STT / LLM / TTS factory with provider fallbacks (graceful degradation).

Primary chain:  Deepgram nova-3 -> OpenAI/Azure STT
                Azure OpenAI GPT-4o -> GPT-4o-mini (or OpenAI)
                ElevenLabs Flash -> Azure Neural TTS -> OpenAI TTS
Only providers whose credentials are present are added, so the worker still starts with a subset.
"""
from __future__ import annotations

import logging
import os

from livekit.agents import llm as lk_llm
from livekit.agents import stt as lk_stt
from livekit.agents import tts as lk_tts

from .config import SETTINGS

log = logging.getLogger("agent.providers")


def build_llm() -> lk_llm.LLM:
    from livekit.plugins import openai
    chain: list[lk_llm.LLM] = []
    if SETTINGS.llm_provider == "azure" and SETTINGS.azure_openai_endpoint:
        for dep in (SETTINGS.azure_openai_deployment, SETTINGS.azure_openai_fallback_deployment):
            chain.append(openai.LLM.with_azure(model=dep, azure_deployment=dep,
                                               azure_endpoint=SETTINGS.azure_openai_endpoint,
                                               api_version=SETTINGS.azure_openai_api_version,
                                               temperature=0.3, parallel_tool_calls=False))
    if os.getenv("OPENAI_API_KEY"):
        chain.append(openai.LLM(model=SETTINGS.openai_model, temperature=0.3, parallel_tool_calls=False))
        chain.append(openai.LLM(model=SETTINGS.openai_fallback_model, temperature=0.3))
    if not chain:
        raise RuntimeError("No LLM configured: set AZURE_OPENAI_ENDPOINT+AZURE_OPENAI_API_KEY or OPENAI_API_KEY")
    log.info("LLM chain: %s", [getattr(x, "model", "?") for x in chain])
    return chain[0] if len(chain) == 1 else lk_llm.FallbackAdapter(chain, attempt_timeout=SETTINGS.llm_timeout_s)


def build_stt(vad=None) -> lk_stt.STT:
    chain: list[lk_stt.STT] = []
    if os.getenv("DEEPGRAM_API_KEY"):
        from livekit.plugins import deepgram
        chain.append(deepgram.STT(model=SETTINGS.deepgram_model, language="en-IN" if SETTINGS.default_language ==
                                  "en" else SETTINGS.default_language, interim_results=True, smart_format=True,
                                  keyterm=["Nova", "SMART-399", "MAX-599", "roaming", "pincode"]))
    if os.getenv("OPENAI_API_KEY"):
        from livekit.plugins import openai
        chain.append(openai.STT(model="gpt-4o-mini-transcribe", language="en"))
    if not chain:
        raise RuntimeError("No STT configured: set DEEPGRAM_API_KEY or OPENAI_API_KEY")
    return chain[0] if len(chain) == 1 else lk_stt.FallbackAdapter(chain, vad=vad)


def build_tts() -> lk_tts.TTS:
    chain: list[lk_tts.TTS] = []
    if os.getenv("ELEVEN_API_KEY") or os.getenv("ELEVENLABS_API_KEY"):
        from livekit.plugins import elevenlabs
        chain.append(elevenlabs.TTS(voice_id=SETTINGS.elevenlabs_voice_id, model=SETTINGS.elevenlabs_model,
                                    api_key=os.getenv("ELEVEN_API_KEY") or os.getenv("ELEVENLABS_API_KEY")))
    if os.getenv("AZURE_SPEECH_KEY") and os.getenv("AZURE_SPEECH_REGION"):
        from livekit.plugins import azure
        chain.append(azure.TTS(voice=SETTINGS.azure_tts_voice))
    if os.getenv("OPENAI_API_KEY"):
        from livekit.plugins import openai
        chain.append(openai.TTS(model="gpt-4o-mini-tts", voice="coral"))
    if not chain:
        raise RuntimeError("No TTS configured: set ELEVEN_API_KEY, AZURE_SPEECH_KEY or OPENAI_API_KEY")
    return chain[0] if len(chain) == 1 else lk_tts.FallbackAdapter(chain)
