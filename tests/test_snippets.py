from app.extensions import db
from app.models import Snippet
from tests.conftest import login, make_snippet


def test_create_snippet(client, alice):
    login(client)
    response = client.post("/snippets/new", data={
        "title": "My helper", "description": "Does a thing", "language": "python",
        "tags": "python, helpers", "code": "def helper():\n    return 1\n",
        "is_public": "on",
    }, follow_redirects=True)
    assert b"Snippet saved" in response.data
    assert b"My helper" in response.data


def test_create_snippet_defaults_private(client, alice, app):
    login(client)
    client.post("/snippets/new", data={
        "title": "Secret", "language": "python", "code": "x = 1",
    })
    with app.app_context():
        assert Snippet.query.filter_by(title="Secret").first().is_public is False


def test_create_snippet_validation(client, alice):
    login(client)
    response = client.post("/snippets/new", data={
        "title": "", "language": "cobol", "code": "",
    })
    assert b"Title is required" in response.data
    assert b"Code is required" in response.data
    assert b"supported language" in response.data


def test_public_snippet_visible_to_anonymous(client, alice, app):
    with app.app_context():
        snippet = make_snippet(alice, title="Open snippet")
        snippet_id = snippet.id
    response = client.get(f"/snippets/{snippet_id}")
    assert response.status_code == 200
    assert b"Open snippet" in response.data


def test_private_snippet_hidden_from_anonymous(client, alice, app):
    with app.app_context():
        snippet = make_snippet(alice, title="Hidden", is_public=False)
        snippet_id = snippet.id
    assert client.get(f"/snippets/{snippet_id}").status_code == 404


def test_private_snippet_hidden_from_other_user(client, alice, bob, app):
    with app.app_context():
        snippet = make_snippet(alice, title="Hidden", is_public=False)
        snippet_id = snippet.id
    login(client, "bob@example.com")
    assert client.get(f"/snippets/{snippet_id}").status_code == 404


def test_private_snippet_visible_to_owner(client, alice, app):
    with app.app_context():
        snippet = make_snippet(alice, title="Mine only", is_public=False)
        snippet_id = snippet.id
    login(client)
    assert client.get(f"/snippets/{snippet_id}").status_code == 200


def test_private_snippet_not_in_public_list(client, alice, app):
    with app.app_context():
        make_snippet(alice, title="Hidden gem", is_public=False)
        make_snippet(alice, title="Open gem", is_public=True)
    response = client.get("/snippets")
    assert b"Open gem" in response.data
    assert b"Hidden gem" not in response.data


def test_edit_own_snippet(client, alice, app):
    with app.app_context():
        snippet_id = make_snippet(alice, title="Before").id
    login(client)
    response = client.post(f"/snippets/{snippet_id}/edit", data={
        "title": "After", "language": "javascript", "code": "console.log(1)",
        "description": "Updated", "tags": "js",
    }, follow_redirects=True)
    assert b"After" in response.data
    with app.app_context():
        updated = db.session.get(Snippet, snippet_id)
        assert updated.language == "javascript"
        assert [t.name for t in updated.tags] == ["js"]


def test_cannot_edit_someone_elses_snippet(client, alice, bob, app):
    with app.app_context():
        snippet_id = make_snippet(alice).id
    login(client, "bob@example.com")
    assert client.get(f"/snippets/{snippet_id}/edit").status_code == 404
    assert client.post(f"/snippets/{snippet_id}/edit", data={
        "title": "Hacked", "language": "python", "code": "x",
    }).status_code == 404


def test_delete_own_snippet(client, alice, app):
    with app.app_context():
        snippet_id = make_snippet(alice).id
    login(client)
    client.post(f"/snippets/{snippet_id}/delete")
    with app.app_context():
        assert db.session.get(Snippet, snippet_id) is None


def test_cannot_delete_someone_elses_snippet(client, alice, bob, app):
    with app.app_context():
        snippet_id = make_snippet(alice).id
    login(client, "bob@example.com")
    assert client.post(f"/snippets/{snippet_id}/delete").status_code == 404
    with app.app_context():
        assert db.session.get(Snippet, snippet_id) is not None


def test_view_counter_increments_for_visitors_not_owner(client, alice, app):
    with app.app_context():
        snippet_id = make_snippet(alice).id
    client.get(f"/snippets/{snippet_id}")
    client.get(f"/snippets/{snippet_id}")
    login(client)
    client.get(f"/snippets/{snippet_id}")
    with app.app_context():
        assert db.session.get(Snippet, snippet_id).view_count == 2


def test_detail_page_has_copy_button_and_highlighting(client, alice, app):
    with app.app_context():
        snippet_id = make_snippet(alice, code="def f():\n    return 42\n").id
    response = client.get(f"/snippets/{snippet_id}")
    assert b"Copy code" in response.data
    assert b'class="highlight"' in response.data


def test_missing_snippet_is_404(client):
    assert client.get("/snippets/9999").status_code == 404
