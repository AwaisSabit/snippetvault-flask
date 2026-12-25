import click
from flask.cli import with_appcontext

from .extensions import db
from .models import Collection, Snippet, User
from .services import get_or_create_tags

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "demo-password-123"

DEMO_SNIPPETS = [
    {
        "title": "Read a CSV file with the standard library",
        "description": "Small, dependency-free CSV reader that yields dictionaries.",
        "language": "python",
        "tags": ["python", "csv", "files"],
        "is_public": True,
        "code": "import csv\n\nwith open('data.csv', newline='', encoding='utf-8') as handle:\n    for row in csv.DictReader(handle):\n        print(row)\n",
    },
    {
        "title": "Debounce a search input",
        "description": "Wait until typing pauses before running a search.",
        "language": "javascript",
        "tags": ["javascript", "dom", "search"],
        "is_public": True,
        "code": "function debounce(fn, wait = 300) {\n  let timer;\n  return (...args) => {\n    clearTimeout(timer);\n    timer = setTimeout(() => fn(...args), wait);\n  };\n}\n",
    },
    {
        "title": "Top customers by total spend",
        "description": "Aggregate orders per customer and rank the biggest spenders.",
        "language": "sql",
        "tags": ["sql", "reporting"],
        "is_public": True,
        "code": "SELECT customer_id, SUM(total) AS spend\nFROM orders\nGROUP BY customer_id\nORDER BY spend DESC\nLIMIT 10;\n",
    },
    {
        "title": "Private deployment checklist notes",
        "description": "A private example: only the owner can see this one.",
        "language": "bash",
        "tags": ["bash", "ops"],
        "is_public": False,
        "code": "#!/usr/bin/env bash\nset -euo pipefail\necho 'Back up the database first'\n",
    },
    {
        "title": "Flask health check route",
        "description": "Tiny JSON health endpoint for uptime checks.",
        "language": "python",
        "tags": ["flask", "api"],
        "is_public": True,
        "code": "@app.route('/health')\ndef health():\n    return {'status': 'ok'}\n",
    },
]


def seed_demo_data():
    """Create (or reuse) the demo user and sample snippets. Returns the user."""
    user = User.query.filter_by(email=DEMO_EMAIL).first()
    if user is None:
        user = User(username="demo", email=DEMO_EMAIL)
        user.set_password(DEMO_PASSWORD)
        db.session.add(user)
        db.session.flush()
    existing = {s.title for s in Snippet.query.filter_by(owner_id=user.id).all()}
    created = []
    for item in DEMO_SNIPPETS:
        if item["title"] in existing:
            continue
        snippet = Snippet(
            title=item["title"], description=item["description"], code=item["code"],
            language=item["language"], is_public=item["is_public"], owner_id=user.id,
        )
        snippet.tags = get_or_create_tags(item["tags"])
        db.session.add(snippet)
        created.append(snippet)
    db.session.flush()
    collection = Collection.query.filter_by(owner_id=user.id, name="Getting started").first()
    if collection is None:
        collection = Collection(
            name="Getting started",
            description="Sample snippets to explore first.",
            owner_id=user.id,
        )
        db.session.add(collection)
        db.session.flush()
    for snippet in Snippet.query.filter_by(owner_id=user.id).all():
        if snippet not in collection.snippets:
            collection.snippets.append(snippet)
    db.session.commit()
    return user


def register_cli(app):
    @app.cli.command("seed")
    @with_appcontext
    def seed_command():
        """Create demo data (demo@example.com / demo-password-123)."""
        db.create_all()
        user = seed_demo_data()
        click.echo(f"Seeded demo user {user.email} with sample snippets.")
