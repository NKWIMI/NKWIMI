"""Tests for the transfer flow: ownership checks, approval order, and making
COMPLETED depend on the on-chain acceptTransfer() succeeding.

The blockchain is mocked; these tests do not need a running node or CouchDB.
Run with:  python manage.py test registration
"""
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from registration.models import Parcel, Transfer
from registration.services.blockchain_service import BlockchainServiceError

User = get_user_model()

SENDER_ADDR = '0x70997970C51812dc3A010C7d01b50e0d17dc79C8'
RECIPIENT_ADDR = '0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC'
OTHER_ADDR = '0x90F79bf6EB2c4f870365E785982E1f101E93b906'
SYSTEM_ADDR = '0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266'
TX_HASH = '0x' + 'ab' * 32

BLOCKCHAIN_PATH = 'registration.views.transfer_views.BlockchainService'


def fake_blockchain(signer_address, parcel_owner=None):
    """A stand-in BlockchainService instance signing as `signer_address`."""
    bc = mock.MagicMock()
    bc.account.address = signer_address
    bc.get_parcel.return_value = {'exists': True, 'owner': parcel_owner or signer_address}
    bc.initiate_transfer.return_value = TX_HASH
    bc.accept_transfer.return_value = TX_HASH
    bc.cancel_transfer.return_value = TX_HASH
    bc.get_pending_transfer.return_value = {'active': True}
    bc.switch_to_user_wallet.return_value = False
    return bc


def make_user(username, address):
    # A placeholder key stops User.save() from auto-assigning (and funding) a wallet.
    return User.objects.create_user(
        username=username, password=f'pw-{username}-123',
        blockchain_address=address, encrypted_private_key='test-placeholder')


def couchdb_unavailable(*args, **kwargs):
    raise ConnectionRefusedError('CouchDB is disabled in tests')


class TransferTestBase(TestCase):
    @classmethod
    def setUpClass(cls):
        # Every save syncs to CouchDB. Fail those calls instantly instead of
        # waiting on a real connection (slow when it's down, and tests must
        # never write to a real CouchDB when it's up).
        cls._couch_patch = mock.patch('couchdb.http.Session.request', side_effect=couchdb_unavailable)
        cls._couch_patch.start()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._couch_patch.stop()

    def setUp(self):
        self.sender = make_user('sender', SENDER_ADDR)
        self.recipient = make_user('recipient', RECIPIENT_ADDR)
        self.other = make_user('other', OTHER_ADDR)
        self.parcel = Parcel.objects.create(
            land_id='TEST01', owner=self.sender, owner_address=SENDER_ADDR,
            size_sqm=Decimal('100.00'))

    def make_transfer(self, **kwargs):
        return Transfer.objects.create(
            sender=self.sender, recipient=self.recipient, parcel=self.parcel, **kwargs)


class TransferModelTests(TransferTestBase):
    def test_sender_approval_does_not_complete(self):
        t = self.make_transfer()
        t.approve_by_sender()
        t.refresh_from_db()
        self.assertEqual(t.status, Transfer.SENDER_APPROVED)
        self.assertIsNone(t.completed_at)

    def test_recipient_cannot_accept_before_sender_approves(self):
        t = self.make_transfer()
        self.assertFalse(t.can_be_approved_by(self.recipient))
        with self.assertRaises(ValueError):
            t.approve_by_recipient(TX_HASH)

    def test_sender_cannot_approve_after_its_turn(self):
        t = self.make_transfer()
        t.approve_by_sender()
        self.assertFalse(t.can_be_approved_by(self.sender))
        with self.assertRaises(ValueError):
            t.approve_by_sender()

    def test_recipient_acceptance_requires_tx_hash(self):
        t = self.make_transfer()
        t.approve_by_sender()
        with self.assertRaises(ValueError):
            t.approve_by_recipient('')
        t.refresh_from_db()
        self.assertEqual(t.status, Transfer.SENDER_APPROVED)

    def test_recipient_acceptance_completes_and_moves_parcel(self):
        t = self.make_transfer()
        t.approve_by_sender()
        t.approve_by_recipient(TX_HASH)
        t.refresh_from_db()
        self.parcel.refresh_from_db()
        self.assertEqual(t.status, Transfer.COMPLETED)
        self.assertEqual(t.transaction_hash, TX_HASH)
        self.assertEqual(self.parcel.owner, self.recipient)
        self.assertEqual(self.parcel.owner_address.lower(), RECIPIENT_ADDR.lower())

    def test_save_never_auto_completes(self):
        t = self.make_transfer()
        t.sender_approved = True
        t.recipient_approved = True
        t.save()
        t.refresh_from_db()
        self.assertNotEqual(t.status, Transfer.COMPLETED)

    def test_completed_transfer_does_not_block_a_new_one(self):
        t = self.make_transfer()
        t.approve_by_sender()
        t.approve_by_recipient(TX_HASH)
        # Recipient now owns the parcel and transfers it on.
        self.parcel.refresh_from_db()
        Transfer.objects.create(sender=self.recipient, recipient=self.other, parcel=self.parcel)

    def test_active_transfer_still_blocks_a_second_one(self):
        self.make_transfer()
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            self.make_transfer()


class TransferAcceptViewTests(TransferTestBase):
    def setUp(self):
        super().setUp()
        self.transfer = self.make_transfer()
        self.transfer.approve_by_sender()
        self.url = reverse('transfer:transfer_accept', args=[self.transfer.pk])

    def test_chain_failure_leaves_transfer_retryable(self):
        bc = fake_blockchain(RECIPIENT_ADDR)
        bc.accept_transfer.side_effect = BlockchainServiceError('reverted')
        self.client.force_login(self.recipient)
        with mock.patch(BLOCKCHAIN_PATH, return_value=bc):
            resp = self.client.post(self.url)
        self.assertRedirects(resp, reverse('transfer:transfer_detail', args=[self.transfer.pk]),
                             fetch_redirect_response=False)
        self.transfer.refresh_from_db()
        self.parcel.refresh_from_db()
        self.assertEqual(self.transfer.status, Transfer.SENDER_APPROVED)
        self.assertFalse(self.transfer.recipient_approved)
        self.assertEqual(self.parcel.owner, self.sender)
        self.assertTrue(self.transfer.can_be_approved_by(self.recipient))

    def test_chain_success_completes_transfer(self):
        bc = fake_blockchain(RECIPIENT_ADDR)
        self.client.force_login(self.recipient)
        with mock.patch(BLOCKCHAIN_PATH, return_value=bc):
            self.client.post(self.url)
        bc.accept_transfer.assert_called_once_with('TEST01')
        self.transfer.refresh_from_db()
        self.parcel.refresh_from_db()
        self.assertEqual(self.transfer.status, Transfer.COMPLETED)
        self.assertEqual(self.transfer.transaction_hash, TX_HASH)
        self.assertEqual(self.parcel.owner, self.recipient)

    def test_wrong_signer_is_not_used(self):
        # Wallet fell back to the system account and could not be switched.
        bc = fake_blockchain(SYSTEM_ADDR)
        self.client.force_login(self.recipient)
        with mock.patch(BLOCKCHAIN_PATH, return_value=bc):
            self.client.post(self.url)
        bc.accept_transfer.assert_not_called()
        self.transfer.refresh_from_db()
        self.assertEqual(self.transfer.status, Transfer.SENDER_APPROVED)

    def test_recipient_cannot_accept_while_pending(self):
        pending = Transfer.objects.create(
            sender=self.recipient, recipient=self.sender,
            parcel=Parcel.objects.create(land_id='TEST02', owner=self.recipient,
                                         owner_address=RECIPIENT_ADDR, size_sqm=Decimal('5')))
        bc = fake_blockchain(SENDER_ADDR)
        self.client.force_login(self.sender)
        with mock.patch(BLOCKCHAIN_PATH, return_value=bc):
            self.client.post(reverse('transfer:transfer_accept', args=[pending.pk]))
        bc.accept_transfer.assert_not_called()
        pending.refresh_from_db()
        self.assertEqual(pending.status, Transfer.PENDING)

    def test_outsider_is_forbidden(self):
        self.client.force_login(self.other)
        with mock.patch(BLOCKCHAIN_PATH) as svc:
            resp = self.client.post(self.url)
        self.assertEqual(resp.status_code, 403)
        svc.assert_not_called()


class TransferCreateViewTests(TransferTestBase):
    url_name = 'transfer:transfer_create'

    def post_create(self, bc):
        self.client.force_login(self.sender)
        with mock.patch(BLOCKCHAIN_PATH, return_value=bc) as svc:
            resp = self.client.post(reverse(self.url_name), {
                'parcel': self.parcel.pk, 'recipient': self.recipient.pk, 'terms': 'x'})
        return resp, svc

    def test_refuses_when_not_onchain_owner(self):
        # DB says sender owns it, chain says `other` does. Must NOT sign as `other`.
        bc = fake_blockchain(SENDER_ADDR, parcel_owner=OTHER_ADDR)
        resp, svc = self.post_create(bc)
        self.assertEqual(resp.status_code, 200)  # form re-rendered with error
        bc.initiate_transfer.assert_not_called()
        for call in svc.call_args_list:
            self.assertEqual(call.kwargs.get('user'), self.sender)
        self.assertFalse(Transfer.objects.exists())

    def test_refuses_when_wallet_fell_back_to_system(self):
        bc = fake_blockchain(SYSTEM_ADDR, parcel_owner=SENDER_ADDR)
        resp, _ = self.post_create(bc)
        self.assertEqual(resp.status_code, 200)
        bc.initiate_transfer.assert_not_called()
        self.assertFalse(Transfer.objects.exists())

    def test_owner_can_initiate(self):
        bc = fake_blockchain(SENDER_ADDR)
        resp, _ = self.post_create(bc)
        self.assertEqual(resp.status_code, 302)
        bc.initiate_transfer.assert_called_once()
        t = Transfer.objects.get()
        self.assertEqual(t.status, Transfer.PENDING)
        self.assertEqual(t.sender, self.sender)


class TransferRedirectTests(TransferTestBase):
    """Cancel/Reject used to redirect to an un-namespaced URL name and crash."""

    def test_cancel_redirects_to_detail(self):
        t = self.make_transfer()
        self.client.force_login(self.sender)
        with mock.patch(BLOCKCHAIN_PATH, return_value=fake_blockchain(SENDER_ADDR)):
            resp = self.client.post(reverse('transfer:transfer_cancel', args=[t.pk]))
        self.assertRedirects(resp, reverse('transfer:transfer_detail', args=[t.pk]),
                             fetch_redirect_response=False)
        t.refresh_from_db()
        self.assertEqual(t.status, Transfer.CANCELED)

    def test_cancel_non_pending_redirects_instead_of_crashing(self):
        t = self.make_transfer()
        t.approve_by_sender()
        self.client.force_login(self.sender)
        resp = self.client.post(reverse('transfer:transfer_cancel', args=[t.pk]))
        self.assertRedirects(resp, reverse('transfer:transfer_detail', args=[t.pk]),
                             fetch_redirect_response=False)

    def test_reject_redirects_to_detail(self):
        t = self.make_transfer()
        self.client.force_login(self.recipient)
        with mock.patch(BLOCKCHAIN_PATH, return_value=fake_blockchain(RECIPIENT_ADDR)):
            resp = self.client.post(reverse('transfer:transfer_reject', args=[t.pk]))
        self.assertRedirects(resp, reverse('transfer:transfer_detail', args=[t.pk]),
                             fetch_redirect_response=False)


class FreezeParcelViewTests(TransferTestBase):
    PATH = 'registration.views.parcel_views.BlockchainService'

    def setUp(self):
        super().setUp()
        self.staff = make_user('staffer', SYSTEM_ADDR)
        self.staff.is_staff = True
        self.staff.save()
        self.url = reverse('parcel:parcel_freeze', args=[self.parcel.pk])

    def test_owner_cannot_freeze(self):
        # freezeParcel() is admin-only on chain, so the owner is refused here too.
        self.client.force_login(self.sender)
        with mock.patch(self.PATH) as svc:
            resp = self.client.post(self.url)
        self.assertEqual(resp.status_code, 403)
        svc.assert_not_called()
        self.parcel.refresh_from_db()
        self.assertFalse(self.parcel.is_frozen)

    def test_staff_freeze_uses_system_wallet_and_records_tx(self):
        bc = fake_blockchain(SYSTEM_ADDR)
        bc.set_parcel_frozen.return_value = TX_HASH
        self.client.force_login(self.staff)
        with mock.patch(self.PATH, return_value=bc) as svc:
            self.client.post(self.url)
        svc.assert_called_once_with()  # no user => system (contract admin) wallet
        bc.set_parcel_frozen.assert_called_once_with('TEST01', True)
        self.parcel.refresh_from_db()
        self.assertTrue(self.parcel.is_frozen)
        self.assertNotEqual(self.parcel.transaction_hash, TX_HASH)  # registration tx kept
        self.assertTrue(self.parcel.metadata_versions.filter(transaction_hash=TX_HASH).exists())

    def test_chain_failure_leaves_parcel_unchanged(self):
        bc = fake_blockchain(SYSTEM_ADDR)
        bc.set_parcel_frozen.side_effect = BlockchainServiceError('Only admin')
        self.client.force_login(self.staff)
        with mock.patch(self.PATH, return_value=bc):
            self.client.post(self.url)
        self.parcel.refresh_from_db()
        self.assertFalse(self.parcel.is_frozen)
        self.assertFalse(self.parcel.metadata_versions.filter(is_status_change=True).exists())


class BlockchainServiceInstanceTests(TestCase):
    """BlockchainService used to be a process-wide singleton: the first wallet
    loaded signed for every later user. Each caller must get its own instance."""

    def test_each_caller_gets_its_own_wallet(self):
        from registration.services.blockchain_service import BlockchainService

        def no_node(self):
            self.w3 = None
            self.contract = None

        alice, bob = mock.Mock(username='alice'), mock.Mock(username='bob')
        with mock.patch.object(BlockchainService, 'setup_web3_connection', no_node):
            a = BlockchainService(user=alice)
            b = BlockchainService(user=bob)
            system = BlockchainService()
        self.assertIsNot(a, b)
        self.assertIs(a.user, alice)
        self.assertIs(b.user, bob)
        self.assertIsNone(system.user)



class RegistryFundingTests(TestCase):
    """Funding new wallets from the registry wallet on a public test network."""
    KEY = '0x' + '11' * 32

    def service(self, status):
        from registration.services.blockchain_service import BlockchainService
        svc = BlockchainService.__new__(BlockchainService)  # skip the node connection
        w3 = mock.MagicMock()
        w3.eth.chain_id = 11155111
        w3.eth.gas_price = 10
        w3.eth.estimate_gas.return_value = 207391  # new-account transfer on Sepolia
        w3.eth.get_transaction_count.return_value = 0
        w3.eth.send_raw_transaction.return_value = b'' * 32
        w3.eth.wait_for_transaction_receipt.return_value = {'status': status}
        w3.to_wei.side_effect = lambda v, unit: int(Decimal(str(v)) * 10**18)
        svc.w3 = w3
        return svc, w3

    def test_uses_gas_estimate_and_reports_success(self):
        from django.test import override_settings
        svc, w3 = self.service(status=1)
        with override_settings(BLOCKCHAIN_CONFIG={'ETHEREUM_PRIVATE_KEY': self.KEY}):
            self.assertTrue(svc._fund_from_system_wallet(RECIPIENT_ADDR, 0.005))
        self.assertEqual(w3.eth.send_raw_transaction.call_count, 1)
        w3.eth.estimate_gas.assert_called_once()

    def test_failed_transfer_is_not_reported_as_funded(self):
        from django.test import override_settings
        svc, _ = self.service(status=0)
        with override_settings(BLOCKCHAIN_CONFIG={'ETHEREUM_PRIVATE_KEY': self.KEY}):
            self.assertFalse(svc._fund_from_system_wallet(RECIPIENT_ADDR, 0.005))

class ParcelCouchDBSyncTests(TransferTestBase):
    """Parcels are mirrored to the CouchDB 'parcels' database on save/delete."""

    def test_document_matches_init_couchdb_views(self):
        from registration.signals import parcel_to_couchdb_doc, parcel_couchdb_id
        doc = parcel_to_couchdb_doc(self.parcel)
        # Fields the by_land_id / by_owner_id views emit on:
        self.assertEqual(doc['type'], 'parcel')
        self.assertEqual(doc['land_id'], 'TEST01')
        self.assertEqual(doc['owner_id'], self.sender.pk)
        self.assertEqual(doc['owner_username'], 'sender')
        self.assertEqual(parcel_couchdb_id(self.parcel.pk), f'parcel_{self.parcel.pk}')
        self.assertNotIn('encrypted_private_key', doc)

    def test_save_upserts_with_stable_id(self):
        fake_db = mock.MagicMock()
        with mock.patch('registration.couchdb_client.get_or_create_db', return_value=fake_db) as get_db, \
             mock.patch('registration.couchdb_client.upsert') as upsert:
            self.parcel.is_frozen = True
            self.parcel.save()
        get_db.assert_called_with('parcels')
        doc_id, doc = upsert.call_args.args[1], upsert.call_args.args[2]
        self.assertEqual(doc_id, f'parcel_{self.parcel.pk}')
        self.assertTrue(doc['is_frozen'])

    def test_owner_change_is_synced(self):
        with mock.patch('registration.couchdb_client.get_or_create_db'), \
             mock.patch('registration.couchdb_client.upsert') as upsert:
            t = self.make_transfer()
            t.approve_by_sender()
            t.approve_by_recipient(TX_HASH)
        parcel_docs = [c.args[2] for c in upsert.call_args_list if c.args[2].get('type') == 'parcel']
        self.assertEqual(parcel_docs[-1]['owner_id'], self.recipient.pk)

    def test_delete_removes_document(self):
        fake_db = mock.MagicMock()
        fake_db.get.return_value = {'_id': f'parcel_{self.parcel.pk}', '_rev': '1-x'}
        pk = self.parcel.pk
        with mock.patch('registration.couchdb_client.get_or_create_db', return_value=fake_db):
            self.parcel.delete()
        fake_db.get.assert_called_with(f'parcel_{pk}')
        fake_db.delete.assert_called_once()

    def test_couchdb_failure_does_not_block_saving(self):
        # The class-level stub already makes every CouchDB call fail.
        self.parcel.size_sqm = Decimal('321.00')
        self.parcel.save()
        self.parcel.refresh_from_db()
        self.assertEqual(self.parcel.size_sqm, Decimal('321.00'))



class CouchDBSwitchedOffTests(TransferTestBase):
    """COUCHDB_ENABLED=False: the site works and never contacts CouchDB."""

    def test_no_couchdb_calls_on_save_and_delete(self):
        from django.test import override_settings
        with override_settings(COUCHDB_ENABLED=False),              mock.patch('couchdb.http.Session.request') as request:
            self.parcel.size_sqm = Decimal('654.00')
            self.parcel.save()
            self.sender.first_name = 'Changed'
            self.sender.save()
            self.parcel.delete()
        request.assert_not_called()

    def test_helpers_report_switched_off(self):
        from django.test import override_settings
        from registration.couchdb_client import CouchDBDisabled, get_or_create_db
        from registration.couchdb_utils import get_couchdb_connection as utils_connection
        from registration.models.utils import get_couchdb_connection as model_connection
        with override_settings(COUCHDB_ENABLED=False):
            self.assertIsNone(model_connection())
            self.assertIsNone(utils_connection())
            with self.assertRaises(CouchDBDisabled):
                get_or_create_db('parcels')

    def test_health_view_says_switched_off(self):
        from django.test import RequestFactory, override_settings
        from registration.views.views_couchdb import couchdb_health
        with override_settings(COUCHDB_ENABLED=False):
            resp = couchdb_health(RequestFactory().get('/'))
        self.assertEqual(resp.status_code, 503)
        self.assertIn(b'switched off', resp.content)

class LoginTests(TransferTestBase):
    def test_staff_can_log_in_with_username_or_email(self):
        staff = make_user('boss', SYSTEM_ADDR)
        staff.is_staff = True
        staff.email = 'boss@example.com'
        staff.save()
        for login in ('boss', 'boss@example.com'):
            self.client.logout()
            resp = self.client.post(reverse('auth:login'), {'username': login, 'password': 'pw-boss-123'})
            self.assertRedirects(resp, reverse('admin_panel:admin_dashboard'), fetch_redirect_response=False)

    def test_wrong_password_is_refused(self):
        resp = self.client.post(reverse('auth:login'), {'username': 'sender', 'password': 'nope'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Please enter a correct username/email and password')


class AdminParcelCreateTests(TransferTestBase):
    PATH = 'registration.views.admin_views.BlockchainService'

    def setUp(self):
        super().setUp()
        self.staff = make_user('registrar', SYSTEM_ADDR)
        self.staff.is_staff = True
        self.staff.save()
        self.client.force_login(self.staff)
        self.url = reverse('admin_panel:admin_parcel_create')

    def post(self, bc, **extra):
        data = {'land_id': 'NEW01', 'owner': self.recipient.pk,
                'owner_address': RECIPIENT_ADDR, 'size_sqm': '50.00', **extra}
        with mock.patch(self.PATH, return_value=bc) as svc:
            resp = self.client.post(self.url, data)
        return resp, svc

    def test_page_renders(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_registers_for_chosen_owner_with_system_wallet(self):
        bc = fake_blockchain(SYSTEM_ADDR)
        bc.register_parcel.return_value = TX_HASH
        resp, svc = self.post(bc)
        self.assertEqual(resp.status_code, 302)
        svc.assert_called_once_with()  # system (contract admin) wallet
        parcel = Parcel.objects.get(land_id='NEW01')
        self.assertEqual(parcel.owner, self.recipient)          # not the admin
        self.assertEqual(parcel.owner_address.lower(), RECIPIENT_ADDR.lower())
        self.assertEqual(parcel.transaction_hash, TX_HASH)
        land_id, owner, doc_hash = bc.register_parcel.call_args.args
        self.assertEqual((land_id, owner.lower()), ('NEW01', RECIPIENT_ADDR.lower()))
        self.assertTrue(doc_hash.startswith('sha256:'))  # no file uploaded -> fingerprint

    def test_chain_failure_leaves_no_parcel(self):
        bc = fake_blockchain(SYSTEM_ADDR)
        bc.register_parcel.side_effect = BlockchainServiceError('Parcel already registered')
        resp, _ = self.post(bc)
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Parcel.objects.filter(land_id='NEW01').exists())


class AdminVerifyAndDashboardTests(TransferTestBase):
    def test_verify_user_redirects_to_user_page(self):
        staff = make_user('verifier', SYSTEM_ADDR)
        staff.is_staff = True
        staff.save()
        self.client.force_login(staff)
        resp = self.client.post(reverse('admin_panel:admin_verify_user', args=[self.other.pk]))
        self.assertRedirects(resp, reverse('admin_panel:admin_user_detail', args=[self.other.pk]),
                             fetch_redirect_response=False)
        self.other.refresh_from_db()
        self.assertTrue(self.other.is_verified)

    def test_dashboard_shows_wallet_balance(self):
        fake_w3 = mock.MagicMock()
        fake_w3.is_connected.return_value = True
        fake_w3.eth.block_number = 7
        fake_w3.is_address.return_value = True
        fake_w3.eth.get_balance.return_value = 10_000 * 10**18
        fake_w3.from_wei.side_effect = lambda v, unit: Decimal(v) / Decimal(10**18)
        self.client.force_login(self.sender)
        with mock.patch('registration.views.dashboard_views.w3', fake_w3):
            resp = self.client.get(reverse('profile:user_dashboard'))
        fake_w3.eth.get_balance.assert_called_once_with(SENDER_ADDR)
        self.assertContains(resp, '10000.0000 ETH')


class FakeChain:
    """Minimal stand-in for web3 with N blocks; block 1 holds one transaction."""

    def __init__(self, n_blocks, salt='a'):
        from hexbytes import HexBytes
        self.salt = salt
        self.HexBytes = HexBytes
        self.n = n_blocks
        self.eth = self

    def _h(self, i):
        return self.HexBytes(bytes.fromhex(f'{self.salt * 2}{i:062x}'))

    @property
    def block_number(self):
        return self.n - 1

    def get_block(self, height, full_transactions=False):
        txs = []
        if height == 1:
            txs = [{'hash': self.HexBytes(b'\x11' * 32), 'from': SENDER_ADDR, 'to': RECIPIENT_ADDR,
                    'value': 2 * 10**18, 'gasPrice': 10**9}]
        return {'hash': self._h(height), 'number': height, 'timestamp': 1_700_000_000 + height,
                'parentHash': self._h(height - 1) if height else self.HexBytes(b'\x00' * 32),
                'miner': SYSTEM_ADDR, 'difficulty': 0, 'nonce': self.HexBytes(b'\x00' * 8),
                'gasUsed': 21000 if txs else 0, 'gasLimit': 30_000_000, 'transactions': txs}

    def get_transaction_receipt(self, tx_hash):
        return {'status': 1, 'gasUsed': 21000, 'effectiveGasPrice': 10**9, 'contractAddress': None}


class ExplorerSyncTests(TransferTestBase):
    def test_imports_blocks_and_transactions(self):
        from registration.models import Block, BlockchainTransaction
        from registration.services.explorer_sync import sync_explorer
        self.assertEqual(sync_explorer(w3=FakeChain(3)), (3, 1))
        self.assertEqual(Block.objects.count(), 3)
        tx = BlockchainTransaction.objects.get()
        self.assertEqual(tx.tx_hash, '11' * 32)       # stored without 0x
        self.assertEqual(tx.amount, Decimal('2.00000000'))
        self.assertEqual(tx.fee, Decimal('0.00002100'))
        self.assertEqual(tx.status, 'confirmed')
        # Second run imports only new blocks
        self.assertEqual(sync_explorer(w3=FakeChain(3)), (0, 0))
        self.assertEqual(sync_explorer(w3=FakeChain(5)), (2, 0))

    def test_rebuilds_after_node_restart(self):
        from registration.models import Block
        from registration.services.explorer_sync import sync_explorer
        sync_explorer(w3=FakeChain(5, salt='a'))
        # Node restarted: a different, shorter chain.
        self.assertEqual(sync_explorer(w3=FakeChain(2, salt='b')), (2, 1))
        self.assertEqual(Block.objects.count(), 2)
        self.assertTrue(Block.objects.get(height=0).hash.startswith('bb'))

    def test_explorer_and_detail_pages_render(self):
        from registration.services import explorer_sync
        with mock.patch.object(explorer_sync, '_connect', return_value=FakeChain(3)):
            self.assertEqual(self.client.get(reverse('blockchain-explorer')).status_code, 200)
        self.client.force_login(self.sender)
        self.assertEqual(self.client.get(reverse('blockchain:block_detail', args=[1])).status_code, 200)
        for h in ('11' * 32, '0x' + '11' * 32):
            self.assertEqual(self.client.get(reverse('blockchain:transaction_detail', args=[h])).status_code, 200)

    def test_address_page(self):
        self.client.force_login(self.sender)
        with mock.patch('registration.views.blockchain_views.BlockchainService') as svc:
            svc.return_value.w3.eth.get_balance.return_value = 5 * 10**18
            svc.return_value.w3.from_wei.return_value = Decimal('5')
            svc.return_value.contract = None
            resp = self.client.get(reverse('blockchain:address_detail', args=[SENDER_ADDR]))
        self.assertContains(resp, 'TEST01')        # sender's parcel is listed
        self.assertContains(resp, '5.0000 ETH')
        bad = self.client.get(reverse('blockchain:address_detail', args=['nope']))
        self.assertContains(bad, 'not a valid wallet address')


class ParcelCertificateTests(TransferTestBase):
    def test_certificate_names_owner_and_links_to_parcel(self):
        staff = make_user('printer', SYSTEM_ADDR)
        staff.is_staff = True
        staff.save()
        self.sender.first_name, self.sender.last_name = 'Amina', 'Kabila'
        self.sender.save()
        self.client.force_login(staff)  # printed by staff, not by the owner
        resp = self.client.get(reverse('parcel:parcel_print', args=[self.parcel.pk]))
        self.assertEqual(resp.status_code, 200)
        body = resp.content.decode()
        self.assertIn('AMINA KABILA', body.split('Mlle, Mme, M.')[1][:200])  # addressee = owner
        self.assertIn('BL-', body)                       # document number
        self.assertIn('Ne remplace pas un titre foncier officiel', body)
        self.assertNotIn('printer', body)
        self.assertIn('100.00', body)
        self.assertIn('http://testserver' + reverse('parcel:parcel_detail', args=[self.parcel.pk]), body)

    def test_other_users_cannot_print(self):
        self.client.force_login(self.other)
        resp = self.client.get(reverse('parcel:parcel_print', args=[self.parcel.pk]))
        self.assertEqual(resp.status_code, 403)


class LanguageTests(TestCase):
    def test_switcher_sets_language_and_returns_to_page(self):
        resp = self.client.post('/i18n/setlang/', {'language': 'fr', 'next': '/docs/'})
        self.assertRedirects(resp, '/docs/', fetch_redirect_response=False)
        page = self.client.get('/docs/')
        self.assertContains(page, 'Documentation de Blockland')
        self.assertContains(page, '<html lang="fr"')

    def test_each_language_has_its_docs_and_menu(self):
        expected = {'en': ('Blockland documentation', 'Explorer'),
                    'fr': ('Documentation de Blockland', 'Explorateur'),
                    'ko': ('Blockland 문서', '탐색기'),
                    'zh-hans': ('Blockland 文档', '浏览器'),
                    'sw': ('Mwongozo wa Blockland', 'Kivinjari')}
        for lang, (docs_title, menu_item) in expected.items():
            with self.subTest(lang=lang):
                self.client.cookies['django_language'] = lang
                page = self.client.get('/docs/')
                self.assertContains(page, docs_title)
                self.assertContains(page, menu_item)

    def test_browser_language_is_used_by_default(self):
        page = self.client.get('/', HTTP_ACCEPT_LANGUAGE='ko-KR,ko;q=0.9')
        self.assertContains(page, '<html lang="ko"')


class PublicNetworkWalletTests(TransferTestBase):
    """On a public network (e.g. Sepolia) the well-known local test keys are
    public, so users must get fresh random wallets funded by the registry."""

    PUBLIC_TEST_ADDRESSES = {SENDER_ADDR.lower(), RECIPIENT_ADDR.lower(), OTHER_ADDR.lower(), SYSTEM_ADDR.lower()}

    def test_new_user_gets_random_wallet_and_is_funded(self):
        from django.test import override_settings
        with override_settings(BLOCKCHAIN_IS_LOCAL=False), \
             mock.patch('registration.services.blockchain_service.BlockchainService') as svc:
            user = User.objects.create_user(username='newcomer', password='pw-newcomer-123')
        self.assertTrue(user.blockchain_address.startswith('0x'))
        self.assertNotIn(user.blockchain_address.lower(), self.PUBLIC_TEST_ADDRESSES)
        svc.return_value.fund_user_account.assert_called_once_with(user.blockchain_address)

    def test_test_key_lookup_disabled_off_local_chain(self):
        from django.test import override_settings
        from registration.services.blockchain_service import BlockchainService
        svc = BlockchainService.__new__(BlockchainService)  # no node connection needed
        with override_settings(BLOCKCHAIN_IS_LOCAL=False):
            self.assertIsNone(svc._find_private_key_in_ganache(SENDER_ADDR))

    def test_funding_uses_signed_transfer_and_refuses_mainnet(self):
        from django.test import override_settings
        from registration.services.blockchain_service import BlockchainService
        svc = BlockchainService.__new__(BlockchainService)
        svc.w3 = mock.MagicMock()
        with override_settings(BLOCKCHAIN_IS_LOCAL=False, WALLET_FUND_AMOUNT_ETH=0.005):
            with mock.patch.object(BlockchainService, '_fund_from_system_wallet', return_value=True) as fund:
                self.assertTrue(svc.fund_user_account(RECIPIENT_ADDR))
            fund.assert_called_once_with(RECIPIENT_ADDR, 0.005)
            svc.w3.eth.chain_id = 1  # Ethereum mainnet
            self.assertFalse(svc._fund_from_system_wallet(RECIPIENT_ADDR, 0.005))
            svc.w3.eth.send_raw_transaction.assert_not_called()


class PublicExplorerSyncTests(TransferTestBase):
    CONTRACT = '0x5FbDB2315678afecb367f032d93F642f64180aa3'

    def fake_chain(self, latest):
        chain = FakeChain(latest + 1)
        tx_hash = b'\x22' * 32
        chain.get_logs = mock.Mock(side_effect=lambda f: [{'transactionHash': chain.HexBytes(tx_hash)}]
                                   if f['fromBlock'] <= 105 <= f['toBlock'] else [])
        chain.get_transaction = mock.Mock(return_value={
            'hash': chain.HexBytes(tx_hash), 'blockNumber': 105, 'from': SYSTEM_ADDR,
            'to': self.CONTRACT, 'value': 0, 'gasPrice': 10**9})
        return chain

    def test_imports_only_contract_events_from_start_block(self):
        from django.test import override_settings
        from registration.models import Block, BlockchainTransaction, ExplorerSyncState
        from registration.services.explorer_sync import sync_explorer
        cfg = {'CONTRACT_ADDRESS': self.CONTRACT}
        with override_settings(BLOCKCHAIN_IS_LOCAL=False, BLOCKCHAIN_NETWORK='sepolia',
                               EXPLORER_START_BLOCK=100, EXPLORER_MAX_BLOCK_RANGE=50, BLOCKCHAIN_CONFIG=cfg):
            chain = self.fake_chain(latest=120)
            self.assertEqual(sync_explorer(w3=chain), (1, 1))
            first = chain.get_logs.call_args.args[0]
            self.assertEqual((first['fromBlock'], first['toBlock']), (100, 120))  # starts at deploy block
            self.assertEqual(Block.objects.count(), 1)                          # only the event's block
            self.assertEqual(BlockchainTransaction.objects.get().tx_hash, '22' * 32)
            self.assertEqual(ExplorerSyncState.objects.get().last_block, 120)
            # Next call scans only new blocks and doesn't duplicate.
            chain = self.fake_chain(latest=130)
            self.assertEqual(sync_explorer(w3=chain), (0, 0))
            nxt = chain.get_logs.call_args.args[0]
            self.assertEqual((nxt['fromBlock'], nxt['toBlock']), (121, 130))
