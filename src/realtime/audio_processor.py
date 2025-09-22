"""
Realtime Audio Processor

Handles audio processing for GPT-4o Realtime API integration.
Coordinates with existing Speech service pools and provides audio
stream management for real-time voice interactions.
"""

import base64
import json
import asyncio
from typing import Optional, Dict, Any, Callable
from io import BytesIO

from utils.ml_logging import get_logger
from opentelemetry import trace
from opentelemetry.trace import SpanKind
from src.pools.async_pool import AsyncPool

logger = get_logger(__name__)
tracer = trace.get_tracer(__name__)


class RealtimeAudioProcessor:
    """
    Processes audio streams for GPT-4o Realtime API integration.
    
    Coordinates with existing Speech service infrastructure to provide
    hybrid audio processing capabilities and fallback mechanisms.
    """
    
    def __init__(
        self,
        tts_pool: Optional[AsyncPool] = None,
        stt_pool: Optional[AsyncPool] = None,
        enable_hybrid_processing: bool = False
    ):
        """
        Initialize the realtime audio processor.
        
        Args:
            tts_pool: Existing TTS pool for fallback/hybrid processing
            stt_pool: Existing STT pool for fallback/hybrid processing
            enable_hybrid_processing: Whether to enable hybrid processing modes
        """
        self.tts_pool = tts_pool
        self.stt_pool = stt_pool
        self.enable_hybrid_processing = enable_hybrid_processing
        
        # Audio format settings for GPT-4o Realtime API
        self.audio_format = "pcm16"  # 16-bit PCM
        self.sample_rate = 24000     # 24kHz
        self.channels = 1            # Mono
        
        # Audio processing callbacks
        self.audio_delta_callbacks: list[Callable] = []
        self.speech_detection_callbacks: list[Callable] = []
        
        logger.info("Realtime Audio Processor initialized")
    
    def register_audio_delta_callback(self, callback: Callable[[bytes, str], None]) -> None:
        """
        Register callback for audio delta processing.
        
        Args:
            callback: Function that takes (audio_bytes, session_id) -> None
        """
        self.audio_delta_callbacks.append(callback)
    
    def register_speech_detection_callback(self, callback: Callable[[bool, str], None]) -> None:
        """
        Register callback for speech detection events.
        
        Args:
            callback: Function that takes (is_speaking, session_id) -> None
        """
        self.speech_detection_callbacks.append(callback)
    
    async def process_input_audio(
        self, 
        audio_bytes: bytes, 
        session_id: str,
        format_hint: str = "pcm16"
    ) -> bytes:
        """
        Process incoming audio before sending to GPT-4o.
        
        Args:
            audio_bytes: Raw audio data
            session_id: Session identifier for tracking
            format_hint: Audio format hint
            
        Returns:
            Processed audio bytes ready for GPT-4o API
        """
        with tracer.start_as_current_span(
            "gpt4o.realtime.audio.input_processing",
            kind=SpanKind.INTERNAL,
            attributes={
                "rt.session.id": session_id,
                "audio.format": format_hint,
                "audio.size_bytes": len(audio_bytes),
            }
        ) as span:
            try:
                # Basic validation
                if not audio_bytes:
                    logger.warning(f"Empty audio data received for session {session_id}")
                    return b""
                
                # Convert to base64 for GPT-4o API
                processed_audio = audio_bytes
                
                # Optional: Apply audio preprocessing
                if self.enable_hybrid_processing and self.stt_pool:
                    # Could perform VAD or noise reduction here
                    processed_audio = await self._preprocess_audio(audio_bytes, session_id)
                
                span.set_attribute("audio.processed_size_bytes", len(processed_audio))
                logger.debug(f"Processed {len(audio_bytes)} bytes of input audio for session {session_id}")
                
                return processed_audio
                
            except Exception as e:
                span.record_exception(e)
                logger.error(f"Error processing input audio for session {session_id}: {e}")
                return audio_bytes  # Return original on error
    
    async def process_output_audio_delta(
        self, 
        audio_delta_base64: str, 
        session_id: str,
        response_id: str,
        item_id: str
    ) -> bytes:
        """
        Process audio delta from GPT-4o response.
        
        Args:
            audio_delta_base64: Base64-encoded audio chunk from GPT-4o
            session_id: Session identifier
            response_id: Response identifier
            item_id: Item identifier
            
        Returns:
            Decoded audio bytes ready for playback
        """
        with tracer.start_as_current_span(
            "gpt4o.realtime.audio.output_processing",
            kind=SpanKind.INTERNAL,
            attributes={
                "rt.session.id": session_id,
                "rt.response.id": response_id,
                "rt.item.id": item_id,
            }
        ) as span:
            try:
                # Decode base64 audio
                audio_bytes = base64.b64decode(audio_delta_base64)
                
                span.set_attribute("audio.decoded_size_bytes", len(audio_bytes))
                
                # Notify callbacks
                for callback in self.audio_delta_callbacks:
                    try:
                        await callback(audio_bytes, session_id)
                    except Exception as e:
                        logger.error(f"Error in audio delta callback: {e}")
                
                logger.debug(f"Processed audio delta: {len(audio_bytes)} bytes for session {session_id}")
                return audio_bytes
                
            except Exception as e:
                span.record_exception(e)
                logger.error(f"Error processing audio delta for session {session_id}: {e}")
                return b""
    
    async def handle_speech_detection(
        self, 
        is_speech_started: bool, 
        session_id: str,
        audio_start_ms: Optional[int] = None
    ) -> None:
        """
        Handle speech detection events from GPT-4o VAD.
        
        Args:
            is_speech_started: True if speech started, False if stopped
            session_id: Session identifier
            audio_start_ms: Milliseconds from start when speech was detected
        """
        with tracer.start_as_current_span(
            "gpt4o.realtime.audio.speech_detection",
            kind=SpanKind.INTERNAL,
            attributes={
                "rt.session.id": session_id,
                "speech.started": is_speech_started,
                "speech.audio_start_ms": audio_start_ms or 0,
            }
        ):
            # Notify callbacks
            for callback in self.speech_detection_callbacks:
                try:
                    await callback(is_speech_started, session_id)
                except Exception as e:
                    logger.error(f"Error in speech detection callback: {e}")
            
            if is_speech_started:
                logger.debug(f"Speech started in session {session_id}")
                # Could trigger interruption of TTS playback here
            else:
                logger.debug(f"Speech stopped in session {session_id}")
    
    async def fallback_to_existing_tts(
        self, 
        text: str, 
        session_id: str,
        voice: str = "en-US-AriaNeural"
    ) -> Optional[bytes]:
        """
        Fallback to existing TTS service if GPT-4o audio fails.
        
        Args:
            text: Text to synthesize
            session_id: Session identifier
            voice: Voice to use for synthesis
            
        Returns:
            Audio bytes from existing TTS service
        """
        if not self.tts_pool:
            logger.warning("No TTS pool available for fallback")
            return None
        
        with tracer.start_as_current_span(
            "gpt4o.realtime.audio.fallback_tts",
            kind=SpanKind.INTERNAL,
            attributes={
                "rt.session.id": session_id,
                "tts.voice": voice,
                "tts.text_length": len(text),
            }
        ) as span:
            try:
                # Use existing TTS pool
                async with self.tts_pool.get() as tts_client:
                    # Assuming existing TTS client has synthesize method
                    if hasattr(tts_client, 'synthesize_speech'):
                        audio_bytes = await tts_client.synthesize_speech(text, voice)
                        span.set_attribute("tts.audio_size_bytes", len(audio_bytes) if audio_bytes else 0)
                        logger.info(f"Fallback TTS generated {len(audio_bytes) if audio_bytes else 0} bytes for session {session_id}")
                        return audio_bytes
                    else:
                        logger.error("TTS client does not have synthesize_speech method")
                        return None
                        
            except Exception as e:
                span.record_exception(e)
                logger.error(f"Error in fallback TTS for session {session_id}: {e}")
                return None
    
    async def fallback_to_existing_stt(
        self, 
        audio_bytes: bytes, 
        session_id: str,
        language: str = "en-US"
    ) -> Optional[str]:
        """
        Fallback to existing STT service for transcription.
        
        Args:
            audio_bytes: Audio data to transcribe
            session_id: Session identifier
            language: Language code for transcription
            
        Returns:
            Transcribed text from existing STT service
        """
        if not self.stt_pool:
            logger.warning("No STT pool available for fallback")
            return None
        
        with tracer.start_as_current_span(
            "gpt4o.realtime.audio.fallback_stt",
            kind=SpanKind.INTERNAL,
            attributes={
                "rt.session.id": session_id,
                "stt.language": language,
                "stt.audio_size_bytes": len(audio_bytes),
            }
        ) as span:
            try:
                # Use existing STT pool
                async with self.stt_pool.get() as stt_client:
                    # Assuming existing STT client has transcribe method
                    if hasattr(stt_client, 'transcribe_audio'):
                        transcript = await stt_client.transcribe_audio(audio_bytes, language)
                        span.set_attribute("stt.transcript_length", len(transcript) if transcript else 0)
                        logger.info(f"Fallback STT transcribed {len(transcript) if transcript else 0} characters for session {session_id}")
                        return transcript
                    else:
                        logger.error("STT client does not have transcribe_audio method")
                        return None
                        
            except Exception as e:
                span.record_exception(e)
                logger.error(f"Error in fallback STT for session {session_id}: {e}")
                return None
    
    async def _preprocess_audio(self, audio_bytes: bytes, session_id: str) -> bytes:
        """
        Apply audio preprocessing before sending to GPT-4o.
        
        Args:
            audio_bytes: Raw audio data
            session_id: Session identifier
            
        Returns:
            Preprocessed audio bytes
        """
        # Placeholder for audio preprocessing logic
        # Could include:
        # - Noise reduction
        # - Volume normalization
        # - Format conversion
        # - VAD filtering
        
        logger.debug(f"Preprocessing audio for session {session_id}")
        return audio_bytes
    
    def create_audio_append_message(self, audio_bytes: bytes) -> Dict[str, Any]:
        """
        Create input_audio_buffer.append message for GPT-4o API.
        
        Args:
            audio_bytes: Audio data to send
            
        Returns:
            Message dictionary for GPT-4o API
        """
        audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
        
        return {
            "type": "input_audio_buffer.append",
            "audio": audio_base64
        }
    
    def create_audio_commit_message(self) -> Dict[str, Any]:
        """
        Create input_audio_buffer.commit message for GPT-4o API.
        
        Returns:
            Commit message dictionary for GPT-4o API
        """
        return {
            "type": "input_audio_buffer.commit"
        }
    
    def create_audio_clear_message(self) -> Dict[str, Any]:
        """
        Create input_audio_buffer.clear message for GPT-4o API.
        
        Returns:
            Clear message dictionary for GPT-4o API
        """
        return {
            "type": "input_audio_buffer.clear"
        }
    
    async def get_audio_format_info(self) -> Dict[str, Any]:
        """
        Get audio format information for client configuration.
        
        Returns:
            Audio format specification
        """
        return {
            "input_audio_format": self.audio_format,
            "output_audio_format": self.audio_format,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "bit_depth": 16,
            "encoding": "pcm"
        }