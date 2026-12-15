"""One durable validation journal per explicit installation attempt."""
from __future__ import annotations
from copy import deepcopy
from functools import wraps
from datetime import datetime, timezone


class ZipValidationAttempt:
    def __init__(self):
        self.record = None
        self.target = None

    def append(self, stage):
        from .zip_acceptance import _write_record
        if self.record is None:
            record = deepcopy(stage)
            record['stages'] = []
            record['top_level_checks_stage'] = stage['ingestion']
            record['installation_outcome'] = 'PENDING'
        else:
            record = deepcopy(self.record)
        snapshot = deepcopy(stage)
        snapshot['record_id'] = record['record_id']
        record['stages'].append(snapshot)
        if stage['decision'] == 'REJECTED':
            record['decision'] = 'REJECTED'
            record['rejection_reason'] = stage.get('rejection_reason', '')
        self.target = _write_record(record, target=self.target)
        self.record = record

    def finish(self, outcome, reason=None):
        from .zip_acceptance import _write_record
        from .installer import InstallError
        if self.record is None or self.record['installation_outcome'] != 'PENDING':
            return
        record = deepcopy(self.record)
        record['installation_outcome'] = outcome
        record['completed_at'] = datetime.now(timezone.utc).isoformat()
        if reason:
            record['installation_reason'] = reason
        try:
            self.target = _write_record(record, target=self.target)
        except Exception as exc:
            raise InstallError(f'Could not persist final ZIP installation outcome: {exc}') from exc
        self.record = record


def journal_transaction(fn):
    """Standalone lower-level calls own a journal; nested calls share it."""
    @wraps(fn)
    def wrapped(*args, attempt=None, **kwargs):
        if attempt is not None:
            return fn(*args, attempt=attempt, **kwargs)
        attempt = ZipValidationAttempt()
        try:
            result = fn(*args, attempt=attempt, **kwargs)
        except BaseException as exc:
            attempt.finish('FAILED', str(exc))
            raise
        attempt.finish('SUCCEEDED')
        return result
    return wrapped
