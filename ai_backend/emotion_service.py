
import re

EMOTION_KEYWORDS = {
    "Happy": [
        "happy", "happier", "joyful", "excited", "great",
        "wonderful", "good mood", "feeling good",
        "santhosham", "santosham", "khush", "khushi",
        "magizhchi", "magizhchiyaga", "santosha"
    ],

    "Sad": [
        "sad", "unhappy", "crying", "depressed",
        "heartbroken", "feeling low", "feeling down",
        "lonely", "hopeless", "azhugiren", "alugiren",
        "kashtam", "varutham", "dukhi", "udaas",
        "vishamam", "nannagilla"
    ],

    "Anxious": [
        "anxious", "anxiety", "nervous", "scared",
        "afraid", "fear", "worried", "worry",
        "overthinking", "panic", "uncertain",
        "bayama", "bayam", "acham", "bhayam",
        "dar lag", "ghabrahat", "pediyanu"
    ],

    "Stressed": [
        "stressed", "stress", "overwhelmed",
        "pressure", "tension", "exhausted",
        "too much pressure", "can't handle",
        "burnt out", "burned out", "too much work",
        "tumba tension", "romba tension",
        "bahut tension", "valare tension",
        "chala tension", "ottada"
    ],

    "Tired": [
        "tired", "tiredness", "fatigue", "fatigued",
        "drained", "exhausted", "no energy",
        "low energy", "sleepy", "worn out",
        "mentally tired", "physically tired",
        "can't sleep", "not sleeping"
    ],

    "Angry": [
        "angry", "anger", "furious", "irritated",
        "annoyed", "frustrated", "mad",
        "kovam", "kobam", "kopam", "gussa",
        "krodha", "deshyam"
    ]
}


def detect_emotion(text: str):
    message = text.casefold().strip()

    if not message:
        return {
            "emotion": "Neutral",
            "confidence": "Low",
            "method": "Keyword baseline"
        }

    normalised_message = re.sub(
        r"[^a-z0-9\s]",
        " ",
        message
    )

    normalised_message = re.sub(
        r"\s+",
        " ",
        normalised_message
    ).strip()

    scores = {}

    for emotion, keywords in EMOTION_KEYWORDS.items():
        score = 0

        for keyword in keywords:
            pattern = (
                r"(?<!\w)" +
                re.escape(keyword.casefold()) +
                r"(?!\w)"
            )

            if re.search(pattern, normalised_message):
                score += 1

        scores[emotion] = score

    best_emotion = max(scores, key=scores.get)

    if scores[best_emotion] == 0:
        best_emotion = "Neutral"

    return {
        "emotion": best_emotion,
        "confidence": "Low",
        "method": "Multilingual keyword baseline"
    }
