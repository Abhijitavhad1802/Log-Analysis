"""Directory watcher with per-file byte-offset tailing.

Replaces the old "re-read the whole file on every modification" handler that
duplicated rows on every append and (when `watcher_refresh` was on) wiped all
data on each event.

Behaviour
    * Each file has a persisted read offset (`ingest_offsets`). Only bytes after the
      offset are parsed, so appends are ingested exactly once and a restart resumes
      where it left off. Files seen for the first time are ingested from byte 0
      (startup catch-up).
    * Only complete lines are consumed. A trailing partial line stays unread until
      its newline arrives, or is flushed after `WATCH_PARTIAL_FLUSH_SECONDS`.
    * Rotation / truncation (size < offset, or file identity changed) restarts the
      file at offset 0.
    * watchdog events are only a latency optimisation. A polling sweeper
      (`WATCH_POLL_SECONDS`) also compares every file's size against its offset, so
      a dropped/coalesced OS event cannot cause a missed alert.
    * Offsets advance only after the batch is ingested (at-least-once delivery).
"""
import json
import os
import threading
import time
from typing import Dict, Iterable, List, Optional, Tuple

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from core.config import settings

_READ_CHUNK = 16 * 1024 * 1024          # bytes handled per pass; the loop continues until caught up


class _FileState:
    __slots__ = ('offset', 'size', 'ident', 'partial_size', 'partial_since')

    def __init__(self, offset=0, size=0, ident=''):
        self.offset = offset
        self.size = size
        self.ident = ident
        self.partial_size = -1           # file size when a trailing partial line was first seen
        self.partial_since = 0.0


class _Handler(FileSystemEventHandler):
    def __init__(self, watcher: 'TailWatcher'):
        self.watcher = watcher

    def on_modified(self, event):
        if not event.is_directory:
            self.watcher.notify(str(event.src_path))

    def on_created(self, event):
        if not event.is_directory:
            self.watcher.notify(str(event.src_path))

    def on_moved(self, event):
        if not event.is_directory:
            self.watcher.notify(str(event.dest_path))


class TailWatcher:
    def __init__(self, manager, directories: Iterable[str],
                 poll_seconds: Optional[float] = None,
                 partial_flush_seconds: Optional[float] = None,
                 extensions: Optional[Iterable[str]] = None):
        self.manager = manager
        self.directories = [os.path.abspath(d) for d in directories]
        self.poll_seconds = poll_seconds if poll_seconds is not None else settings.watch_poll_seconds
        self.partial_flush_seconds = (partial_flush_seconds if partial_flush_seconds is not None
                                      else settings.watch_partial_flush_seconds)
        self.extensions = tuple(e.lower() for e in (extensions or settings.watch_extensions))
        self._state: Dict[str, _FileState] = {}
        self._pending: set = set()
        self._cv = threading.Condition()
        self._stop = threading.Event()
        self._observer: Optional[Observer] = None
        self._threads: List[threading.Thread] = []
        self._errors: List[str] = []

    # ------------------------------------------------------------- lifecycle
    def start(self) -> None:
        for d in self.directories:
            os.makedirs(d, exist_ok=True)
        self._load_offsets()
        self._observer = Observer()
        handler = _Handler(self)
        for d in self.directories:
            self._observer.schedule(handler, d, recursive=True)
        self._observer.daemon = True
        self._observer.start()
        for target, name in ((self._worker, 'tail-worker'), (self._sweeper, 'tail-sweeper')):
            t = threading.Thread(target=target, name=name, daemon=True)
            t.start()
            self._threads.append(t)
        self._sweep_once()               # startup catch-up: files with no/stale offset are queued now

    def stop(self) -> None:
        self._stop.set()
        with self._cv:
            self._cv.notify_all()
        if self._observer:
            try:
                self._observer.stop()
                self._observer.join(timeout=3)
            except Exception:
                pass
        for t in self._threads:
            t.join(timeout=3)

    def status(self) -> Dict:
        with self._cv:
            return {
                'directories': self.directories,
                'tracked_files': len(self._state),
                'pending': len(self._pending),
                'poll_seconds': self.poll_seconds,
                'extensions': list(self.extensions),
                'files': {p: {'offset': s.offset, 'size': s.size} for p, s in list(self._state.items())[:200]},
                'recent_errors': list(self._errors[-10:]),
            }

    # ------------------------------------------------------------- scheduling
    def _is_log_file(self, path: str) -> bool:
        return path.lower().endswith(self.extensions)

    def notify(self, path: str) -> None:
        if self._is_log_file(path):
            with self._cv:
                self._pending.add(os.path.abspath(path))
                self._cv.notify()

    def _sweeper(self) -> None:
        while not self._stop.wait(self.poll_seconds):
            try:
                self._sweep_once()
            except Exception as exc:
                self._note_error(f'sweep: {exc}')

    def _sweep_once(self) -> None:
        for d in self.directories:
            for root, _dirs, files in os.walk(d):
                for name in files:
                    path = os.path.abspath(os.path.join(root, name))
                    if not self._is_log_file(path):
                        continue
                    try:
                        st = os.stat(path)
                    except OSError:
                        continue
                    state = self._state.get(path)
                    if (state is None or st.st_size != state.offset or st.st_size != state.size
                            or state.partial_size >= 0):
                        self.notify(path)

    def _worker(self) -> None:
        while not self._stop.is_set():
            with self._cv:
                while not self._pending and not self._stop.is_set():
                    self._cv.wait(timeout=1.0)
                if self._stop.is_set():
                    return
                path = self._pending.pop()
            try:
                self.process_path(path)
            except Exception as exc:                       # keep the worker alive
                self._note_error(f'{os.path.basename(path)}: {type(exc).__name__}: {exc}')

    def _note_error(self, msg: str) -> None:
        self._errors.append(msg)
        del self._errors[:-50]
        print(f'[Watcher] {msg}')

    # --------------------------------------------------------------- offsets
    def _load_offsets(self) -> None:
        try:
            with self.manager.db.get_connection() as conn:
                for r in conn.execute('SELECT path, offset, size, inode FROM ingest_offsets'):
                    self._state[r['path']] = _FileState(r['offset'], r['size'], r['inode'] or '')
        except Exception as exc:
            self._note_error(f'load offsets: {exc}')

    def _save_offset(self, path: str, st: _FileState) -> None:
        with self.manager.db.get_connection() as conn:
            conn.execute('''
                INSERT INTO ingest_offsets (path, offset, size, inode, updated_at)
                VALUES (?,?,?,?,CURRENT_TIMESTAMP)
                ON CONFLICT(path) DO UPDATE SET offset=excluded.offset, size=excluded.size,
                    inode=excluded.inode, updated_at=CURRENT_TIMESTAMP
            ''', (path, st.offset, st.size, st.ident))

    # ------------------------------------------------------------- processing
    @staticmethod
    def _identity(stat: os.stat_result) -> str:
        return f'{stat.st_dev}:{stat.st_ino}' if getattr(stat, 'st_ino', 0) else ''

    def process_path(self, path: str) -> Dict:
        """Ingest whatever is new in `path`. Safe to call repeatedly / concurrently with events."""
        try:
            stat = os.stat(path)
        except OSError:
            return {'skipped': 'missing'}
        ident = self._identity(stat)
        state = self._state.get(path)
        if state is None:
            state = self._state[path] = _FileState(0, 0, ident)
        elif stat.st_size < state.offset or (state.ident and ident and state.ident != ident):
            state.offset = 0                               # rotated or truncated: read the new content from the top
            state.partial_size = -1
        state.ident = ident
        source = f'watched_{os.path.basename(path)}'
        summary = {'received': 0, 'stored': 0, 'duplicates': 0, 'failed': 0, 'alerts': 0}

        while True:
            try:
                size_now = os.stat(path).st_size
            except OSError:
                break
            if size_now <= state.offset:
                state.size = size_now
                break
            consumed, result = self._read_and_ingest(path, state, size_now, source)
            if result:
                for k in summary:
                    summary[k] += result.get(k, 0)
            if consumed == 0:
                state.size = size_now
                break
            state.offset += consumed
            state.size = size_now
            self._save_offset(path, state)
        if summary['received']:
            print(f"[Watcher] {os.path.basename(path)}: {summary['stored']} stored, "
                  f"{summary['duplicates']} duplicate, {summary['failed']} failed, {summary['alerts']} alert(s)")
        return summary

    def _read_and_ingest(self, path: str, state: _FileState, size_now: int, source: str) -> Tuple[int, Optional[Dict]]:
        want = min(size_now - state.offset, _READ_CHUNK)
        with open(path, 'rb') as f:
            f.seek(state.offset)
            data = f.read(want)
        if not data:
            return 0, None

        # Whole-document JSON (pretty-printed array / SIEM export) is parsed as one payload.
        if state.offset == 0 and path.lower().endswith('.json') and len(data) == size_now:
            text = data.decode('utf-8', errors='replace')
            if self._is_whole_document(text):
                try:
                    json.loads(text)
                    complete = True
                except ValueError:
                    complete = False                       # still being written
                if complete or self._partial_expired(state, size_now):
                    result = self.manager.ingestor.ingest_siem_payload(text, None, source)
                    state.partial_size = -1
                    return len(data), result
                return 0, None

        cut = data.rfind(b'\n') + 1
        if cut == 0:                                       # no newline yet: partial line
            if not self._partial_expired(state, size_now):
                return 0, None
            cut = len(data)                                # stable long enough: flush it
        state.partial_size = -1
        text = data[:cut].decode('utf-8', errors='replace')
        lines = text.split('\n')
        skip_header = state.offset == 0 and path.lower().endswith('.csv')
        result = self.manager.ingestor.ingest_lines(lines, source, 'auto', skip_csv_header=skip_header)
        return cut, result

    def _partial_expired(self, state: _FileState, size_now: int) -> bool:
        """Track an unterminated tail; True once it has been unchanged for the flush window."""
        now = time.monotonic()
        if state.partial_size != size_now:
            state.partial_size, state.partial_since = size_now, now
            return False
        return now - state.partial_since >= self.partial_flush_seconds

    @staticmethod
    def _is_whole_document(text: str) -> bool:
        """True when the .json file is a single JSON document, not one object per line."""
        stripped = text.lstrip()
        if not stripped:
            return False
        if stripped[0] == '[':
            return True
        first_line = stripped.splitlines()[0]
        try:
            json.loads(first_line)
            return False                                   # first line is a complete object: NDJSON
        except ValueError:
            return stripped[0] == '{'
