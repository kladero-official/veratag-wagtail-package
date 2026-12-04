from datetime import datetime, timedelta

from django.utils import timezone

from .dto import JsonObject
from .pull import PullService
from .renderers import RendererService
from .repositories import ConnectionRepository, locked_connection


def run_due_jobs(now: datetime, force: bool = False) -> JsonObject:
    with locked_connection() as row:
        row.heartbeat_at = now
        row.save(update_fields=["heartbeat_at"])
        due = row.pull_due_at is None or row.pull_due_at <= now
        if row.renderer_due_at is None:
            row.renderer_due_at = now + timedelta(seconds=2700)
            row.save(update_fields=["renderer_due_at"])
    pull = PullService().run(force) if force or due else PullService().status()
    state = ConnectionRepository().row()
    render = RendererService()
    render_due = state.renderer_due_at is not None and state.renderer_due_at <= timezone.now()
    renderer = (
        render.reconcile_all(force=force)
        if render_due or (force and pull["ok"] is not True)
        else render.status()
    )
    return {"pull": pull, "renderer": renderer}
