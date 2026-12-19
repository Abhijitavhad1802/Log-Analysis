"""Shared in-memory store for loaded playbooks and runbooks (Track C).

Populated at runtime by LogAnalyzerApp._load_external_playbooks (which reads
playbooks.json / runbooks.json) and read by both the app routes and the
LogManager recommendation engine. Kept in its own leaf module so the app layer
and the manager layer share a single source of truth after the monolith split.

Access these as attributes (playbook_store.PLAYBOOKS), never via
`from playbook_store import PLAYBOOKS`, so reassignment by the loader is visible
to every reader.
"""

PLAYBOOKS: list = []
RUNBOOKS: dict = {}
