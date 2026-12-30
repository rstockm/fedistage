.PHONY: setup demo dev check smoke screenshots sbom

setup:
	uv sync
	uv run python manage.py migrate
	msgfmt -o locale/en/LC_MESSAGES/django.mo locale/en/LC_MESSAGES/django.po

demo: setup
	uv run python manage.py demo

# Web server and import worker; Ctrl-C stops both.
dev: setup
	@trap 'kill 0' INT TERM EXIT; uv run python manage.py run_imports & uv run python manage.py runserver localhost:8000

smoke:
	uv run python tests/smoke.py

screenshots:
	uv run python tests/smoke.py --screenshots docs/screenshots

check:
	uv run ruff format --check apps config tests demo
	uv run ruff check apps config tests demo
	uv run python manage.py check
	uv run python manage.py makemigrations --check --dry-run
	uv run pytest -q -n auto

sbom:
	mkdir -p var
	uv export --frozen --all-groups --no-hashes --no-emit-project -o var/requirements-sbom.txt
	uv run cyclonedx-py environment --of JSON -o docs/sbom.cdx.json .venv
