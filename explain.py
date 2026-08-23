# explain.py
#
# Best-effort SHAP/Occlusion explanation for a single prediction.
# If SHAP is unavailable or unsupported, it falls back to a model-agnostic
# feature occlusion comparison against a background dataset's median patient profile.

import os
import pandas as pd
import numpy as np

def load_background(filepath="heart.csv", feature_names=None):
    """
    Loads background sample data from heart.csv to find typical patient values.
    """
    if not os.path.exists(filepath):
        return None
    try:
        df = pd.read_csv(filepath)
        if "target" in df.columns:
            df = df.drop(columns="target")
        if feature_names:
            df = df[feature_names]
        return df
    except Exception as e:
        print("Error loading background data:", e)
        return None

def explain_prediction(model, input_data, feature_names, background_df=None, top_n=5):
    """
    Returns a dictionary with the explanation method and sorted top feature contributions:
    {
      "method": str,
      "top_features": [(feature_name, impact_value), ...]
    }
    """
    # 1. Try SHAP first
    try:
        import shap
        explainer = shap.Explainer(model, feature_names=feature_names)
        shap_values = explainer(input_data)
        values = shap_values.values[0]
        # Classifiers can return shap values per class (e.g. shape [n_features, 2]).
        # Use the "positive class" (index 1 = higher risk) slice when present.
        if getattr(values, "ndim", 1) > 1:
            values = values[:, 1]
        
        pairs = [(name, float(val)) for name, val in zip(feature_names, values)]
        pairs.sort(key=lambda p: abs(p[1]), reverse=True)
        return {
            "method": "SHAP (Tree/Linear Explainer)",
            "top_features": pairs[:top_n]
        }
    except Exception as e:
        print("SHAP explainer not available or failed. Falling back to feature occlusion:", e)

    # 2. Model-Agnostic Occlusion Fallback
    try:
        original_prob = float(model.predict_proba(input_data)[0][1])
        typical_values = {}
        if background_df is not None and not background_df.empty:
            for col in feature_names:
                typical_values[col] = float(background_df[col].median())
        else:
            # Safe defaults matching the median of typical heart disease patients
            typical_values = {
                "age": 54.0, "sex": 1.0, "cp": 1.0, "trestbps": 130.0, "chol": 240.0,
                "fbs": 0.0, "restecg": 1.0, "thalach": 150.0, "exang": 0.0, "oldpeak": 0.8,
                "slope": 1.0, "ca": 0.0, "thal": 2.0
            }

        pairs = []
        for j, col in enumerate(feature_names):
            occluded_input = input_data.copy()
            occluded_input[0][j] = typical_values[col]
            occluded_prob = float(model.predict_proba(occluded_input)[0][1])
            # Impact: how much the actual value shifted the probability from baseline
            # (original_prob - occluded_prob)
            impact = (original_prob - occluded_prob) * 100.0  # in percentage points
            pairs.append((col, impact))

        # Sort by absolute impact
        pairs.sort(key=lambda p: abs(p[1]), reverse=True)
        return {
            "method": "Typical Value Comparison (Feature Occlusion)",
            "top_features": pairs[:top_n]
        }
    except Exception as e:
        print("Occlusion fallback failed:", e)
        return {
            "method": "No explanation available",
            "top_features": []
        }

def describe_impacts(explanation_items):
    """
    Generate readable, professional, and clinically appropriate text descriptions of the feature impacts.
    """
    sentences = []
    
    # Custom templates for each clinical feature
    templates = {
        "age": "Age of <strong>{val} years</strong>",
        "sex": "Biological sex recorded as <strong>{val}</strong>",
        "cp": "Chest pain type categorized as <strong>{val}</strong>",
        "trestbps": "Resting blood pressure of <strong>{val} mmHg</strong>",
        "chol": "Serum cholesterol of <strong>{val} mg/dL</strong>",
        "fbs": "Fasting blood sugar > 120 mg/dL (<strong>{val}</strong>)",
        "restecg": "Resting ECG results showing <strong>{val}</strong>",
        "thalach": "Maximum heart rate of <strong>{val} bpm</strong>",
        "exang": "Presence of exercise-induced angina (<strong>{val}</strong>)",
        "oldpeak": "ST depression measurement of <strong>{val} mm</strong>",
        "slope": "Peak exercise ST segment slope categorized as <strong>{val}</strong>",
        "ca": "Number of major vessels (<strong>{val}</strong>) visible on fluoroscopy",
        "thal": "Thalassemia test result showing <strong>{val}</strong>"
    }

    for item in explanation_items:
        feat = item["feature"]
        val = item["value"]
        direction = item["direction"] # "increase" or "decrease"
        
        val_str = f"{val:.1f}" if isinstance(val, float) else str(val)
        
        # Get template or default
        template = templates.get(feat, f"<strong>{item['friendly_name']}</strong> of <strong>{val_str}</strong>")
        phrasing = template.format(val=val_str)
        
        if direction == "increase":
            sentences.append(f"{phrasing} contributed to a <strong>higher</strong> risk estimation.")
        else:
            sentences.append(f"{phrasing} was associated with a <strong>lower</strong> risk estimation.")
            
    return sentences