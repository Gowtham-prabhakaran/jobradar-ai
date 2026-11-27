# jobradar (pipeline)

Python 3.12 package for the JobRadar AI daily pipeline. See the [root README](../README.md) for setup.

```bash
uv sync
uv run python -m jobradar.main --help
uv run pytest
uv run ruff check . && uv run mypy
```
