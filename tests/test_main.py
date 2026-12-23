import os
import tempfile
import pytest
from notes.app import create_app
from notes.repository import NoteRepository


@pytest.fixture
def temp_db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    yield path
    if os.path.exists(path):
        os.remove(path)


@pytest.fixture
def client(temp_db):
    app = create_app(db_path=temp_db)
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_create_and_get_note(client):
    payload = {
        "title": "Architecture Guidelines",
        "content": "Write concise, clean, modular Python.",
        "folder": "Engineering",
        "color": "#ffffff",
        "tags": ["python", "clean-code"]
    }
    response = client.post("/api/notes", json=payload)
    assert response.status_code == 201
    data = response.get_json()["note"]
    assert data["title"] == "Architecture Guidelines"
    assert data["folder"] == "Engineering"
    assert set(data["tags"]) == {"python", "clean-code"}

    # Retrieve note
    get_res = client.get(f"/api/notes/{data['id']}")
    assert get_res.status_code == 200
    assert get_res.get_json()["note"]["title"] == "Architecture Guidelines"


def test_update_note(client):
    res = client.post("/api/notes", json={"title": "Draft", "content": "Init"})
    note_id = res.get_json()["note"]["id"]

    update_res = client.put(f"/api/notes/{note_id}", json={
        "title": "Published Note",
        "content": "Updated contents",
        "is_pinned": True
    })
    assert update_res.status_code == 200
    updated = update_res.get_json()["note"]
    assert updated["title"] == "Published Note"
    assert updated["is_pinned"] is True


def test_delete_note(client):
    res = client.post("/api/notes", json={"title": "Temporary"})
    note_id = res.get_json()["note"]["id"]

    del_res = client.delete(f"/api/notes/{note_id}")
    assert del_res.status_code == 200

    get_res = client.get(f"/api/notes/{note_id}")
    assert get_res.status_code == 404


def test_filtering_and_search(client):
    client.post("/api/notes", json={"title": "Alpha meeting", "content": "Discuss release", "folder": "Work", "tags": ["q1"]})
    client.post("/api/notes", json={"title": "Grocery shopping", "content": "Milk, eggs", "folder": "Personal", "tags": ["home"]})

    # Search by text
    res_q = client.get("/api/notes?q=release")
    notes_q = res_q.get_json()["notes"]
    assert len(notes_q) == 1
    assert notes_q[0]["title"] == "Alpha meeting"

    # Filter by folder
    res_f = client.get("/api/notes?folder=Personal")
    notes_f = res_f.get_json()["notes"]
    assert len(notes_f) == 1
    assert notes_f[0]["title"] == "Grocery shopping"

    # Filter by tag
    res_t = client.get("/api/notes?tag=q1")
    notes_t = res_t.get_json()["notes"]
    assert len(notes_t) == 1
    assert notes_t[0]["title"] == "Alpha meeting"


def test_metadata_endpoint(client):
    client.post("/api/notes", json={"title": "Test", "folder": "Research", "tags": ["ai", "ml"]})
    res = client.get("/api/meta")
    assert res.status_code == 200
    meta = res.get_json()
    assert "Research" in meta["folders"]
    assert "ai" in meta["tags"]
    assert "ml" in meta["tags"]


def test_repository_direct(temp_db):
    repo = NoteRepository(temp_db)
    note = repo.create_note({"title": "Direct repo", "content": "Content", "tags": ["core"]})
    assert note["id"] is not None
    assert repo.get_note(note["id"]) is not None
    assert repo.delete_note(note["id"]) is True
    assert repo.get_note(note["id"]) is None
