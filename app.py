import os, re, uuid
from datetime import datetime
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from ai_model.predict import predict, ModelUnavailable

load_dotenv()
app = Flask(__name__)
app.config.update(SQLALCHEMY_DATABASE_URI=os.environ["DATABASE_URL"],
                  JWT_SECRET_KEY=os.environ["JWT_SECRET_KEY"], MAX_CONTENT_LENGTH=5 * 1024 * 1024)
CORS(app, origins=os.getenv("CORS_ORIGIN", "http://localhost:5173"))
db = SQLAlchemy(app); JWTManager(app)

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Prediction(db.Model):
    __tablename__ = "predictions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("users.id"), nullable=False, index=True)
    image_path = db.Column(db.String(255))
    plant_name = db.Column(db.String(80))
    disease_name = db.Column(db.String(120))
    confidence = db.Column(db.Float)
    prediction_status = db.Column(db.String(30))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    def json(self):
        return {"id": self.id, "plant_name": self.plant_name, "disease_name": self.disease_name,
                "confidence": self.confidence, "status": self.prediction_status, "date": self.created_at.isoformat() + "Z"}

def fail(msg, code=400): return jsonify(success=False, error=msg), code
def mine(): return Prediction.query.filter_by(user_id=int(get_jwt_identity()))

@app.post("/api/auth/register")
def register():
    d = request.get_json(silent=True) or {}
    name, email, pw = str(d.get("full_name", "")).strip(), str(d.get("email", "")).strip().lower(), str(d.get("password", ""))
    if not name or len(name) > 100 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(pw) < 8:
        return fail("Enter a name, a valid email and a password of 8+ characters.")
    if User.query.filter_by(email=email).first(): return fail("Email already registered.", 409)
    db.session.add(User(full_name=name, email=email, password_hash=generate_password_hash(pw))); db.session.commit()
    return jsonify(success=True), 201

@app.post("/api/auth/login")
def login():
    d = request.get_json(silent=True) or {}
    u = User.query.filter_by(email=str(d.get("email", "")).strip().lower()).first()
    if not u or not check_password_hash(u.password_hash, str(d.get("password", ""))): return fail("Wrong email or password.", 401)
    return jsonify(success=True, token=create_access_token(str(u.id)), name=u.full_name)

@app.get("/api/auth/profile")
@jwt_required()
def profile():
    u = db.get_or_404(User, int(get_jwt_identity()))
    return jsonify(full_name=u.full_name, email=u.email)

@app.post("/api/predict")
@jwt_required()
def make_prediction():
    f = request.files.get("image")
    ext = os.path.splitext(f.filename)[1].lower() if f else ""
    if ext not in {".jpg", ".jpeg", ".png"}: return fail("Upload a JPG or PNG image.")
    data = f.read()
    if not data.startswith((b"\xff\xd8\xff", b"\x89PNG")): return fail("File is not a valid image.")
    try: result = predict(data)
    except ModelUnavailable as e: return fail(str(e), 503)
    except Exception:
        app.logger.exception("prediction failed"); return fail("Could not process this image.", 422)
    os.makedirs("backend/uploads", exist_ok=True)
    path = f"backend/uploads/{uuid.uuid4().hex}{ext}"
    with open(path, "wb") as out: out.write(data)
    row = Prediction(user_id=int(get_jwt_identity()), image_path=path, plant_name=result["plant_name"],
                     disease_name=result["disease_name"], confidence=result["confidence"], prediction_status=result["status"])
    db.session.add(row); db.session.commit()
    return jsonify(success=True, id=row.id, **result)

@app.get("/api/predict/history")
@jwt_required()
def history():
    return jsonify([p.json() for p in mine().order_by(Prediction.id.desc()).limit(100)])

@app.delete("/api/predict/<int:pid>")
@jwt_required()
def delete(pid):
    p = mine().filter_by(id=pid).first_or_404()
    if os.path.exists(p.image_path): os.remove(p.image_path)
    db.session.delete(p); db.session.commit()
    return jsonify(success=True)

@app.get("/api/dashboard/stats")
@jwt_required()
def stats():
    count = lambda s: mine().filter_by(prediction_status=s).count()
    return jsonify(total=mine().count(), healthy=count("Healthy"), diseased=count("Disease Detected"))

from backend.extras import register_extras
register_extras(app, mine, Prediction)

with app.app_context(): db.create_all()
if __name__ == "__main__": app.run(port=5000)
