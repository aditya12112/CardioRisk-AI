import os
from flask import Flask, render_template, request, session, jsonify, send_file, redirect, url_for, flash
from dotenv import load_dotenv
import mysql.connector

import db
import auth
import predictor
import pdf_report
from feature_meta import FEATURE_NAMES, FEATURE_DISPLAY_NAMES, VALUE_LABELS, describe_input
import chatbot

load_dotenv()  # reads a local .env file in dev; on a real host, set env vars directly

app = Flask(__name__)
# Needed for session (used to remember the user's last prediction for the chatbot
# and user auth). Set FLASK_SECRET_KEY in your environment for production.
app.secret_key = os.environ.get("FLASK_SECRET_KEY", os.urandom(24))

# Initialize DB connection teardown
db.init_app(app)

# Register Authentication Blueprint
app.register_blueprint(auth.bp)

# Human-readable labels for the explanation method, shown in the UI instead
# of the raw internal strings ("shap_tree", "manual_occlusion", etc.)
_EXPLANATION_METHOD_LABELS = {
    "shap_tree": "SHAP feature attribution",
    "shap_generic": "SHAP feature attribution",
    "manual_occlusion": "comparative feature analysis",
    "unavailable": "an unavailable explanation method",
}


@app.route("/")
def landing():
    """Public landing page."""
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("landing.html")


@app.route("/dashboard")
@auth.login_required
def dashboard():
    """User dashboard summarizing past predictions."""
    user_id = session["user_id"]
    total = db.count_predictions_for_user(user_id)
    recent = db.get_predictions_by_user(user_id, limit=5)
    return render_template(
        "dashboard.html",
        user_name=session.get("user_name"),
        total=total,
        recent=recent,
        active="dashboard"
    )


@app.route("/predict", methods=["GET", "POST"])
@auth.login_required
def predict():
    """Gated prediction form (GET) and ML run logic (POST)."""
    if request.method == "POST":
        try:
            # Parse form values
            age = float(request.form["age"])
            sex = int(request.form["sex"])
            cp = int(request.form["cp"])
            trestbps = float(request.form["trestbps"])
            chol = float(request.form["chol"])
            fbs = int(request.form["fbs"])
            restecg = int(request.form["restecg"])
            thalach = float(request.form["thalach"])
            exang = int(request.form["exang"])
            oldpeak = float(request.form["oldpeak"])
            slope = int(request.form["slope"])
            ca = int(request.form["ca"])
            thal = int(request.form["thal"])
        except (ValueError, KeyError):
            return render_template(
                "predict.html",
                form_data=request.form,
                error="All fields are required. Please check that you filled in all patient vitals, symptoms, and diagnostic test results before submitting.",
                active="predict"
            )

        form_values = {
            "age": age, "sex": sex, "cp": cp, "trestbps": trestbps, "chol": chol,
            "fbs": fbs, "restecg": restecg, "thalach": thalach, "exang": exang,
            "oldpeak": oldpeak, "slope": slope, "ca": ca, "thal": thal,
        }

        # Make prediction using our single source of truth predictor
        res = predictor.run_prediction(form_values)

        # Save to database
        user_id = session["user_id"]
        pred_id = db.save_prediction(
            user_id=user_id,
            form_values=form_values,
            prediction=res["result"],
            probability=res["probability"],
            model_name=predictor.MODEL_NAME
        )

        # Cache in session so the welcome chat message and direct PDF route can reference it
        session["last_prediction"] = {
            "result": res["result"],
            "probability": res["probability"],
            "inputs": res["inputs_summary"],
            "top_features": res["top_features_raw"],
            "form_values": form_values,
            "explanation_items": res["explanation_items"],
            "explanation_method": res["explanation_method"],
            "prediction_id": pred_id
        }

        explanation_method_label = _EXPLANATION_METHOD_LABELS.get(
            res["explanation_method"], res["explanation_method"]
        )

        return render_template(
            "result.html",
            result=res["result"],
            probability=res["probability"],
            explanation_method_label=explanation_method_label,
            explanation_items=res["explanation_items"],
            explanation_sentences=res["explanation_sentences"],
            prediction_id=pred_id,
            active="predict"
        )

    return render_template("predict.html", form_data={}, active="predict")


@app.route("/history")
@auth.login_required
def history():
    """Display user's complete prediction history."""
    user_id = session["user_id"]
    predictions = db.get_predictions_by_user(user_id)
    return render_template("history.html", predictions=predictions, active="history")


@app.route("/history/<int:pred_id>")
@auth.login_required
def history_detail(pred_id):
    """Inspect detailed model inputs and explanations for a past prediction."""
    user_id = session["user_id"]
    record = db.get_prediction_by_id_for_user(pred_id, user_id)
    if not record:
        flash("Prediction record not found.", "error")
        return redirect(url_for("history"))

    # Reconstruct raw inputs from DB
    form_values = {f: record[f] for f in FEATURE_NAMES}
    res = predictor.run_prediction(form_values)

    return render_template(
        "history_detail.html",
        result=record["prediction"],
        probability=record["probability"],
        prediction_id=pred_id,
        record=record,
        explanation_items=res["explanation_items"],
        explanation_sentences=res["explanation_sentences"],
        explanation_method=res["explanation_method"],
        active="history"
    )


@app.route("/history/<int:pred_id>/pdf")
@auth.login_required
def history_pdf(pred_id):
    """Download a clinical PDF report for a saved prediction record."""
    user_id = session["user_id"]
    record = db.get_prediction_by_id_for_user(pred_id, user_id)
    if not record:
        flash("Prediction record not found.", "error")
        return redirect(url_for("history"))

    form_values = {f: record[f] for f in FEATURE_NAMES}
    res = predictor.run_prediction(form_values)

    try:
        created_str = record["created_at"].strftime("%Y-%m-%d %H:%M:%S") if hasattr(record["created_at"], "strftime") else str(record["created_at"])
        pdf_buffer = pdf_report.generate_pdf_report(
            patient_values=form_values,
            result=record["prediction"],
            probability=record["probability"],
            model_name=record["model_name"],
            created_at=created_str,
            explanation_items=res["explanation_items"]
        )
        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"Patient_Report_{pred_id}.pdf"
        )
    except Exception:
        app.logger.exception("Error generating PDF from history")
        return "An error occurred while generating the report.", 500


@app.route("/history/<int:pred_id>/delete", methods=["POST"])
@auth.login_required
def history_delete(pred_id):
    """Delete a prediction record from history."""
    user_id = session["user_id"]
    deleted = db.delete_prediction_for_user(pred_id, user_id)
    if deleted:
        flash("Prediction record deleted successfully.", "success")
    else:
        flash("Failed to delete record.", "error")
    return redirect(url_for("history"))


# --- Chat endpoint used by the floating AI Health Assistant widget ---
@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()
    history = data.get("history") or []

    if not user_message:
        return jsonify({"reply": "Please type a question."}), 400

    prediction_context = session.get("last_prediction")

    reply = chatbot.get_chat_response(
        user_message=user_message,
        history=history,
        prediction_context=prediction_context,
    )

    return jsonify({"reply": reply})


@app.route("/generate-report")
@auth.login_required
def generate_report():
    """Generates report from last active session prediction."""
    import io
    prediction_data = session.get("last_prediction")
    if not prediction_data:
        return "No prediction data found in session. Please run a prediction first.", 400

    try:
        pdf_buffer = pdf_report.generate_pdf_report(
            patient_values=prediction_data["form_values"],
            result=prediction_data["result"],
            probability=prediction_data["probability"],
            model_name=predictor.MODEL_NAME,
            created_at="Just now",
            explanation_items=prediction_data["explanation_items"]
        )
        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="Patient_Report.pdf"
        )
    except Exception:
        app.logger.exception("Error generating PDF")
        return "An error occurred while generating the report.", 500


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)