import pytest

from app import create_app
from app.config import TestingConfig
from app.extensions import db
from app.models import Snippet, User
from app.services import get_or_create_tags


@pytest.fixture()
def app():
    application = create_app(TestingConfig)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def make_user(username="alice", email="alice@example.com", password="password-123"):
    user = User(username=username, email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def make_snippet(owner, title="Hello world", code="print('hello')",
                 language="python", is_public=True, tags=None, description="A greeting"):
    snippet = Snippet(
        title=title, code=code, language=language, is_public=is_public,
        description=description, owner_id=db.session.merge(owner).id,
    )
    if tags:
        snippet.tags = get_or_create_tags(tags)
    db.session.add(snippet)
    db.session.commit()
    return snippet


def login(client, email="alice@example.com", password="password-123"):
    return client.post("/login", data={"email": email, "password": password},
                       follow_redirects=True)


@pytest.fixture()
def alice(app):
    with app.app_context():
        return make_user()


@pytest.fixture()
def bob(app):
    with app.app_context():
        return make_user("bob", "bob@example.com")
