import csv, io, json
from collections import Counter
from pathlib import Path
from flask import Response, jsonify
from flask_jwt_extended import jwt_required

DISEASES = json.loads((Path(__file__).parent / "diseases.json").read_text())

def register_extras(app, mine, Prediction):
    @app.get("/api/diseases")
    def diseases():
        return jsonify(DISEASES)

    @app.get("/api/dashboard/distribution")
    @jwt_required()
    def distribution():
        rows = mine().filter(Prediction.prediction_status == "Disease Detected")
        return jsonify(Counter(f"{p.plant_name}: {p.disease_name}" for p in rows))

    @app.get("/api/reports/export")
    @jwt_required()
    def export():
        buf = io.StringIO(); w = csv.writer(buf)
        w.writerow(["id", "plant", "disease", "confidence", "status", "date_utc"])
        for p in mine().order_by(Prediction.id):
            w.writerow([p.id, p.plant_name, p.disease_name, p.confidence, p.prediction_status, p.created_at])
        return Response(buf.getvalue(), mimetype="text/csv")
