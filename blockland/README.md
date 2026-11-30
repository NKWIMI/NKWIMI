# Blockland

A land registry built with Django and an Ethereum smart contract. Administrators register land parcels, owners transfer them to other users, and every registration, transfer and freeze is recorded on the blockchain, so ownership history can't be quietly changed.

**Live test site:** https://blockland-y7xe.onrender.com (runs on the Sepolia test network; the first visit after a quiet period takes up to a minute to start)

> This is a test project. Wallet keys are stored unencrypted in the database and the hosted site uses a test network, so don't use it with real funds or real land titles.

## What it does

- **Parcels:** admins register parcels for users, with location, size and documents. Each parcel is written to the `LandRegistry` contract.
- **Transfers:** the owner starts a transfer and the recipient accepts it. Ownership changes on the blockchain first, then in the database.
- **Freezing:** admins can freeze a parcel (for example during a dispute) so it can't be transferred.
- **Certificates:** a printable land certificate with a QR code for each parcel.
- **Block explorer:** browse the blocks and transactions recorded by the registry.
- **Wallets:** every user gets their own Ethereum wallet, funded with a little test ETH when the account is created.
- **Languages:** English, French, Korean, Chinese (Simplified) and Swahili.

## Built with

| Part | Technology |
|---|---|
| Web app | Python 3.13, Django 5.2 |
| Smart contract | Solidity 0.8.9 (`blockchain/contracts/`), Hardhat |
| Blockchain access | web3.py 7 |
| Main database | SQLite locally, PostgreSQL when hosted |
| Extra record copy | CouchDB (local only, optional) |
| Document reading | Tesseract OCR (local only) |

## Running it on your computer

See **[SETUP.md](SETUP.md)**. In short: install Python, Node.js and CouchDB, start the local blockchain with `npx hardhat node --port 7545`, deploy the contract, then run `run.bat`.

Tests: `python manage.py test registration.tests`

## How the hosted version works

The live site runs on free services. Each one fills a gap in the free web hosting:

| Service | What it does | Why it's needed |
|---|---|---|
| [Render](https://render.com) | Runs the website | Free Python hosting that rebuilds automatically on every push to `main` |
| [Neon](https://neon.tech) | Stores users, parcels and transfers (PostgreSQL) | Render's free disk is wiped on every deploy and restart, so a database file there would lose all data. Render's own free database is deleted after 30 days; Neon's free plan has no time limit |
| [Alchemy](https://www.alchemy.com) + Sepolia | Connects the app to the Ethereum Sepolia test network | Ownership records live on a public test blockchain instead of a local one |

**CouchDB is switched off on the hosted site** (`COUCHDB_ENABLED=False`). Locally, the app keeps an extra copy of its records in CouchDB. IBM Cloudant offers hosted CouchDB but needs a credit card, and the copy only duplicates what Neon and the blockchain already store, so the hosted site runs without it. To use Cloudant later, set `COUCHDB_ENABLED=True` and add its credentials in Render.

The full step-by-step setup is in **[HOSTING.md](HOSTING.md)**.

### Limits of the free plans

- The site sleeps after 15 minutes without visitors; the next visit takes up to a minute.
- Uploaded documents are deleted when Render redeploys or restarts the site. Parcel records are safe in Neon and on the blockchain.
- Document text reading (OCR) is not available on Render.
- The registry wallet funds each new user with 0.005 test ETH and needs topping up from a Sepolia faucet from time to time.

## Project layout

| Folder | Contents |
|---|---|
| `blockland/` | Django settings and main URLs |
| `registration/` | Models, views, blockchain service, explorer sync, tests |
| `blockchain/` | Solidity contract, Hardhat config and deploy scripts |
| `templates/`, `static/` | Pages and styles |
| `locale/` | Translations |
| `ai/` | Identity document checks |
