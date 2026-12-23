import os
from flask import Flask, jsonify, render_template, request
from .db import init_db
from .repository import NoteRepository


def create_app(db_path: str = "notes.db") -> Flask:
    app = Flask(__name__,
                template_folder="templates",
                static_folder="static")
    app.config["DB_PATH"] = db_path

    init_db(db_path)
    repo = NoteRepository(db_path)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/api/notes", methods=["GET"])
    def get_notes():
        query = request.args.get("q")
        folder = request.args.get("folder")
        tag = request.args.get("tag")
        archived = request.args.get("archived", "0") in ("1", "true", "True")
        notes = repo.list_notes(query=query, folder=folder, tag=tag, archived=archived)
        return jsonify({"notes": notes})

    @app.route("/api/notes", methods=["POST"])
    def create_note():
        payload = request.get_json() or {}
        note = repo.create_note(payload)
        return jsonify({"note": note}), 201

    @app.route("/api/notes/<int:note_id>", methods=["GET"])
    def get_note(note_id: int):
        note = repo.get_note(note_id)
        if not note:
            return jsonify({"error": "Note not found"}), 404
        return jsonify({"note": note})

    @app.route("/api/notes/<int:note_id>", methods=["PUT"])
    def update_note(note_id: int):
        payload = request.get_json() or {}
        note = repo.update_note(note_id, payload)
        if not note:
            return jsonify({"error": "Note not found"}), 404
        return jsonify({"note": note})

    @app.route("/api/notes/<int:note_id>", methods=["DELETE"])
    def delete_note(note_id: int):
        success = repo.delete_note(note_id)
        if not success:
            return jsonify({"error": "Note not found"}), 404
        return jsonify({"success": True})

    @app.route("/api/meta", methods=["GET"])
    def get_meta():
        return jsonify({
            "folders": repo.get_folders(),
            "tags": repo.get_tags()
        })

    return app
