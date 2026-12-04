from argparse import ArgumentParser

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from ...decoders import encode_json
from ...errors import VeraTagError
from ...jobs import run_due_jobs
from ...pull import PullService
from ...repositories import ConnectionRepository


class Command(BaseCommand):
    help = "Run due disclosure synchronization jobs."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--now", action="store_true")
        parser.add_argument("--status", action="store_true")

    def handle(self, *args: object, **options: object) -> None:
        if options["now"] is True and options["status"] is True:
            raise CommandError("Choose --now or --status, not both.")
        try:
            if options["status"] is True:
                row = ConnectionRepository().read()
                self.stdout.write(
                    encode_json(
                        {
                            "pull": PullService().status(),
                            "heartbeat": row.heartbeat.isoformat() if row.heartbeat else None,
                        }
                    )
                )
            else:
                self.stdout.write(encode_json(run_due_jobs(timezone.now(), options["now"] is True)))
        except VeraTagError as error:
            raise CommandError(error.message) from error
