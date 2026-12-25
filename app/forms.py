import re

from .models import LANGUAGES

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,40}$")
TAG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")


def parse_tags(raw):
    """Split a comma/space tag string into clean unique tag names."""
    if isinstance(raw, (list, tuple)):
        parts = []
        for item in raw:
            parts.extend(re.split(r"[,\s]+", str(item)))
    else:
        parts = re.split(r"[,\s]+", raw or "")
    tags, seen = [], set()
    for part in parts:
        name = part.strip().lower().strip("#")
        if name and TAG_RE.match(name) and name not in seen:
            seen.add(name)
            tags.append(name)
    return tags[:12]


def validate_registration(username, email, password, confirm):
    errors = []
    if not USERNAME_RE.match(username or ""):
        errors.append("Username must be 3-40 characters using letters, numbers, dots, dashes or underscores.")
    if not EMAIL_RE.match(email or ""):
        errors.append("Enter a valid email address.")
    if len(password or "") < 8:
        errors.append("Password must be at least 8 characters long.")
    if password != confirm:
        errors.append("Passwords do not match.")
    return errors


def validate_login(email, password):
    errors = []
    if not EMAIL_RE.match(email or ""):
        errors.append("Enter a valid email address.")
    if not password:
        errors.append("Enter your password.")
    return errors


def validate_snippet(title, language, code, description=""):
    errors = []
    if not (title or "").strip():
        errors.append("Title is required.")
    elif len(title.strip()) > 160:
        errors.append("Title must be 160 characters or fewer.")
    if (language or "").lower() not in LANGUAGES:
        errors.append("Choose a supported language.")
    if not (code or "").strip():
        errors.append("Code is required.")
    if len(description or "") > 2000:
        errors.append("Description must be 2000 characters or fewer.")
    return errors


def validate_collection(name, description=""):
    errors = []
    if not (name or "").strip():
        errors.append("Collection name is required.")
    elif len(name.strip()) > 100:
        errors.append("Collection name must be 100 characters or fewer.")
    if len(description or "") > 1000:
        errors.append("Description must be 1000 characters or fewer.")
    return errors
