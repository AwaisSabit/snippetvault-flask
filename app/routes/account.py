from flask import Blueprint, abort, flash, g, redirect, render_template, url_for

from ..extensions import db
from ..highlighting import highlight_code
from ..models import Favourite, Snippet
from ..security import login_required

account_bp = Blueprint("account", __name__)


@account_bp.route("/favourites")
@login_required
def favourites():
    rows = (
        Favourite.query.filter_by(user_id=g.user.id)
        .order_by(Favourite.created_at.desc(), Favourite.id.desc())
        .all()
    )
    snippets = [row.snippet for row in rows if row.snippet.is_visible_to(g.user)]
    return render_template("account/favourites.html", snippets=snippets)


@account_bp.route("/snippets/<int:snippet_id>/favourite", methods=["POST"])
@login_required
def toggle_favourite(snippet_id):
    snippet = db.session.get(Snippet, snippet_id)
    if snippet is None or not snippet.is_visible_to(g.user):
        abort(404)
    existing = Favourite.query.filter_by(
        user_id=g.user.id, snippet_id=snippet.id
    ).first()
    if existing:
        db.session.delete(existing)
        flash("Removed from favourites.", "success")
    else:
        db.session.add(Favourite(user_id=g.user.id, snippet_id=snippet.id))
        flash("Added to favourites.", "success")
    db.session.commit()
    return redirect(url_for("snippets.detail", snippet_id=snippet.id))


@account_bp.route("/snippets/<int:snippet_id>/share", methods=["POST"])
@login_required
def create_share(snippet_id):
    snippet = db.session.get(Snippet, snippet_id)
    if snippet is None or snippet.owner_id != g.user.id:
        abort(404)
    if not snippet.share_token:
        snippet.make_share_token()
        db.session.commit()
    flash("Share link is ready. Anyone with the link can view this snippet.", "success")
    return redirect(url_for("snippets.detail", snippet_id=snippet.id))


@account_bp.route("/snippets/<int:snippet_id>/share/revoke", methods=["POST"])
@login_required
def revoke_share(snippet_id):
    snippet = db.session.get(Snippet, snippet_id)
    if snippet is None or snippet.owner_id != g.user.id:
        abort(404)
    snippet.revoke_share_token()
    db.session.commit()
    flash("Share link revoked. The old link no longer works.", "success")
    return redirect(url_for("snippets.detail", snippet_id=snippet.id))


@account_bp.route("/shared/<token>")
def shared_snippet(token):
    snippet = Snippet.query.filter_by(share_token=token).first()
    if snippet is None:
        abort(404)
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
        shared=True,
    )


# --- JSON import / export -------------------------------------------------
import io
import json

from flask import Response, request

from ..forms import parse_tags, validate_snippet
from ..models import LANGUAGES
from ..services import get_or_create_tags


@account_bp.route("/export.json")
@login_required
def export_json():
    snippets = (
        Snippet.query.filter_by(owner_id=g.user.id)
        .order_by(Snippet.created_at, Snippet.id)
        .all()
    )
    payload = {
        "app": "SnippetVault",
        "version": 1,
        "snippets": [s.to_dict() for s in snippets],
    }
    return Response(
        json.dumps(payload, indent=2),
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=snippetvault-export.json"},
    )


@account_bp.route("/import", methods=["GET", "POST"])
@login_required
def import_json():
    errors = []
    imported = 0
    if request.method == "POST":
        raw = ""
        upload = request.files.get("file")
        if upload and upload.filename:
            try:
                raw = upload.read().decode("utf-8")
            except UnicodeDecodeError:
                errors.append("That file is not valid UTF-8 text.")
        else:
            raw = request.form.get("json_text", "")
        data = None
        if not errors:
            try:
                data = json.loads(raw)
            except (ValueError, TypeError):
                errors.append("That is not valid JSON.")
        items = []
        if data is not None:
            if isinstance(data, dict) and isinstance(data.get("snippets"), list):
                items = data["snippets"]
            elif isinstance(data, list):
                items = data
            else:
                errors.append('Expected a JSON list, or an object with a "snippets" list.')
        for index, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                errors.append(f"Item {index} is not an object and was skipped.")
                continue
            title = str(item.get("title", "")).strip()
            code = str(item.get("code", ""))
            language = str(item.get("language", "text")).lower()
            if language not in LANGUAGES:
                language = "text"
            description = str(item.get("description", ""))
            problems = validate_snippet(title, language, code, description)
            if problems:
                errors.append(f"Item {index} skipped: {'; '.join(problems)}")
                continue
            snippet = Snippet(
                title=title, description=description, code=code,
                language=language, is_public=bool(item.get("is_public", False)),
                owner_id=g.user.id,
            )
            snippet.tags = get_or_create_tags(parse_tags(item.get("tags", [])))
            db.session.add(snippet)
            imported += 1
        if imported:
            db.session.commit()
            flash(f"Imported {imported} snippet{'s' if imported != 1 else ''}.", "success")
            return redirect(url_for("snippets.my_snippets"))
        if not errors:
            errors.append("No snippets were found to import.")
    return render_template("account/import.html", errors=errors)


@account_bp.route("/stats")
@login_required
def stats():
    from ..services import user_stats

    return render_template("account/stats.html", stats=user_stats(g.user))
