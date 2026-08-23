# feature_meta.py
#
# Single source of truth for the 13 model inputs — used by:
#   - app.py       (to build a human-readable summary of a submission)
#   - explain.py   (to label SHAP values with real feature names)
#   - chatbot.py   (to give the LLM a glossary it can explain to users)
#
# IMPORTANT: FEATURE_NAMES order must exactly match the column order the
# model was trained on / the order app.py builds input_data in.

FEATURE_NAMES = [
    "age", "sex", "cp", "trestbps", "chol", "fbs",
    "restecg", "thalach", "exang", "oldpeak", "slope", "ca", "thal",
]

FEATURE_INFO = {
    "age": "Age of the patient, in years.",
    "sex": "Biological sex (Male / Female).",
    "cp": "Chest pain type reported: typical angina, atypical angina, "
          "non-anginal pain, or asymptomatic.",
    "trestbps": "Resting blood pressure (mm Hg) recorded on admission.",
    "chol": "Serum cholesterol level (mg/dL).",
    "fbs": "Whether fasting blood sugar is above 120 mg/dL.",
    "restecg": "Resting electrocardiogram (ECG) result category.",
    "thalach": "Maximum heart rate (bpm) achieved during exercise testing.",
    "exang": "Whether exercise induced angina (chest pain).",
    "oldpeak": "ST depression induced by exercise relative to rest — "
               "an ECG measurement linked to reduced blood flow.",
    "slope": "Slope of the ST segment at peak exercise.",
    "ca": "Number of major vessels (0-4) shown by fluoroscopy.",
    "thal": "Thalassemia test result category.",
}

FEATURE_DISPLAY_NAMES = {
    "age": "Age",
    "sex": "Sex",
    "cp": "Chest Pain Type",
    "trestbps": "Resting Blood Pressure",
    "chol": "Cholesterol",
    "fbs": "Fasting Blood Sugar",
    "restecg": "Resting ECG",
    "thalach": "Max Heart Rate",
    "exang": "Exercise-Induced Angina",
    "oldpeak": "ST Depression (Oldpeak)",
    "slope": "ST Slope",
    "ca": "Number of Major Vessels",
    "thal": "Thalassemia Type"
}

# Maps the raw numeric form value back to the label shown in the dropdown,
# so the chatbot talks about "Male" / "Atypical Angina" instead of "1" / "1".
VALUE_LABELS = {
    "sex": {0: "Female", 1: "Male"},
    "cp": {0: "Typical Angina", 1: "Atypical Angina",
           2: "Non-anginal Pain", 3: "Asymptomatic"},
    "fbs": {0: "No", 1: "Yes"},
    "restecg": {0: "Normal", 1: "ST-T Wave Abnormality",
                2: "Left Ventricular Hypertrophy"},
    "exang": {0: "No", 1: "Yes"},
    "slope": {0: "Downsloping", 1: "Flat", 2: "Upsloping"},
    "thal": {0: "Normal", 1: "Fixed Defect",
             2: "Reversible Defect", 3: "Normal/Other"},
}


# Short, human-friendly display names used in the explanation chart/sentences.
FEATURE_DISPLAY_NAMES = {
    "age": "Age",
    "sex": "Sex",
    "cp": "Chest Pain Type",
    "trestbps": "Resting Blood Pressure",
    "chol": "Cholesterol",
    "fbs": "Fasting Blood Sugar",
    "restecg": "Resting ECG",
    "thalach": "Max Heart Rate",
    "exang": "Exercise-Induced Angina",
    "oldpeak": "ST Depression (Oldpeak)",
    "slope": "ST Slope",
    "ca": "Major Vessels (CA)",
    "thal": "Thalassemia",
}


def describe_input(form_values: dict) -> str:
    """
    Turn the raw {feature: value} dict built in app.py's /predict route
    into a plain-language, line-by-line summary the chatbot can read.
    """
    lines = []
    for feat in FEATURE_NAMES:
        val = form_values.get(feat)
        if feat in VALUE_LABELS:
            label = VALUE_LABELS[feat].get(int(val), val)
        else:
            label = val
        lines.append(f"- {feat}: {label}  ({FEATURE_INFO[feat]})")
    return "\n".join(lines)