from flask import Flask, jsonify


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index():
        return jsonify(
            service="boostmon",
            health="/health",
            api="/api/v1",
        )

    @app.get("/health")
    def health():
        return jsonify(status="ok", service="boostmon")

    @app.get("/api/v1")
    def api_v1():
        return jsonify(service="boostmon", version="0.1.0")

    return app


app = create_app()
