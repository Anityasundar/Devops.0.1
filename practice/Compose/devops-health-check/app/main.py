
from flask import Blueprint, jsonify
from datetime import datetime, timezone

main = Blueprint("main", __name__)


@main.route("/", methods=["GET"])
def home():
    return jsonify({
        "application": "DevOps Engieer Health Check API from github",
        "version": "1.0",
        "message": "Application is running"
    }), 200


@main.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "application": "devops-health-check",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200


@main.route("/ready", methods=["GET"])
def readiness():
    return jsonify({
        "status": "ready"
    }), 200

