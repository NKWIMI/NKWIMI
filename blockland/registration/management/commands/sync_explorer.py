from django.core.management.base import BaseCommand

from registration.services.explorer_sync import sync_explorer


class Command(BaseCommand):
    help = "Import blocks and transactions from the Ethereum node into the block explorer."

    def handle(self, *args, **options):
        total_blocks = total_txs = 0
        while True:
            blocks, txs = sync_explorer(max_blocks=500)
            total_blocks += blocks
            total_txs += txs
            if blocks < 500:
                break
        self.stdout.write(self.style.SUCCESS(
            f"Explorer up to date: imported {total_blocks} block(s) and {total_txs} transaction(s)."))
