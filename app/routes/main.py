from flask import Blueprint, g, render_template

from ..models import Snippet, Tag
from ..services import visible_snippets_query

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    recent = (
        visible_snippets_query(g.user)
        .order_by(Snippet.created_at.desc(), Snippet.id.desc())
        .limit(6)
        .all()
    )
    popular = (
        Snippet.query.filter(Snippet.is_public.is_(True))
        .order_by(Snippet.view_count.desc(), Snippet.id.desc())
        .limit(5)
        .all()
    )
    tags = Tag.query.order_by(Tag.name).limit(20).all()
    public_count = Snippet.query.filter(Snippet.is_public.is_(True)).count()
    return render_template(
        "home.html", recent=recent, popular=popular, tags=tags,
        public_count=public_count,
    )
