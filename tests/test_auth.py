from app.extensions import db
from app.models import User
from tests.conftest import login, make_user


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"SnippetVault" in response.data


def test_health_endpoint(client):
    assert client.get("/health").json == {"status": "ok", "app": "SnippetVault"}


def test_register_creates_account_and_logs_in(client, app):
    response = client.post("/register", data={
        "username": "carol", "email": "carol@example.com",
        "password": "password-123", "confirm_password": "password-123",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"My snippets" in response.data
    with app.app_context():
        user = User.query.filter_by(email="carol@example.com").first()
        assert user is not None
        assert user.password_hash != "password-123"


def test_register_rejects_short_password(client):
    response = client.post("/register", data={
        "username": "carol", "email": "carol@example.com",
        "password": "short", "confirm_password": "short",
    })
    assert b"at least 8 characters" in response.data


def test_register_rejects_mismatched_passwords(client):
    response = client.post("/register", data={
        "username": "carol", "email": "carol@example.com",
        "password": "password-123", "confirm_password": "password-999",
    })
    assert b"do not match" in response.data


def test_register_rejects_bad_email_and_username(client):
    response = client.post("/register", data={
        "username": "x", "email": "not-an-email",
        "password": "password-123", "confirm_password": "password-123",
    })
    assert b"valid email" in response.data
    assert b"Username must be" in response.data


def test_register_rejects_duplicate_email(client, alice):
    response = client.post("/register", data={
        "username": "alice2", "email": "alice@example.com",
        "password": "password-123", "confirm_password": "password-123",
    })
    assert b"already exists" in response.data


def test_register_rejects_duplicate_username(client, alice):
    response = client.post("/register", data={
        "username": "alice", "email": "other@example.com",
        "password": "password-123", "confirm_password": "password-123",
    })
    assert b"already taken" in response.data


def test_login_with_correct_password(client, alice):
    response = login(client)
    assert b"Welcome back" in response.data


def test_login_with_wrong_password_fails(client, alice):
    response = client.post("/login", data={
        "email": "alice@example.com", "password": "wrong-password",
    })
    assert b"incorrect" in response.data


def test_login_unknown_email_fails(client):
    response = client.post("/login", data={
        "email": "nobody@example.com", "password": "password-123",
    })
    assert b"incorrect" in response.data


def test_logout(client, alice):
    login(client)
    response = client.post("/logout", follow_redirects=True)
    assert b"logged out" in response.data
    assert client.get("/my-snippets").status_code == 302


def test_login_required_pages_redirect(client):
    for path in ["/my-snippets", "/collections", "/favourites", "/stats",
                 "/snippets/new", "/import", "/export.json"]:
        assert client.get(path).status_code == 302, path


def test_password_is_hashed_and_verifiable(app):
    with app.app_context():
        user = make_user()
        assert user.check_password("password-123")
        assert not user.check_password("nope-nope")
        db.session.remove()
