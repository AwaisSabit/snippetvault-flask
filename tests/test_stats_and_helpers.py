from app.cli import DEMO_EMAIL, seed_demo_data
from app.config import Config
from app.extensions import db
from app.forms import parse_tags, validate_collection, validate_snippet
from app.highlighting import highlight_code
from app.models import Favourite, Snippet, User
from tests.conftest import login, make_snippet


def test_stats_page_counts(client, alice, bob, app):
    with app.app_context():
        popular = make_snippet(alice, title="Popular", tags=["web"], language="python")
        popular.view_count = 25
        make_snippet(alice, title="Quiet", is_public=False, language="sql", tags=["web"])
        db.session.add(Favourite(user_id=db.session.merge(bob).id, snippet_id=popular.id))
        db.session.commit()
    login(client)
    response = client.get("/stats")
    assert response.status_code == 200
    assert b"Popular" in response.data
    assert b"python" in response.data
    assert b"#web" in response.data
    assert b"25" in response.data


def test_highlighting_escapes_html():
    html = str(highlight_code("<script>alert(1)</script>", "html"))
    assert "<script>" not in html
    assert "highlight" in html


def test_highlighting_unknown_language_falls_back():
    html = str(highlight_code("plain text here", "not-a-language"))
    assert "plain text here" in html


def test_highlighting_python_marks_keywords():
    html = str(highlight_code("def answer():\n    return 42\n", "python"))
    assert "<span" in html


def test_parse_tags_cleans_and_dedupes():
    assert parse_tags("Flask, flask, #Auth, web-dev, bad tag!, ") == [
        "flask", "auth", "web-dev", "bad",
    ]
    assert parse_tags(["Python", "python, sql"]) == ["python", "sql"]
    assert parse_tags("") == []


def test_validate_snippet_rules():
    assert validate_snippet("Title", "python", "x = 1") == []
    assert validate_snippet("", "python", "x") != []
    assert validate_snippet("Title", "python", "  ") != []
    assert validate_snippet("Title", "cobol", "x") != []


def test_validate_collection_rules():
    assert validate_collection("Helpers") == []
    assert validate_collection("") != []
    assert validate_collection("x" * 101) != []


def test_seed_creates_demo_user_and_snippets(app):
    with app.app_context():
        user = seed_demo_data()
        assert user.email == DEMO_EMAIL
        assert user.check_password("demo-password-123")
        assert Snippet.query.filter_by(owner_id=user.id).count() >= 5
        assert User.query.filter_by(email=DEMO_EMAIL).count() == 1
        # Running seed again must not duplicate the demo data.
        seed_demo_data()
        assert User.query.filter_by(email=DEMO_EMAIL).count() == 1
        titles = [s.title for s in Snippet.query.filter_by(owner_id=user.id)]
        assert len(titles) == len(set(titles))


def test_csrf_token_required_when_enabled(app):
    class CsrfConfig(Config):
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        WTF_CSRF_ENABLED = True
        SECRET_KEY = "csrf-test"

    from app import create_app

    csrf_app = create_app(CsrfConfig)
    csrf_client = csrf_app.test_client()
    # No token at all: rejected.
    response = csrf_client.post("/register", data={
        "username": "dave", "email": "dave@example.com",
        "password": "password-123", "confirm_password": "password-123",
    })
    assert response.status_code == 400
    # Fetch a form first to get a token, then the same post works.
    page = csrf_client.get("/register").data.decode()
    token = page.split('name="csrf_token" value="')[1].split('"')[0]
    response = csrf_client.post("/register", data={
        "username": "dave", "email": "dave@example.com",
        "password": "password-123", "confirm_password": "password-123",
        "csrf_token": token,
    })
    assert response.status_code == 302
