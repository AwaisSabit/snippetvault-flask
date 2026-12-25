# SnippetVault

A code-snippet manager built with Flask. Save the code you keep rewriting,
keep it private or make it public, organise it with tags and collections,
search across titles, descriptions, code and tags, and share a private
snippet with a revocable link when you need to.

Built as part of a 30-day portfolio challenge, Nov–Dec 2026.

## Features

- Accounts: register, log in, log out, with hashed passwords and
  session-based sign-in
- Snippets with title, description, language and code; private by default,
  public when you choose
- Private snippets are hidden from everyone except their owner (and anyone
  holding a share link)
- Tags (comma separated, cleaned and de-duplicated) and a tags index
- Collections to group snippets, with add/remove and rename/delete
- Search across title, description, code, language and tags, plus language
  and tag filters and pagination
- Syntax highlighting with Pygments, with a safe plain-text fallback for
  unknown languages and a copy-code button on every snippet page
- Favourites: save other people's public snippets (and your own) for later
- Share links: unguessable token links that work without an account and can
  be revoked at any time
- JSON export of your snippets and JSON import from a file or pasted text
  (see `examples/sample-import.json`)
- Stats page: totals, public/private split, counts by language and tag,
  most viewed and most favourited snippets
- View counter (your own visits to your own snippets are not counted)
- Form validation with friendly error messages, and CSRF protection on
  every form
- Seed command with generic demo data
- No external CSS/JS dependencies: the interface works fully offline

## Tech stack

- Python 3.10+, Flask 3, Flask-SQLAlchemy (SQLite by default)
- Jinja templates, hand-written CSS, a small vanilla-JS helper
- Pygments for syntax highlighting, pytest for tests

## Getting started

```bash
git clone <your-repo-url>
cd snippetvault-flask
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
flask --app run seed             # optional demo data
python run.py
```

Then open <http://127.0.0.1:5000>.

### Demo login (after seeding)

- Email: `demo@example.com`
- Password: `demo-password-123`

The seed command is safe to run more than once; it will not duplicate the
demo user or snippets.

## Configuration

Settings come from environment variables with safe local defaults
(see `.env.example`):

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | development placeholder | Session signing; set a long random value in production |
| `DATABASE_URL` | `sqlite:///snippetvault.db` | SQLAlchemy database URL |
| `HOST` | `127.0.0.1` | Bind address for `python run.py` |
| `PORT` | `5000` | Port for `python run.py` |
| `FLASK_DEBUG` | off | Set to `1` for the Flask debugger locally |

## Running the tests

```bash
python -m pytest -q
```

The suite covers accounts, snippet CRUD, privacy rules, search, tags,
collections, favourites, share links, import/export, stats, validation,
highlighting, seeding and CSRF protection.

## Project layout

```text
app/
  __init__.py      app factory and blueprint wiring
  config.py        environment-based configuration
  models.py        User, Snippet, Tag, Collection, Favourite
  security.py      session login helpers and CSRF protection
  forms.py         validation and tag parsing
  services.py      search, visibility and stats queries
  highlighting.py  Pygments wrapper with a safe fallback
  cli.py           `flask --app run seed` demo data
  routes/          auth, main, snippets, collections, account blueprints
  templates/       Jinja templates
  static/          CSS and the copy-button script
tests/             pytest suite
examples/          a sample JSON import file
```

## Honest limits

- Search uses SQL `LIKE` matching, not a real full-text index; that is fine
  for a personal vault but will not rank results by relevance.
- There is no password-reset email flow, no OAuth, and no admin panel.
- Share links are bearer links: anyone with the link can view that snippet
  until you revoke it.
- SQLite is the default database; for heavier use point `DATABASE_URL` at
  PostgreSQL or MySQL (you may need the matching driver package).
- The development server in `run.py` is for local use; deploy behind a real
  WSGI server such as gunicorn or waitress.
- Highlighting covers the languages listed in the snippet form; anything
  else is stored as plain text.

## Licence

MIT — see `LICENSE`.
