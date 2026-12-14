import io, os
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-that-is-long-enough-123"
import backend.app as server
from ai_model.predict import ModelUnavailable

def test_auth_and_missing_model(monkeypatch):
    c = server.app.test_client()
    user = {"full_name": "Test", "email": "t@example.com", "password": "password123"}
    assert c.post("/api/auth/register", json=user).status_code == 201
    token = c.post("/api/auth/login", json=user).get_json()["token"]
    assert c.get("/api/predict/history").status_code == 401
    def missing(data): raise ModelUnavailable("Model not found")
    monkeypatch.setattr(server, "predict", missing)
    r = c.post("/api/predict", headers={"Authorization": f"Bearer {token}"},
               data={"image": (io.BytesIO(b"\x89PNG0000"), "a.png")})
    assert r.status_code == 503
