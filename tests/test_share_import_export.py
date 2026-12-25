import io
import json

from app.extensions import db
from app.models import Snippet
from tests.conftest import login, make_snippet


def test_share_link_lets_anonymous_view_private_snippet(client, alice, app):
    with app.app_context():
        snippet_id = make_snippet(alice, title="Shared secret", is_public=False).id
    login(client)
    client.post(f"/snippets/{snippet_id}/share")
    with app.app_context():
        token = db.session.get(Snippet, snippet_id).share_token
    assert token and len(token) >= 32
    client.post("/logout")
    response = client.get(f"/shared/{token}")
    assert response.status_code == 200
    assert b"Shared secret" in response.data


def test_revoked_share_link_stops_working(client, alice, app):
    with app.app_context():
        snippet_id = make_snippet(alice, is_public=False).id
    login(client)
    client.post(f"/snippets/{snippet_id}/share")
    with app.app_context():
        token = db.session.get(Snippet, snippet_id).share_token
    client.post(f"/snippets/{snippet_id}/share/revoke")
    client.post("/logout")
    assert client.get(f"/shared/{token}").status_code == 404


def test_only_owner_can_create_share_link(client, alice, bob, app):
    with app.app_context():
        snippet_id = make_snippet(alice).id
    login(client, "bob@example.com")
    assert client.post(f"/snippets/{snippet_id}/share").status_code == 404


def test_unknown_share_token_is_404(client):
    assert client.get("/shared/not-a-real-token").status_code == 404


def test_export_json_contains_own_snippets_only(client, alice, bob, app):
    with app.app_context():
        make_snippet(alice, title="Alice snippet", tags=["one"])
        make_snippet(bob, title="Bob snippet")
    login(client)
    response = client.get("/export.json")
    assert response.status_code == 200
    assert "attachment" in response.headers["Content-Disposition"]
    payload = json.loads(response.data)
    titles = [s["title"] for s in payload["snippets"]]
    assert titles == ["Alice snippet"]
    assert payload["snippets"][0]["tags"] == ["one"]


def test_import_json_text(client, alice, app):
    login(client)
    payload = json.dumps({"snippets": [
        {"title": "Imported one", "code": "print(1)", "language": "python",
         "tags": ["imported"], "is_public": True},
        {"title": "Imported two", "code": "echo hi", "language": "bash"},
    ]})
    response = client.post("/import", data={"json_text": payload},
                           follow_redirects=True)
    assert b"Imported 2 snippets" in response.data
    with app.app_context():
        assert Snippet.query.filter(Snippet.title.like("Imported%")).count() == 2


def test_import_json_file_upload(client, alice, app):
    login(client)
    data = {"file": (io.BytesIO(json.dumps(
        [{"title": "From file", "code": "x = 2"}]).encode()), "snippets.json")}
    response = client.post("/import", data=data, content_type="multipart/form-data",
                           follow_redirects=True)
    assert b"Imported 1 snippet" in response.data


def test_import_rejects_invalid_json(client, alice):
    login(client)
    response = client.post("/import", data={"json_text": "{not json"})
    assert b"not valid JSON" in response.data


def test_import_skips_invalid_items(client, alice, app):
    login(client)
    payload = json.dumps([
        {"title": "", "code": ""},
        {"title": "Good one", "code": "print('ok')"},
    ])
    response = client.post("/import", data={"json_text": payload},
                           follow_redirects=True)
    assert b"Imported 1 snippet" in response.data
    with app.app_context():
        assert Snippet.query.filter_by(title="Good one").first() is not None


def test_export_then_import_round_trip(client, alice, bob, app):
    with app.app_context():
        make_snippet(alice, title="Round trip", code="print('rt')", tags=["rt"])
    login(client)
    exported = client.get("/export.json").data.decode()
    client.post("/logout")
    login(client, "bob@example.com")
    client.post("/import", data={"json_text": exported})
    with app.app_context():
        titles = [s.title for s in Snippet.query.filter_by(owner_id=db.session.merge(bob).id)]
    assert "Round trip" in titles
