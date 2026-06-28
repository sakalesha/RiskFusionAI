import joblib
import os
import warnings

# Suppress sklearn warnings if model was trained on different version
warnings.filterwarnings("ignore", category=UserWarning)

class HistoricalClassifier:
    def __init__(self, model_path="models/historical_classifier.pkl"):
        self.model = None
        # Use absolute path to ensure it finds the model from any cwd
        base_dir = os.path.dirname(os.path.abspath(__file__))
        full_path = os.path.join(base_dir, model_path)
        
        if os.path.exists(full_path):
            try:
                self.model = joblib.load(full_path)
            except Exception as e:
                print(f"Failed to load HistoricalClassifier from {full_path}: {e}")
                
    def extract_features(self, facts: list) -> list:
        features = {
            "gas_level": 0.0,
            "rate_of_change": 0.0,
            "anomaly_score": 0.0,
            "has_permit": 0.0,
            "is_rising": 0.0
        }
        
        for fact in facts:
            # Fact might be a fact object, use its string repr for simplicity to match training,
            # or extract from object attributes.
            attr = getattr(fact, "attribute", None)
            val = getattr(fact, "value", None)
            
            if attr == "gas_h2s_level":
                features["gas_level"] = float(val) if val is not None else 0.0
            elif attr == "gas_h2s_rate_of_change":
                features["rate_of_change"] = float(val) if val is not None else 0.0
            elif attr == "anomaly_score":
                features["anomaly_score"] = float(val) if val is not None else 0.0
            elif attr == "has_active_permit":
                features["has_permit"] = 1.0
            elif attr == "gas_h2s_trend":
                if str(val) == "RISING":
                    features["is_rising"] = 1.0
                    
        return [
            features["gas_level"],
            features["rate_of_change"],
            features["anomaly_score"],
            features["has_permit"],
            features["is_rising"]
        ]

    def predict_risk_probability(self, facts: list) -> float:
        """
        Returns the probability (0.0 to 1.0) that the given facts constitute a real risk,
        based on historical confirm/reject operator feedback.
        Returns None if model is not loaded.
        """
        if self.model is None:
            return None
            
        feature_vector = self.extract_features(facts)
        # sklearn predict_proba returns [[prob_class_0, prob_class_1]]
        try:
            probs = self.model.predict_proba([feature_vector])
            return float(probs[0][1])
        except Exception as e:
            print(f"Error during classifier inference: {e}")
            return None

supervised_classifier = HistoricalClassifier()
