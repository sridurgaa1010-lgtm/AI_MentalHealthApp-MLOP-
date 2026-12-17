"""
Generates realistic API traffic so the monitoring dashboard / drift report
have something to show.

  python scripts/simulate_traffic.py --mode normal --n 60
  python scripts/simulate_traffic.py --mode drift  --n 120
  python scripts/simulate_traffic.py --feedback 25      (adds human corrections)
"""
import argparse
import json
import random
import urllib.request

NORMAL = [
    ("I am thrilled that my seniors appreciated my presentation", "Happy"),
    ("Such a pleasant evening with my cousins", "Happy"),
    ("I feel delighted about my internship offer", "Happy"),
    ("I feel gloomy and tearful since the morning", "Sad"),
    ("I miss my old school friends and feel empty", "Sad"),
    ("Nothing feels enjoyable anymore and I feel low", "Sad"),
    ("I am scared about tomorrow's oral test", "Anxious"),
    ("My hands are shaking before the interview", "Anxious"),
    ("I keep worrying whether I will pass the semester", "Anxious"),
    ("There are too many tasks and not enough hours", "Stressed"),
    ("The pressure of final year projects is heavy", "Stressed"),
    ("I am buried under submissions this month", "Stressed"),
    ("I am so annoyed with how the group treated me", "Angry"),
    ("I am furious about the unfair attendance rule", "Angry"),
    ("It really irritates me when people lie", "Angry"),
    ("I have a tutorial on Thursday morning", "Neutral"),
    ("The cafeteria opens at eight", "Neutral"),
    ("I am carrying my laptop to the lab", "Neutral"),
]
DRIFT = [  # skewed topic + out-of-domain / noisy text
    "exam pressure exam pressure too many exams",
    "deadline deadline deadline so much to submit",
    "asdf qwer zxcv hjkl", "lorem ipsum dolor sit amet consectetur",
    "xyz 123 456 789 000", "bitcoin price prediction tomorrow cricket score",
    "what is the capital of australia", "hmm", "ok ok ok ok ok",
    "I have so much work and no time at all pressure",
    "recipe for biryani with chicken and rice",
]


def post(base, path, payload):
    req = urllib.request.Request(base + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8001")
    ap.add_argument("--mode", choices=["normal", "drift"], default="normal")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--feedback", type=int, default=0)
    args = ap.parse_args()
    random.seed(7)

    if args.feedback:
        for i in range(args.feedback):
            text, label = random.choice(NORMAL)
            text = f"{text} (case {i})"
            pred = post(args.base, "/predict-emotion", {"message": text})
            post(args.base, "/feedback", {"message": text, "correct_emotion": label,
                                          "predicted_emotion": pred["emotion"], "consent": True})
        print(f"sent {args.feedback} feedback labels")
        return

    for _ in range(args.n):
        if args.mode == "normal":
            text = random.choice(NORMAL)[0]
        else:
            text = random.choice(DRIFT)
        post(args.base, "/predict-emotion", {"message": text})
    print(f"sent {args.n} {args.mode} requests to {args.base}")


if __name__ == "__main__":
    main()
