# Python

Read when the project has `pyproject.toml`, `requirements*.txt` or `*.py` web code.

## Injection and unsafe execution
- `subprocess.*(..., shell=True)` or `os.system` with user data; use a list of arguments.
- `eval`, `exec`, `compile` on user data; `pickle.loads`, `marshal.loads`, `yaml.load` without `SafeLoader`, `jsonpickle`, `shelve` on untrusted input.
- SQL: f-strings or `%` formatting into `cursor.execute`, `text(f"...")` in SQLAlchemy, Django `.raw()`, `.extra()`, `RawSQL`. Parameterised queries are safe even if the table name is not: check identifiers separately.
- Templates: `render_template_string(user_input)` (SSTI), Jinja2 with `autoescape=False`, Django `mark_safe` / `|safe` on user data.
- Path handling: `open(os.path.join(base, user))`, `send_file`, `extractall` on tar/zip (path traversal / zip-slip; use `filter='data'` for tarfile).
- XML: `xml.etree`/`lxml` on untrusted XML without disabling entities (use `defusedxml`).

## Web framework specifics
- Django: `DEBUG=True`, `ALLOWED_HOSTS=['*']`, hardcoded `SECRET_KEY`, `csrf_exempt` on cookie-authenticated views, `ModelForm` with `fields='__all__'` or `exclude=` (mass assignment), views missing `login_required`/permission mixins, `get_object_or_404(Model, pk=pk)` without `owner=request.user`, DRF `permission_classes` left as `AllowAny`/default, serializers with `fields='__all__'`.
- Flask: `app.run(debug=True)` reachable in production (Werkzeug debugger = remote code execution), `secret_key` hardcoded, `@login_required` missing on new routes, `send_from_directory` vs `send_file` with user path, `request.get_json()` passed straight to model constructors.
- FastAPI: endpoints without `Depends(auth)`, Pydantic models used as DB models with sensitive fields (`is_admin`), `response_model` missing so internal fields leak, CORS `allow_origins=["*"]` with `allow_credentials=True`.
- JWT: `jwt.decode(..., options={"verify_signature": False})`, `algorithms` missing, `HS256` with a short/default secret.

## Other traps
- `assert` used for authorization (stripped under `python -O`).
- `random` for tokens (use `secrets`); `hashlib.md5/sha1` for passwords (use argon2/bcrypt/scrypt).
- `requests.get(user_url)` (SSRF), `verify=False`, no `timeout`.
- Broad `except Exception: pass` around permission checks (fail-open).
- Dependencies: names close to popular packages, `setup.py` with install-time code, `--extra-index-url` (dependency confusion), unpinned requirements, `pip install` from git URLs.
- Secrets in `settings.py`, `.env`, notebooks, Dockerfiles, CI files.
