import json, os
from functools import lru_cache
import tensorflow as tf
from ai_model.preprocessing import load_image

class ModelUnavailable(Exception): pass

@lru_cache(maxsize=1)
def _load():
    path = "models/plant_disease_model.keras"
    if not os.path.exists(path):
        raise ModelUnavailable("Model not found. Train it first (see README).")
    return tf.keras.models.load_model(path), json.load(open("models/class_names.json"))

def predict(data):
    model, names = _load()
    prob = model.predict(load_image(data)[None], verbose=0)[0]
    i = int(prob.argmax()); conf = float(prob[i]) * 100
    plant, _, disease = names[i].partition("___")
    disease = disease.replace("_", " ")
    healthy = disease.lower() == "healthy"
    status = "Healthy" if healthy else "Disease Detected"
    if conf < float(os.getenv("CONFIDENCE_THRESHOLD", 70)): status = "Uncertain"
    tips = {"Healthy": ["Keep monitoring the plant regularly."],
            "Disease Detected": ["Remove affected leaves when appropriate.", "Avoid unnecessary leaf wetness.", "Seek local agricultural advice."],
            "Uncertain": ["Retake a clear photo of a single leaf.", "Ask a local agriculture officer."]}[status]
    return {"plant_name": plant.replace("_", " "), "disease_name": disease, "confidence": round(conf, 2),
            "status": status, "recommendations": tips}
