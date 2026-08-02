import sys
import os
import pytest
from unittest.mock import MagicMock, patch

# Allow importing app.py
sys.path.append(os.path.abspath("app"))

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


def test_healthz_success(client):
    fake_connection = MagicMock()

    with patch("app.get_db_connection", return_value=fake_connection):

        response = client.get("/healthz")

        assert response.status_code == 200
        assert response.get_json()["status"] == "ok"


def test_healthz_failure(client):
    with patch("app.get_db_connection") as mock_conn:

        mock_conn.side_effect = Exception("Database down")

        response = client.get("/healthz")

        assert response.status_code == 500
        assert response.get_json()["status"] == "error"


def test_create_note_success(client):
    fake_connection = MagicMock()
    fake_cursor = MagicMock()

    fake_connection.cursor.return_value = fake_cursor

    with patch("app.get_db_connection", return_value=fake_connection):

        response = client.post(
            "/notes",
            json={"content": "Hello World"}
        )

        assert response.status_code == 201
        assert response.get_json()["message"] == "Note created"

        fake_cursor.execute.assert_called_once_with(
            "INSERT INTO notes (content) VALUES (%s)",
            ("Hello World",)
        )

        fake_connection.commit.assert_called_once()


def test_create_note_empty(client):
    response = client.post(
        "/notes",
        json={"content": ""}
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Note content cannot be empty"


def test_list_notes(client):
    fake_connection = MagicMock()
    fake_cursor = MagicMock()

    fake_connection.cursor.return_value = fake_cursor

    fake_cursor.fetchall.return_value = [
        {
            "id": 1,
            "content": "Test Note",
            "created_at": "2026-01-01"
        }
    ]

    with patch("app.get_db_connection", return_value=fake_connection):

        response = client.get("/notes")

        assert response.status_code == 200

        data = response.get_json()

        assert len(data) == 1
        assert data[0]["id"] == 1
        assert data[0]["content"] == "Test Note"

def test_secret(client):
    response = client.get("/secret")

    assert response.status_code == 200
    assert response.data == b"secret page"