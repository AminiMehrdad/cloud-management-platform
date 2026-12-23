import time

from django.core.management.base import BaseCommand

from services.publisher import publish_pending_batch


class Command(BaseCommand):
    help = "Publish pending Outbox events to RabbitMQ."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--interval", type=float, default=2.0)

    def handle(self, *args, **options):
        while True:
            try:
                published = publish_pending_batch()
            except Exception:
                self.stderr.write("Outbox publish failed; pending events will be retried.")
                if options["once"]:
                    raise
            else:
                if published:
                    self.stdout.write(f"Published {published} outbox event(s).")
            if options["once"]:
                break
            time.sleep(options["interval"])
