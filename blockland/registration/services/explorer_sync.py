"""Copy blocks and transactions from the Ethereum node into the explorer tables
(Block, BlockchainTransaction), which the block explorer pages read from.

Hashes are stored lowercase without the "0x" prefix (the model fields are 64
characters long).
"""
import logging
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from web3 import Web3

from registration.models import Block, BlockchainTransaction

logger = logging.getLogger(__name__)

WEI_PER_ETH = Decimal(10) ** 18
EIGHT_PLACES = Decimal('0.00000001')


def _hex(value):
    if value is None:
        return ''
    text = value.hex() if hasattr(value, 'hex') else str(value)
    return text.lower().removeprefix('0x')


def _eth(wei):
    return (Decimal(int(wei or 0)) / WEI_PER_ETH).quantize(EIGHT_PLACES)


def _connect():
    url = getattr(settings, 'BLOCKCHAIN_RPC_URL', '') or getattr(settings, 'BLOCKCHAIN_CONFIG', {}).get('GANACHE_URL', 'http://127.0.0.1:7545')
    w3 = Web3(Web3.HTTPProvider(url.strip(), request_kwargs={'timeout': 10}))
    if not w3.is_connected():
        raise ConnectionError(f'Cannot reach the Ethereum node at {url}')
    return w3


def _chain_was_reset(w3, latest_height):
    """True if the stored blocks belong to a different chain (e.g. the local
    node was restarted and started a fresh chain)."""
    last = Block.objects.order_by('-height').first()
    if last is None:
        return False
    if last.height > latest_height:
        return True
    return _hex(w3.eth.get_block(last.height)['hash']) != last.hash


def _import_block(w3, height):
    block = w3.eth.get_block(height, full_transactions=True)
    timestamp = datetime.fromtimestamp(block['timestamp'], tz=dt_timezone.utc)

    tx_rows, total_fee = [], Decimal(0)
    for tx in block['transactions']:
        receipt = w3.eth.get_transaction_receipt(tx['hash'])
        gas_price = receipt.get('effectiveGasPrice', tx.get('gasPrice', 0))
        fee = _eth(receipt['gasUsed'] * gas_price)
        total_fee += fee
        recipient = tx.get('to') or receipt.get('contractAddress') or ''
        tx_rows.append(dict(
            tx_hash=_hex(tx['hash']),
            sender=tx['from'],
            recipient=recipient,
            amount=_eth(tx['value']),
            timestamp=timestamp,
            fee=fee,
            status='confirmed' if receipt['status'] == 1 else 'failed',
        ))

    with transaction.atomic():
        row = Block.objects.create(
            hash=_hex(block['hash']),
            height=block['number'],
            timestamp=timestamp,
            previous_hash=_hex(block['parentHash']),
            miner=block.get('miner') or '',
            difficulty=Decimal(int(block.get('difficulty', 0) or 0)),
            nonce=int(_hex(block.get('nonce')) or '0', 16),
            gas_used=block.get('gasUsed'),
            gas_limit=block.get('gasLimit'),
            fee=total_fee.quantize(EIGHT_PLACES),
            reward=Decimal(0),
            created_at=timestamp,
            updated_at=timestamp,
        )
        for data in tx_rows:
            BlockchainTransaction.objects.create(block=row, **data)
    return len(tx_rows)


def _tx_row(w3, tx, receipt, timestamp):
    gas_price = receipt.get('effectiveGasPrice', tx.get('gasPrice', 0))
    return dict(
        tx_hash=_hex(tx['hash']),
        sender=tx['from'],
        recipient=tx.get('to') or receipt.get('contractAddress') or '',
        amount=_eth(tx['value']),
        timestamp=timestamp,
        fee=_eth(receipt['gasUsed'] * gas_price),
        status='confirmed' if receipt['status'] == 1 else 'failed',
    )


def _block_row(w3, height):
    """Get or create the Block row for `height` (without its other transactions)."""
    existing = Block.objects.filter(height=height).first()
    if existing:
        return existing
    block = w3.eth.get_block(height)
    timestamp = datetime.fromtimestamp(block['timestamp'], tz=dt_timezone.utc)
    return Block.objects.create(
        hash=_hex(block['hash']), height=block['number'], timestamp=timestamp,
        previous_hash=_hex(block['parentHash']), miner=block.get('miner') or '',
        difficulty=Decimal(int(block.get('difficulty', 0) or 0)),
        nonce=int(_hex(block.get('nonce')) or '0', 16),
        gas_used=block.get('gasUsed'), gas_limit=block.get('gasLimit'),
        fee=Decimal(0), reward=Decimal(0), created_at=timestamp, updated_at=timestamp,
    )


def _sync_contract_events(w3, max_range):
    """Public networks: import only the transactions that emitted events from
    the registry contract, scanning forward from EXPLORER_START_BLOCK (the
    block the contract was deployed in). Uses one eth_getLogs call per chunk."""
    from registration.models import ExplorerSyncState

    contract = (getattr(settings, 'BLOCKCHAIN_CONFIG', {}).get('CONTRACT_ADDRESS') or '').strip()
    if not contract:
        return 0, 0
    contract = Web3.to_checksum_address(contract)
    network = getattr(settings, 'BLOCKCHAIN_NETWORK', 'public')
    start = int(getattr(settings, 'EXPLORER_START_BLOCK', 0) or 0)

    state, _ = ExplorerSyncState.objects.get_or_create(
        network=network, defaults={'contract_address': contract, 'last_block': start - 1})
    if state.contract_address.lower() != contract.lower():
        # A new contract was deployed: start over from its start block.
        Block.objects.all().delete()
        state.contract_address, state.last_block = contract, start - 1

    latest = w3.eth.block_number
    from_block = max(state.last_block + 1, start)
    to_block = min(latest, from_block + max_range - 1)
    if from_block > to_block:
        state.save()
        return 0, 0

    logs = w3.eth.get_logs({'address': contract, 'fromBlock': from_block, 'toBlock': to_block})
    seen, new_blocks, new_txs = set(), set(), 0
    for log in logs:
        tx_hash = _hex(log['transactionHash'])
        if tx_hash in seen or BlockchainTransaction.objects.filter(tx_hash=tx_hash).exists():
            continue
        seen.add(tx_hash)
        tx = w3.eth.get_transaction(log['transactionHash'])
        receipt = w3.eth.get_transaction_receipt(log['transactionHash'])
        with transaction.atomic():
            block = _block_row(w3, tx['blockNumber'])
            BlockchainTransaction.objects.create(block=block, **_tx_row(w3, tx, receipt, block.timestamp))
        new_blocks.add(tx['blockNumber'])
        new_txs += 1

    state.last_block = to_block
    state.save()
    if new_txs:
        logger.info('Explorer sync: %s transaction(s) in %s block(s) up to block %s', new_txs, len(new_blocks), to_block)
    return len(new_blocks), new_txs


def sync_explorer(w3=None, max_blocks=500):
    """Import blocks the explorer doesn't have yet. Returns (new_blocks, new_transactions).

    Local chain: every block, at most `max_blocks` per call so a page load never
    stalls. Public network: only the registry contract's transactions.
    """
    w3 = w3 or _connect()
    if not getattr(settings, 'BLOCKCHAIN_IS_LOCAL', True):
        return _sync_contract_events(w3, int(getattr(settings, 'EXPLORER_MAX_BLOCK_RANGE', 2000)))
    latest = w3.eth.block_number

    if _chain_was_reset(w3, latest):
        logger.warning('Explorer data belongs to an older chain; rebuilding from block 0.')
        Block.objects.all().delete()  # cascades to BlockchainTransaction

    last = Block.objects.order_by('-height').values_list('height', flat=True).first()
    start = 0 if last is None else last + 1
    end = min(latest, start + max_blocks - 1)

    new_blocks = new_txs = 0
    for height in range(start, end + 1):
        new_txs += _import_block(w3, height)
        new_blocks += 1
    if new_blocks:
        logger.info('Explorer sync: %s block(s), %s transaction(s) imported', new_blocks, new_txs)
    return new_blocks, new_txs
