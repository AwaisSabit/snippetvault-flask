from tests.conftest import login, make_snippet


def seed_search_data(app, alice):
    with app.app_context():
        make_snippet(alice, title="Flask login helper", code="def login_user(): pass",
                     tags=["flask", "auth"], description="Session login")
        make_snippet(alice, title="CSV reader", code="import csv",
                     tags=["csv"], description="Read files")
        make_snippet(alice, title="SQL ranking", code="SELECT RANK() OVER ()",
                     language="sql", tags=["sql"])


def test_search_by_title(client, alice, app):
    seed_search_data(app, alice)
    response = client.get("/snippets?q=Flask")
    assert b"Flask login helper" in response.data
    assert b"CSV reader" not in response.data


def test_search_by_code(client, alice, app):
    seed_search_data(app, alice)
    assert b"CSV reader" in client.get("/snippets?q=import+csv").data


def test_search_by_description(client, alice, app):
    seed_search_data(app, alice)
    assert b"Flask login helper" in client.get("/snippets?q=Session").data


def test_search_by_tag_text(client, alice, app):
    seed_search_data(app, alice)
    assert b"Flask login helper" in client.get("/snippets?q=auth").data


def test_filter_by_language(client, alice, app):
    seed_search_data(app, alice)
    response = client.get("/snippets?language=sql")
    assert b"SQL ranking" in response.data
    assert b"CSV reader" not in response.data


def test_filter_by_tag(client, alice, app):
    seed_search_data(app, alice)
    response = client.get("/snippets?tag=csv")
    assert b"CSV reader" in response.data
    assert b"Flask login helper" not in response.data


def test_search_does_not_leak_private_snippets(client, alice, app):
    with app.app_context():
        make_snippet(alice, title="Private flask notes", is_public=False)
    assert b"Private flask notes" not in client.get("/snippets?q=flask").data


def test_owner_search_finds_own_private_snippets(client, alice, app):
    with app.app_context():
        make_snippet(alice, title="Private flask notes", is_public=False)
    login(client)
    assert b"Private flask notes" in client.get("/my-snippets?q=flask").data


def test_tags_index_lists_tags(client, alice, app):
    seed_search_data(app, alice)
    response = client.get("/tags")
    assert b"#flask" in response.data
    assert b"#csv" in response.data


def test_pagination(client, alice, app):
    with app.app_context():
        for number in range(12):
            make_snippet(alice, title=f"Snippet number {number}")
    first = client.get("/snippets")
    assert b"Page 1 of 2" in first.data
    assert b"Next" in first.data
    second = client.get("/snippets?page=2")
    assert b"Page 2 of 2" in second.data
    assert b"Previous" in second.data
