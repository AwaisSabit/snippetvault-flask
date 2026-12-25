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
