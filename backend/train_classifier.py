import json
import re
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

def extract_features(facts: list) -> dict:
    """
    Parses serialized facts like "Fact('Zone A', 'gas_h2s_level', 9.5)"
    Returns a dictionary of numeric features.
    """
    features = {
        "gas_level": 0.0,
        "rate_of_change": 0.0,
        "anomaly_score": 0.0,
        "has_permit": 0.0,
        "is_rising": 0.0
    }
    
    for fact in facts:
        # Check if fact is a dictionary from the updated JSON format
        if isinstance(fact, dict):
            attr = fact.get("attribute")
            val_str = str(fact.get("value")).strip("'\"")
            
            if attr == "gas_h2s_level":
                features["gas_level"] = float(val_str)
            elif attr == "gas_h2s_rate_of_change":
                features["rate_of_change"] = float(val_str)
            elif attr == "anomaly_score":
                features["anomaly_score"] = float(val_str)
            elif attr == "has_active_permit":
                features["has_permit"] = 1.0
            elif attr == "gas_h2s_trend":
                if val_str == "RISING":
                    features["is_rising"] = 1.0
                    
    return features

def load_data():
    X = []
    y = []
    
    # Load confirmed risks (Class 1)
    try:
        with open("candidate_rules.jsonl", "r") as f:
            for line in f:
                record = json.loads(line)
                facts = record.get("facts_present", [])
                feat_dict = extract_features(facts)
                X.append([
                    feat_dict["gas_level"],
                    feat_dict["rate_of_change"],
                    feat_dict["anomaly_score"],
                    feat_dict["has_permit"],
                    feat_dict["is_rising"]
                ])
                y.append(1)
    except FileNotFoundError:
        print("candidate_rules.jsonl not found.")

    # Load rejected risks (Class 0)
    try:
        with open("rejected_risks.jsonl", "r") as f:
            for line in f:
                record = json.loads(line)
                facts = record.get("facts_present", [])
                feat_dict = extract_features(facts)
                X.append([
                    feat_dict["gas_level"],
                    feat_dict["rate_of_change"],
                    feat_dict["anomaly_score"],
                    feat_dict["has_permit"],
                    feat_dict["is_rising"]
                ])
                y.append(0)
    except FileNotFoundError:
        print("rejected_risks.jsonl not found.")
        
    return np.array(X), np.array(y)

def train():
    X, y = load_data()
    if len(X) == 0:
        print("No training data available.")
        return
        
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Train lightweight RandomForest
    clf = RandomForestClassifier(n_estimators=50, max_depth=5, random_state=42)
    clf.fit(X_train, y_train)
    
    y_pred = clf.predict(X_test)
    print("Classification Report:")
    print(classification_report(y_test, y_pred))
    
    # Save the model
    joblib.dump(clf, "models/historical_classifier.pkl")
    print("Model saved to models/historical_classifier.pkl")

if __name__ == "__main__":
    train()
