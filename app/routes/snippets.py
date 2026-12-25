from flask import (
    Blueprint, abort, current_app, flash, g, redirect, render_template,
    request, url_for,
)

from ..extensions import db
from ..forms import parse_tags, validate_snippet
from ..highlighting import highlight_code
from ..models import LANGUAGES, Favourite, Snippet, Tag
from ..security import login_required
from ..services import get_or_create_tags, search_snippets

snippets_bp = Blueprint("snippets", __name__)


def _paginate(query):
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("SNIPPETS_PER_PAGE", 9)
    return query.paginate(page=page, per_page=per_page, error_out=False)


def _list_context(pagination, heading, scope):
    return {
        "pagination": pagination,
        "snippets": pagination.items,
        "heading": heading,
        "scope": scope,
        "query": request.args.get("q", ""),
        "language": request.args.get("language", ""),
        "tag": request.args.get("tag", ""),
        "languages": LANGUAGES,
    }


@snippets_bp.route("/snippets")
def list_snippets():
    query = search_snippets(
        g.user,
        query=request.args.get("q", ""),
        language=request.args.get("language", ""),
        tag=request.args.get("tag", ""),
        scope=request.args.get("scope", "all"),
    )
    return render_template(
        "snippets/list.html", **_list_context(_paginate(query), "Browse snippets", "all")
    )


@snippets_bp.route("/my-snippets")
@login_required
def my_snippets():
    query = search_snippets(
        g.user,
        query=request.args.get("q", ""),
        language=request.args.get("language", ""),
        tag=request.args.get("tag", ""),
        scope="mine",
    )
    return render_template(
        "snippets/list.html", **_list_context(_paginate(query), "My snippets", "mine")
    )


@snippets_bp.route("/snippets/<int:snippet_id>")
def detail(snippet_id):
    snippet = db.session.get(Snippet, snippet_id)
    if snippet is None or not snippet.is_visible_to(g.user):
        abort(404)
    # Count a view, but not when the owner is just checking their own work.
    if g.user is None or g.user.id != snippet.owner_id:
        snippet.view_count += 1
        db.session.commit()
    is_favourite = False
    if g.user:
        is_favourite = (
            Favourite.query.filter_by(user_id=g.user.id, snippet_id=snippet.id).first()
            is not None
        )
    return render_template(
        "snippets/detail.html",
        snippet=snippet,
        highlighted=highlight_code(snippet.code, snippet.language),
        is_favourite=is_favourite,
        shared=False,
    )


@snippets_bp.route("/snippets/new", methods=["GET", "POST"])
@login_required
def create_snippet():
    errors = []
    form = {"title": "", "description": "", "code": "", "language": "python",
            "tags": "", "is_public": False}
    if request.method == "POST":
        form.update({
            "title": request.form.get("title", "").strip(),
            "description": request.form.get("description", "").strip(),
            "code": request.form.get("code", ""),
            "language": request.form.get("language", "python").lower(),
            "tags": request.form.get("tags", ""),
            "is_public": request.form.get("is_public") == "on",
        })
        errors = validate_snippet(form["title"], form["language"], form["code"], form["description"])
        if not errors:
            snippet = Snippet(
                title=form["title"], description=form["description"],
                code=form["code"], language=form["language"],
                is_public=form["is_public"], owner_id=g.user.id,
            )
            snippet.tags = get_or_create_tags(parse_tags(form["tags"]))
            db.session.add(snippet)
            db.session.commit()
            flash("Snippet saved.", "success")
            return redirect(url_for("snippets.detail", snippet_id=snippet.id))
    return render_template(
        "snippets/form.html", errors=errors, form=form,
        languages=LANGUAGES, heading="New snippet",
    )
