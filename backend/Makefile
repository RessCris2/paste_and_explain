.PHONY: lock sync export-requirements

lock:
	uv lock

sync: lock
	uv sync

export-requirements: lock
	uv export --format requirements-txt --no-hashes --output-file requirements.txt
