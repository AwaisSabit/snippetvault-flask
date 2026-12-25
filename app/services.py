from sqlalchemy import func, or_

from .extensions import db
from .forms import parse_tags
from .models import Collection, Favourite, Snippet, Tag


def get_or_create_tags(names):
    tags = []
    for name in parse_tags(names):
        tag = Tag.query.filter_by(name=name).first()
        if tag is None:
            tag = Tag(name=name)
            db.session.add(tag)
            db.session.flush()
        tags.append(tag)
    return tags


def visible_snippets_query(user):
    if user is None:
        return Snippet.query.filter(Snippet.is_public.is_(True))
    return Snippet.query.filter(
        or_(Snippet.is_public.is_(True), Snippet.owner_id == user.id)
    )


def search_snippets(user, query="", language="", tag="", scope="all"):
    """Full-text style search across title, description, code and tags."""
    q = visible_snippets_query(user)
    if scope == "mine" and user is not None:
        q = Snippet.query.filter(Snippet.owner_id == user.id)
    elif scope == "public":
        q = Snippet.query.filter(Snippet.is_public.is_(True))
    if language:
        q = q.filter(Snippet.language == language.lower())
    if tag:
        q = q.join(Snippet.tags).filter(Tag.name == tag.lower())
    query = (query or "").strip()
    if query:
        like = f"%{query}%"
        tag_match = Snippet.tags.any(Tag.name.ilike(like))
        q = q.filter(
            or_(
                Snippet.title.ilike(like),
                Snippet.description.ilike(like),
                Snippet.code.ilike(like),
                Snippet.language.ilike(like),
                tag_match,
            )
        )
    return q.order_by(Snippet.created_at.desc(), Snippet.id.desc())


def user_stats(user):
    mine = Snippet.query.filter_by(owner_id=user.id)
    by_language = (
        db.session.query(Snippet.language, func.count(Snippet.id))
        .filter(Snippet.owner_id == user.id)
        .group_by(Snippet.language)
        .order_by(func.count(Snippet.id).desc())
        .all()
    )
    by_tag = (
        db.session.query(Tag.name, func.count(Snippet.id))
        .join(Tag.snippets)
        .filter(Snippet.owner_id == user.id)
        .group_by(Tag.name)
        .order_by(func.count(Snippet.id).desc(), Tag.name)
        .all()
    )
    most_viewed = mine.order_by(Snippet.view_count.desc(), Snippet.id.desc()).limit(5).all()
    most_favourited = (
        db.session.query(Snippet, func.count(Favourite.id).label("fav_count"))
        .outerjoin(Favourite, Favourite.snippet_id == Snippet.id)
        .filter(Snippet.owner_id == user.id)
        .group_by(Snippet.id)
        .order_by(func.count(Favourite.id).desc(), Snippet.view_count.desc())
        .limit(5)
        .all()
    )
    return {
        "total": mine.count(),
        "public": mine.filter(Snippet.is_public.is_(True)).count(),
        "private": mine.filter(Snippet.is_public.is_(False)).count(),
        "collections": Collection.query.filter_by(owner_id=user.id).count(),
        "favourites_given": Favourite.query.filter_by(user_id=user.id).count(),
        "total_views": db.session.query(func.coalesce(func.sum(Snippet.view_count), 0))
        .filter(Snippet.owner_id == user.id)
        .scalar(),
        "by_language": by_language,
        "by_tag": by_tag,
        "most_viewed": most_viewed,
        "most_favourited": most_favourited,
    }
