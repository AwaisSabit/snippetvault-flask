from app.extensions import db
from app.models import Collection, Favourite
from tests.conftest import login, make_snippet


def test_create_and_list_collection(client, alice):
    login(client)
    response = client.post("/collections/new", data={
        "name": "Web helpers", "description": "Useful web code",
    }, follow_redirects=True)
    assert b"Web helpers" in response.data
    assert b"Web helpers" in client.get("/collections").data


def test_collection_name_required(client, alice):
    login(client)
    response = client.post("/collections/new", data={"name": ""})
    assert b"Collection name is required" in response.data


def test_duplicate_collection_name_rejected(client, alice):
    login(client)
    client.post("/collections/new", data={"name": "Web helpers"})
    response = client.post("/collections/new", data={"name": "Web helpers"})
    assert b"already have a collection" in response.data


def test_add_and_remove_snippet_from_collection(client, alice, app):
    with app.app_context():
        snippet_id = make_snippet(alice, title="Grouped snippet").id
    login(client)
    client.post("/collections/new", data={"name": "Group"})
    with app.app_context():
        collection_id = Collection.query.filter_by(name="Group").first().id
    response = client.post(f"/snippets/{snippet_id}/add-to-collection",
                           data={"collection_id": collection_id},
                           follow_redirects=True)
    assert b"Grouped snippet" in response.data
    client.post(f"/collections/{collection_id}/remove/{snippet_id}")
    with app.app_context():
        assert db.session.get(Collection, collection_id).snippets == []


def test_cannot_view_someone_elses_collection(client, alice, bob, app):
    with app.app_context():
        collection = Collection(name="Private group", owner_id=db.session.merge(alice).id)
        db.session.add(collection)
        db.session.commit()
        collection_id = collection.id
    login(client, "bob@example.com")
    assert client.get(f"/collections/{collection_id}").status_code == 404


def test_delete_collection_keeps_snippets(client, alice, app):
    with app.app_context():
        snippet = make_snippet(alice, title="Survivor")
        collection = Collection(name="Temp", owner_id=db.session.merge(alice).id)
        collection.snippets.append(snippet)
        db.session.add(collection)
        db.session.commit()
        collection_id, snippet_id = collection.id, snippet.id
    login(client)
    client.post(f"/collections/{collection_id}/delete")
    with app.app_context():
        from app.models import Snippet
        assert db.session.get(Collection, collection_id) is None
        assert db.session.get(Snippet, snippet_id) is not None


def test_edit_collection(client, alice):
    login(client)
    client.post("/collections/new", data={"name": "Old name"})
    with client.application.app_context():
        collection_id = Collection.query.filter_by(name="Old name").first().id
    response = client.post(f"/collections/{collection_id}/edit", data={
        "name": "New name", "description": "Renamed",
    }, follow_redirects=True)
    assert b"New name" in response.data


def test_favourite_toggle(client, alice, bob, app):
    with app.app_context():
        snippet_id = make_snippet(alice, title="Lovely snippet").id
    login(client, "bob@example.com")
    client.post(f"/snippets/{snippet_id}/favourite")
    assert b"Lovely snippet" in client.get("/favourites").data
    client.post(f"/snippets/{snippet_id}/favourite")
    assert b"Lovely snippet" not in client.get("/favourites").data
    with app.app_context():
        assert Favourite.query.count() == 0


def test_cannot_favourite_private_snippet_of_another(client, alice, bob, app):
    with app.app_context():
        snippet_id = make_snippet(alice, is_public=False).id
    login(client, "bob@example.com")
    assert client.post(f"/snippets/{snippet_id}/favourite").status_code == 404
