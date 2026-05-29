"""
Call Handler - Manages inbound call routing, speech processing, and call flow
Handles speech-to-text conversion and text-to-speech synthesis
"""
import logging
from typing import Optional, Dict
from datetime import datetime
import asyncio
from enum import Enum

logger = logging.getLogger(__name__)


class SpeechProvider(Enum):
    """Available speech processing providers"""
    GOOGLE_CLOUD = "google_cloud"
    AZURE = "azure"
    AWS = "aws"
    LOCAL = "local"  # Fallback for testing


class CallHandler:
    """
    Manages call flow:
    1. Receives incoming call
    2. Plays greeting message
    3. Captures voice input (speech-to-text)
    4. Processes with Voice Call Agent
    5. Generates response (text-to-speech)
    6. Outputs audio response
    7. Handles call end
    """
    
    def __init__(self, speech_provider: SpeechProvider = SpeechProvider.LOCAL):
        self.speech_provider = speech_provider
        self.speech_processor = self._initialize_speech_processor()
        self.call_timeouts = {}
        self.MAX_CALL_DURATION = 3600  # 1 hour max
        self.GREETING_MESSAGE = (
            "Hello and thank you for calling our support line. "
            "Please tell me what I can help you with today."
        )
        self.CLOSING_MESSAGE = (
            "Thank you for contacting us. We appreciate your feedback. "
            "Have a great day!"
        )
    
    def _initialize_speech_processor(self):
        """Initialize speech-to-text and text-to-speech processors"""
        try:
            if self.speech_provider == SpeechProvider.GOOGLE_CLOUD:
                return GoogleCloudSpeechProcessor()
            elif self.speech_provider == SpeechProvider.AZURE:
                return AzureSpeechProcessor()
            elif self.speech_provider == SpeechProvider.AWS:
                return AWSSpeechProcessor()
            else:
                return LocalSpeechProcessor()
        except Exception as e:
            logger.warning(f"Failed to initialize {self.speech_provider.value} processor, using local: {e}")
            return LocalSpeechProcessor()
    
    def generate_greeting_audio(self) -> bytes:
        """Generate greeting message audio"""
        return self.speech_processor.text_to_speech(self.GREETING_MESSAGE)
    
    def generate_response_audio(self, text: str) -> bytes:
        """Convert agent response text to speech audio"""
        return self.speech_processor.text_to_speech(text)
    
    def generate_closing_audio(self) -> bytes:
        """Generate closing message audio"""
        return self.speech_processor.text_to_speech(self.CLOSING_MESSAGE)
    
    def process_voice_input(self, audio_data: bytes) -> Optional[str]:
        """Convert voice audio to text"""
        try:
            text = self.speech_processor.speech_to_text(audio_data)
            logger.info(f"Speech processed: {text[:50]}...")
            return text
        except Exception as e:
            logger.error(f"Error processing speech: {e}")
            return None
    
    def is_silence(self, audio_data: bytes, threshold: int = 500) -> bool:
        """Detect if audio is essentially silence"""
        # Simplified silence detection - check audio energy level
        if len(audio_data) < threshold:
            return True
        return False


class GoogleCloudSpeechProcessor:
    """Google Cloud Speech-to-Text and Text-to-Speech integration"""
    
    def __init__(self):
        try:
            from google.cloud import speech_v1, texttospeech_v1
            self.speech_client = speech_v1.SpeechClient()
            self.tts_client = texttospeech_v1.TextToSpeechClient()
            logger.info("Google Cloud Speech processors initialized")
        except ImportError:
            logger.warning("Google Cloud libraries not installed")
            raise
    
    def speech_to_text(self, audio_data: bytes) -> str:
        """Convert speech audio to text"""
        try:
            from google.cloud import speech_v1
            
            audio = speech_v1.RecognitionAudio(content=audio_data)
            config = speech_v1.RecognitionConfig(
                encoding=speech_v1.RecognitionConfig.AudioEncoding.LINEAR16,
                sample_rate_hertz=16000,
                language_code="en-US",
            )
            
            response = self.speech_client.recognize(config=config, audio=audio)
            
            if response.results:
                transcript = response.results[0].alternatives[0].transcript
                return transcript
            return ""
        except Exception as e:
            logger.error(f"Google Cloud speech-to-text error: {e}")
            return ""
    
    def text_to_speech(self, text: str) -> bytes:
        """Convert text to speech audio"""
        try:
            from google.cloud import texttospeech_v1
            
            input_text = texttospeech_v1.SynthesisInput(text=text)
            voice = texttospeech_v1.VoiceSelectionParams(
                language_code="en-US",
                ssml_gender=texttospeech_v1.SsmlVoiceGender.NEUTRAL,
            )
            audio_config = texttospeech_v1.AudioConfig(
                audio_encoding=texttospeech_v1.AudioEncoding.MP3,
            )
            
            response = self.tts_client.synthesize_speech(
                input=input_text, voice=voice, audio_config=audio_config
            )
            
            return response.audio_content
        except Exception as e:
            logger.error(f"Google Cloud text-to-speech error: {e}")
            return b""


class AzureSpeechProcessor:
    """Azure Speech Services integration"""
    
    def __init__(self):
        try:
            import azure.cognitiveservices.speech as speechsdk
            self.speech_config = speechsdk.SpeechConfig(
                subscription=self._get_azure_key(),
                region=self._get_azure_region()
            )
            logger.info("Azure Speech processor initialized")
        except ImportError:
            logger.warning("Azure Speech SDK not installed")
            raise
    
    def _get_azure_key(self) -> str:
        import os
        return os.getenv("AZURE_SPEECH_KEY", "")
    
    def _get_azure_region(self) -> str:
        import os
        return os.getenv("AZURE_SPEECH_REGION", "eastus")
    
    def speech_to_text(self, audio_data: bytes) -> str:
        """Convert speech to text using Azure"""
        try:
            import azure.cognitiveservices.speech as speechsdk
            
            audio_stream = speechsdk.AudioStream.create_push_stream()
            audio_stream.write(audio_data)
            audio_stream.close()
            
            speech_recognizer = speechsdk.SpeechRecognizer(
                speech_config=self.speech_config,
                audio_config=speechsdk.audio.AudioConfig(stream=audio_stream)
            )
            
            result = speech_recognizer.recognize_once()
            
            if result.reason == speechsdk.ResultReason.RecognizedSpeech:
                return result.text
            return ""
        except Exception as e:
            logger.error(f"Azure speech-to-text error: {e}")
            return ""
    
    def text_to_speech(self, text: str) -> bytes:
        """Convert text to speech using Azure"""
        try:
            import azure.cognitiveservices.speech as speechsdk
            import io
            
            synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=self.speech_config,
                audio_config=speechsdk.audio.AudioOutputConfig(use_default_speaker=False)
            )
            
            result = synthesizer.speak_text_async(text).get()
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                return result.audio_data
            return b""
        except Exception as e:
            logger.error(f"Azure text-to-speech error: {e}")
            return b""


class AWSSpeechProcessor:
    """AWS Polly and Transcribe integration"""
    
    def __init__(self):
        try:
            import boto3
            self.transcribe_client = boto3.client('transcribe')
            self.polly_client = boto3.client('polly')
            logger.info("AWS Speech processors initialized")
        except ImportError:
            logger.warning("AWS SDK not installed")
            raise
    
    def speech_to_text(self, audio_data: bytes) -> str:
        """Convert speech to text using AWS Transcribe"""
        try:
            import boto3
            import uuid
            
            s3_key = f"audio/{uuid.uuid4()}.wav"
            s3_client = boto3.client('s3')
            s3_client.put_object(Body=audio_data, Bucket='support-audio-bucket', Key=s3_key)
            
            response = self.transcribe_client.start_transcription_job(
                TranscriptionJobName=str(uuid.uuid4()),
                Media={'MediaFileUri': f's3://support-audio-bucket/{s3_key}'},
                MediaFormat='wav',
                LanguageCode='en-US'
            )
            
            # For simplicity, return transcription job ID
            # In production, implement async polling
            return f"Transcription job: {response['TranscriptionJob']['TranscriptionJobName']}"
        except Exception as e:
            logger.error(f"AWS speech-to-text error: {e}")
            return ""
    
    def text_to_speech(self, text: str) -> bytes:
        """Convert text to speech using AWS Polly"""
        try:
            response = self.polly_client.synthesize_speech(
                Text=text,
                OutputFormat='mp3',
                VoiceId='Joanna'
            )
            
            return response['AudioStream'].read()
        except Exception as e:
            logger.error(f"AWS text-to-speech error: {e}")
            return b""


class LocalSpeechProcessor:
    """Local speech processing - fallback for testing"""
    
    def __init__(self):
        try:
            import pyttsx3
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', 150)
            logger.info("Local speech processor (pyttsx3) initialized")
        except ImportError:
            logger.warning("pyttsx3 not installed - text-to-speech will be simulated")
            self.engine = None
    
    def speech_to_text(self, audio_data: bytes) -> str:
        """
        Local speech-to-text - simulated for testing
        In production, use real API
        """
        logger.info("Local STT: Would process audio_data in production")
        return "[Simulated speech input - replace with real speech-to-text API]"
    
    def text_to_speech(self, text: str) -> bytes:
        """
        Local text-to-speech using pyttsx3
        Returns simulated audio bytes
        """
        if not self.engine:
            logger.warning("pyttsx3 not available - returning simulated audio")
            return f"[Audio: {text[:50]}...]".encode()
        
        try:
            import io
            self.engine.save_to_file(text, 'temp_audio.wav')
            self.engine.runAndWait()
            
            with open('temp_audio.wav', 'rb') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Local TTS error: {e}")
            return f"[Audio: {text[:50]}...]".encode()


# Global instance
call_handler = CallHandler()
