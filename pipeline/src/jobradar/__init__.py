"""JobRadar AI — daily resume-to-job matching pipeline."""

import logging

__version__ = "0.1.0"

# httpx/httpx2 log every request URL at INFO, and some URLs carry API keys (Adzuna, Jooble,
# Telegram). Run logs are public (GitHub Actions on a public repo), so request logging is silenced
# as soon as any jobradar module is imported, whatever the entry point.
for _name in ("httpx", "httpx2"):
    logging.getLogger(_name).setLevel(logging.WARNING)
