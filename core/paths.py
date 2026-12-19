"""Project paths and data-file resolution.

Playbook / runbook JSON files live in data/playbooks/. Portable packages built
by the app ship those files in the package root instead, so lookups fall back
to the project root and then the current working directory. This keeps both
layouts working without any configuration.
"""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYBOOK_DIR = os.path.join(BASE_DIR, 'data', 'playbooks')


# Always-on playbook: organisation-wide detection content that applies regardless
# of which OS/device scope the operator selected.
ALWAYS_ON_PLAYBOOK = 'enterprise'


def discover_playbook_types() -> list:
    """Playbook types available on disk, derived from the `playbooks_<type>.json` file names.

    Single source of truth: dropping a new `playbooks_<type>.json` into
    data/playbooks makes it selectable, packageable and savable with no code change.
    """
    found = set()
    for folder in (PLAYBOOK_DIR, BASE_DIR, os.path.abspath('.')):
        try:
            for fname in os.listdir(folder):
                low = fname.lower()
                if low.startswith('playbooks_') and low.endswith('.json'):
                    ptype = low[len('playbooks_'):-len('.json')]
                    if ptype and ptype != 'all':
                        found.add(ptype)
        except OSError:
            continue
    return sorted(found)


def playbook_file(name: str) -> str:
    """Resolve a playbook/runbook JSON file name to a full path.

    Returns the first existing candidate; if none exists, returns the
    data/playbooks location (the right place to create/write it).
    """
    candidates = [
        os.path.join(PLAYBOOK_DIR, name),
        os.path.join(BASE_DIR, name),
        os.path.join(os.path.abspath('.'), name),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return candidates[0]
