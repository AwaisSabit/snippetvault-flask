import secrets
from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db

LANGUAGES = [
    "python", "javascript", "typescript", "html", "css", "sql", "bash",
    "java", "c", "cpp", "csharp", "go", "rust", "php", "ruby", "json",
    "yaml", "text",
]


def utcnow():
    return datetime.now(timezone.utc)


snippet_tags = db.Table(
    "snippet_tags",
    db.Column("snippet_id", db.Integer, db.ForeignKey("snippets.id", ondelete="CASCADE"), primary_key=True),
    db.Column("tag_id", db.Integer, db.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)

collection_snippets = db.Table(
    "collection_snippets",
    db.Column("collection_id", db.Integer, db.ForeignKey("collections.id", ondelete="CASCADE"), primary_key=True),
    db.Column("snippet_id", db.Integer, db.ForeignKey("snippets.id", ondelete="CASCADE"), primary_key=True),
)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    snippets = db.relationship("Snippet", back_populates="owner", cascade="all, delete-orphan")
    collections = db.relationship("Collection", back_populates="owner", cascade="all, delete-orphan")
    favourites = db.relationship("Favourite", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username}>"


class Tag(db.Model):
    __tablename__ = "tags"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40), unique=True, nullable=False, index=True)

    snippets = db.relationship("Snippet", secondary=snippet_tags, back_populates="tags")

    def __repr__(self):
        return f"<Tag {self.name}>"


class Snippet(db.Model):
    __tablename__ = "snippets"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, default="")
    code = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(30), nullable=False, default="python", index=True)
    is_public = db.Column(db.Boolean, nullable=False, default=False, index=True)
    view_count = db.Column(db.Integer, nullable=False, default=0)
    share_token = db.Column(db.String(64), unique=True, nullable=True, index=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner = db.relationship("User", back_populates="snippets")
    tags = db.relationship("Tag", secondary=snippet_tags, back_populates="snippets")
    collections = db.relationship("Collection", secondary=collection_snippets, back_populates="snippets")
    favourited_by = db.relationship("Favourite", back_populates="snippet", cascade="all, delete-orphan")

    @property
    def favourite_count(self):
        return len(self.favourited_by)

    def is_visible_to(self, user):
        return self.is_public or (user is not None and user.id == self.owner_id)

    def make_share_token(self):
        self.share_token = secrets.token_urlsafe(32)
        return self.share_token

    def revoke_share_token(self):
        self.share_token = None

    def to_dict(self):
        return {
            "title": self.title,
            "description": self.description or "",
            "code": self.code,
            "language": self.language,
            "is_public": self.is_public,
            "tags": sorted(t.name for t in self.tags),
            "view_count": self.view_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<Snippet {self.id} {self.title!r}>"


class Collection(db.Model):
    __tablename__ = "collections"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default="")
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    owner = db.relationship("User", back_populates="collections")
    snippets = db.relationship("Snippet", secondary=collection_snippets, back_populates="collections")

    __table_args__ = (db.UniqueConstraint("owner_id", "name", name="uq_collection_owner_name"),)

    def __repr__(self):
        return f"<Collection {self.name!r}>"


class Favourite(db.Model):
    __tablename__ = "favourites"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    snippet_id = db.Column(db.Integer, db.ForeignKey("snippets.id", ondelete="CASCADE"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    user = db.relationship("User", back_populates="favourites")
    snippet = db.relationship("Snippet", back_populates="favourited_by")

    __table_args__ = (db.UniqueConstraint("user_id", "snippet_id", name="uq_favourite_user_snippet"),)
