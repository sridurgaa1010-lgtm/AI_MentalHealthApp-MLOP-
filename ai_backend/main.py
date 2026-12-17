
import time

from fastapi import FastAPI
from pydantic import BaseModel, Field

from language_service import detect_language
from emotion_service import detect_emotion
from ml_emotion_service import predict_emotion
from intent_service import detect_intent
from response_service import generate_reply
from monitoring import log_prediction, summary


app = FastAPI(
    title="Supportify AI Backend",
    description="Multilingual student mental wellness support API",
    version="1.7.0"
)


class ChatTurn(BaseModel):
    role: str
    content: str


class StudentMessage(BaseModel):
    message: str
    language: str | None = None
    conversation_history: list[ChatTurn] = Field(default_factory=list)


# Accept both English names and the names displayed in the app.
LANGUAGE_NAMES = {
    "English": "English",
    "മലയാളം": "Malayalam",
    "Malayalam": "Malayalam",
    "ಕನ್ನಡ": "Kannada",
    "Kannada": "Kannada",
    "हिंदी": "Hindi",
    "Hindi": "Hindi",
    "தமிழ்": "Tamil",
    "Tamil": "Tamil",
    "తెలుగు": "Telugu",
    "Telugu": "Telugu",
}


@app.get("/")
def home():
    return {
        "message": "Welcome to Supportify AI Backend!",
        "status": "running"
    }


@app.post("/detect-language")
def detect_student_language(data: StudentMessage):
    return detect_language(data.message)


@app.post("/detect-emotion")
def detect_student_emotion(data: StudentMessage):
    return detect_emotion(data.message)


@app.post("/predict-emotion")
def predict_student_emotion(data: StudentMessage):
    start = time.perf_counter()
    result = predict_emotion(data.message)
    log_prediction("ml_model", result["emotion"], (time.perf_counter() - start) * 1000,
                   model_score=result["model_score"])
    return result


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return summary()


@app.post("/detect-intent")
def detect_student_intent(data: StudentMessage):
    return detect_intent(data.message)


@app.post("/chat")
def chat(data: StudentMessage):
    start = time.perf_counter()

    # Detect the language actually used in the message.
    detected_language = detect_language(data.message)

    emotion_result = detect_emotion(data.message)
    intent_result = detect_intent(data.message)

    # Use the language selected in the app when supplied.
    selected_language = LANGUAGE_NAMES.get(
        (data.language or "").strip()
    )

    response_language = selected_language or detected_language.get(
        "language", "English"
    )

    supported_languages = [
        "English", "Kannada", "Malayalam",
        "Hindi", "Tamil", "Telugu"
    ]

    if response_language not in supported_languages:
        response_language = "English"

    # Force the response service to use the selected language.
    # Native script is preferred for selected-language replies.
    response_language_result = {
        "language": response_language,
        "languages": [response_language],
        "method": "Script detection"
    }

    history = [
        turn.model_dump()
        for turn in data.conversation_history[-10:]
    ]

    response_result = generate_reply(
        data.message,
        response_language_result,
        emotion_result,
        intent_result,
        history
    )

    log_prediction("chat", emotion_result["emotion"], (time.perf_counter() - start) * 1000,
                   intent=intent_result["intent"], language=response_language,
                   fallback=response_result["response_style"] == "Fallback")

    return {
        "student_message": data.message,
        "detected_language": detected_language["language"],
        "detected_languages": detected_language["languages"],
        "selected_language": response_language,
        "detected_emotion": emotion_result["emotion"],
        "detected_intent": intent_result["intent"],
        "reply": response_result["reply"],
        "response_language": response_result["response_language"],
        "response_style": response_result["response_style"]
    }
