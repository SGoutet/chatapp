# import httpx
import soundfile as sf

from config import settings

from pprint import pprint

from transformers import pipeline, WhisperProcessor, WhisperForConditionalGeneration


# input_speech = next(iter(ds))["audio"]
# input_features = processor(input_speech["array"], sampling_rate=input_speech["sampling_rate"], return_tensors="pt").input_features

# # generate token ids
# predicted_ids = model.generate(input_features, forced_decoder_ids=forced_decoder_ids)
# # decode token ids to text
# transcription = processor.batch_decode(predicted_ids)

# transcription = processor.batch_decode(predicted_ids, skip_special_tokens=True)

class WhisperTranscriber:
    _instance = None
    
    def __init__(self):
        # Load Whisper Turbo from HF Hub - choice of model can be changed here tiny, base, small, medium, large
        # self.pipe = pipeline("automatic-speech-recognition", model="openai/whisper-large-v3-turbo")
        # self.pipe = pipeline("automatic-speech-recognition", model="openai/whisper-base")
        # load model and processor
        self.processor = WhisperProcessor.from_pretrained("openai/whisper-tiny")
        self.model = WhisperForConditionalGeneration.from_pretrained("openai/whisper-tiny")
        self.model.config.forced_decoder_ids = None
        # # When forcing a specific language or task, use:
        # # forced_decoder_ids = processor.get_decoder_prompt_ids(language="french", task="transcribe")

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def transcribe(self, file_path: str) -> str:
        """Transcribe a voice recording using Hugging Face Whisper"""
        # Run transcription
        # result = self.pipe(file_path, return_language=True)
        # Load audio (should already be at 16kHz from frontend)
        speech, sr = sf.read(file_path)
        inputs = self.processor(speech, sampling_rate=sr, return_tensors="pt")

        # Generate output
        predicted_ids = self.model.generate(**inputs)

        # Decode transcription
        transcription = self.processor.batch_decode(predicted_ids, skip_special_tokens=True)[0]

        # Decode language token
        language_token = self.processor.tokenizer.decode(predicted_ids[0][0])
        print("Transcription:", transcription)
        print("Detected language token:", language_token)
        return f'{transcription} ({language_token})'

# async def transcribe_with_whisper(file_path: str) -> str:
#     """Transcribe a voice recording using Hugging Face Whisper 3 Turbo"""
#     # api_url = "https://api-inference.huggingface.co/models/openai/whisper-large-v3-turbo"
#     # print("Debug - Available settings:", {
#     #     'has_token': hasattr(settings, 'HF_API_TOKEN'),
#     #     'token_value': settings.HF_API_TOKEN if hasattr(settings, 'HF_API_TOKEN') else None
#     # })
#     # try:
#     #     hf_token = settings.HF_API_TOKEN
#     # except Exception:
#     #     raise HTTPException(status_code=500, detail="Hugging Face API token not set in HF_API_TOKEN environment variable or .env file")
#     # headers = {"Authorization": f"Bearer {hf_token}"}
#     # with open(file_path, "rb") as f:
#     #     audio_bytes = f.read()
#     # async with httpx.AsyncClient(timeout=120) as client:
#     #     response = await client.post(api_url, headers=headers, content=audio_bytes)
#     #     if response.status_code != 200:
#     #         raise HTTPException(status_code=500, detail=f"Transcription failed: {response.text}")
#     #     data = response.json()
#     #     # The output format may vary; try to extract the text
#     #     text = data.get("text") or data.get("transcription") or str(data)
#     # return text
#     # Load Whisper Turbo from HF Hub
#     pipe = pipeline("automatic-speech-recognition", model="openai/whisper-large-v3-turbo")

#     # Run transcription
#     result = pipe(file_path)
#     return result["text"]
