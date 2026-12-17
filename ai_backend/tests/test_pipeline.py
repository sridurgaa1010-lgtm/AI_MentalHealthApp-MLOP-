import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml_emotion_service import predict_emotion
from train_emotion_model import LABELS, load_data


class PipelineTests(unittest.TestCase):
    def test_data_is_valid(self):
        data = load_data()
        self.assertEqual(set(data["emotion"]), LABELS)

    def test_model_prediction(self):
        result = predict_emotion("I am nervous about my exams")
        self.assertIn(result["emotion"], LABELS)
        self.assertTrue(0 <= result["model_score"] <= 1)


if __name__ == "__main__":
    unittest.main()
