from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from ..extensions import db
from ..forms import validate_collection
from ..models import Collection, Snippet
from ..security import login_required

collections_bp = Blueprint("collections", __name__)


def _owned_collection_or_404(collection_id):
    collection = db.session.get(Collection, collection_id)
    if collection is None or collection.owner_id != g.user.id:
        abort(404)
    return collection


@collections_bp.route("/collections")
@login_required
def list_collections():
    collections = (
        Collection.query.filter_by(owner_id=g.user.id)
        .order_by(Collection.created_at.desc(), Collection.id.desc())
        .all()
    )
    return render_template("collections/list.html", collections=collections)


@collections_bp.route("/collections/new", methods=["GET", "POST"])
@login_required
def create_collection():
    errors = []
    form = {"name": "", "description": ""}
    if request.method == "POST":
        form["name"] = request.form.get("name", "").strip()
        form["description"] = request.form.get("description", "").strip()
        errors = validate_collection(form["name"], form["description"])
        if not errors and Collection.query.filter_by(
            owner_id=g.user.id, name=form["name"]
        ).first():
            errors.append("You already have a collection with that name.")
        if not errors:
            collection = Collection(
                name=form["name"], description=form["description"], owner_id=g.user.id
            )
            db.session.add(collection)
            db.session.commit()
            flash("Collection created.", "success")
            return redirect(url_for("collections.detail", collection_id=collection.id))
    return render_template(
        "collections/form.html", errors=errors, form=form, heading="New collection"
    )


@collections_bp.route("/collections/<int:collection_id>")
@login_required
def detail(collection_id):
    collection = _owned_collection_or_404(collection_id)
    snippets = sorted(collection.snippets, key=lambda s: s.id, reverse=True)
    return render_template(
        "collections/detail.html", collection=collection, snippets=snippets
    )


@collections_bp.route("/collections/<int:collection_id>/edit", methods=["GET", "POST"])
@login_required
def edit_collection(collection_id):
    collection = _owned_collection_or_404(collection_id)
    errors = []
    form = {"name": collection.name, "description": collection.description or ""}
    if request.method == "POST":
        form["name"] = request.form.get("name", "").strip()
        form["description"] = request.form.get("description", "").strip()
        errors = validate_collection(form["name"], form["description"])
        duplicate = Collection.query.filter_by(owner_id=g.user.id, name=form["name"]).first()
        if not errors and duplicate and duplicate.id != collection.id:
            errors.append("You already have a collection with that name.")
        if not errors:
            collection.name = form["name"]
            collection.description = form["description"]
            db.session.commit()
            flash("Collection updated.", "success")
            return redirect(url_for("collections.detail", collection_id=collection.id))
    return render_template(
        "collections/form.html", errors=errors, form=form, heading="Edit collection"
    )


@collections_bp.route("/collections/<int:collection_id>/delete", methods=["POST"])
@login_required
def delete_collection(collection_id):
    collection = _owned_collection_or_404(collection_id)
    db.session.delete(collection)
    db.session.commit()
    flash("Collection deleted. Its snippets were kept.", "success")
    return redirect(url_for("collections.list_collections"))


@collections_bp.route("/snippets/<int:snippet_id>/add-to-collection", methods=["POST"])
@login_required
def add_snippet(snippet_id):
    snippet = db.session.get(Snippet, snippet_id)
    if snippet is None or not snippet.is_visible_to(g.user):
        abort(404)
    collection = _owned_collection_or_404(request.form.get("collection_id", type=int))
    if snippet not in collection.snippets:
        collection.snippets.append(snippet)
        db.session.commit()
        flash(f"Added to {collection.name}.", "success")
    else:
        flash("That snippet is already in the collection.", "warning")
    return redirect(url_for("collections.detail", collection_id=collection.id))


@collections_bp.route(
    "/collections/<int:collection_id>/remove/<int:snippet_id>", methods=["POST"]
)
@login_required
def remove_snippet(collection_id, snippet_id):
    collection = _owned_collection_or_404(collection_id)
    snippet = db.session.get(Snippet, snippet_id)
    if snippet is not None and snippet in collection.snippets:
        collection.snippets.remove(snippet)
        db.session.commit()
        flash("Removed from the collection.", "success")
    return redirect(url_for("collections.detail", collection_id=collection.id))
