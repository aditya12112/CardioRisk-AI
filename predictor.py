# predictor.py
#
# Wraps the existing trained model + explanation logic in one function,
# run_prediction(), so every place that needs a prediction (the live form,
# a saved history record, a PDF export) calls the exact same code path
# against the exact same model. Nothing here retrains or replaces the model
# in model/heart_model.pkl.

import joblib
import numpy as np

from feature_meta import FEATURE_NAMES, FEATURE_DISPLAY_NAMES, VALUE_LABELS, describe_input
from explain import load_background, explain_prediction, describe_impacts

MODEL_PATH = "model/heart_model.pkl"

# Loaded once at process startup — same model file as before, unchanged.
model = joblib.load(MODEL_PATH)
MODEL_NAME = type(model).__name__

# Background sample used only for explanations (SHAP masker / manual
# occlusion "typical value"). None if heart.csv isn't present.
BACKGROUND_DATA = load_background("heart.csv", FEATURE_NAMES)


def build_explanation_items(explanation, form_values, top_n=5):
    items = []
    for name, impact in explanation["top_features"][:top_n]:
        raw_val = form_values.get(name)
        if name in VALUE_LABELS:
            display_val = VALUE_LABELS[name].get(int(raw_val), raw_val)
        else:
            display_val = raw_val
        items.append({
            "feature": name,
            "friendly_name": FEATURE_DISPLAY_NAMES.get(name, name),
            "value": display_val,
            "impact": round(impact, 2),
            "abs_impact": round(abs(impact), 2),
            "direction": "increase" if impact > 0 else "decrease",
        })
    return items


def run_prediction(form_values, top_n=5):
    """
    form_values: dict of the 13 raw feature values, correctly typed
    (floats for age/trestbps/chol/thalach/oldpeak, ints for the rest) —
    whether freshly submitted or reconstructed from a saved DB row.

    Returns a dict with the prediction, probability, and explanation —
    always computed live from the real model, never stored/invented values.
    """
    input_data = np.array([[form_values[f] for f in FEATURE_NAMES]])

    prediction_class = model.predict(input_data)[0]
    probability = float(model.predict_proba(input_data)[0][1] * 100)
    result = "Higher Risk" if prediction_class == 1 else "Lower Risk"

    explanation = explain_prediction(
        model, input_data, FEATURE_NAMES,
        background_df=BACKGROUND_DATA, top_n=top_n,
    )
    explanation_items = build_explanation_items(explanation, form_values, top_n)
    explanation_sentences = describe_impacts(explanation_items)

    return {
        "result": result,
        "probability": round(probability, 2),
        "explanation_method": explanation["method"],
        "explanation_items": explanation_items,
        "explanation_sentences": explanation_sentences,
        "inputs_summary": describe_input(form_values),
        "top_features_raw": explanation["top_features"],
    }