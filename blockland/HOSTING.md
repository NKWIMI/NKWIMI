# Hosting Blockland for free

The hosted version runs on three free services, plus an optional fourth:

| Part | Service | What you get from it |
|---|---|---|
| Web app | [Render](https://render.com) (free web service) | the public address, e.g. `https://blockland.onrender.com` |
| Database | [Neon](https://neon.tech) (free Postgres) | `DATABASE_URL` |
| CouchDB (optional) | [IBM Cloudant](https://www.ibm.com/products/cloud/free/nosql-database) (Lite plan) | `COUCHDB_URL`, `COUCHDB_USERNAME`, `COUCHDB_PASSWORD` |
| Blockchain | Ethereum **Sepolia** test network through [Alchemy](https://www.alchemy.com) | `BLOCKCHAIN_RPC_URL` |

Everything below happens in your browser or in **cmd** in the `blockland` folder, with `venv\Scripts\activate` run first.

> **Test network only.** Sepolia ETH has no value. Wallet keys are still stored unencrypted in the database, so never use this setup with real funds or real land titles.

## 1. Create a registry wallet

This wallet deploys the contract, registers and freezes parcels, and gives each new user a little test ETH.

```
python -c "from eth_account import Account; a = Account.create(); print('Address:', a.address); print('Key:    ', a.key.hex())"
```

Keep the key private: it goes only into `blockchain\.env` and Render's settings.

## 2. Get Sepolia test ETH for that wallet

Paste the **address** into a Sepolia faucet, for example the [Alchemy faucet](https://www.alchemy.com/faucets/ethereum-sepolia) (about 0.1 ETH per day). Some faucets require the wallet to have a little real ETH or past activity on Ethereum mainnet. If one refuses, try another Sepolia faucet.

You need roughly **0.02 ETH** to deploy the contract, plus **0.005 ETH per user** (set by `WALLET_FUND_AMOUNT_ETH`).

## 3. Get a Sepolia RPC address from Alchemy

Create a free Alchemy account → **Create new app** → network **Ethereum Sepolia**. Copy the **HTTPS** endpoint, which looks like `https://eth-sepolia.g.alchemy.com/v2/<key>`.

## 4. Deploy the contract to Sepolia

Add to `blockchain\.env`:
```
SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/<key>
SEPOLIA_PRIVATE_KEY=<registry wallet key from step 1>
```
Then:
```
cd blockchain
npx hardhat run scripts/deploy.js --network sepolia
cd ..
```
Write down the two values it prints: `CONTRACT_ADDRESS` and `EXPLORER_START_BLOCK`.

## 5. Create the database on Neon

Create a free Neon project. Copy its **connection string** (`postgresql://…?sslmode=require`). This is `DATABASE_URL`.

## 6. CouchDB: off by default, or IBM Cloudant

The hosted site runs **without CouchDB** by default (`COUCHDB_ENABLED=False` in `render.yaml`). CouchDB only keeps an extra copy of the records: users, parcels and transfers are still saved in Neon and recorded on Sepolia, so you can skip this step.

To use CouchDB anyway: create a free IBM Cloud account → **Cloudant** → plan **Lite**. For **Authentication method**, choose **IAM and legacy credentials**. Then open the instance → **Service credentials** → **New credential**. From it, copy:
- `url` → `COUCHDB_URL` (`https://…cloudantnosqldb.appdomain.cloud`)
- `username` → `COUCHDB_USERNAME`
- `password` → `COUCHDB_PASSWORD`

Then, in step 8, set `COUCHDB_ENABLED` to `True` in Render and add those three values.

## 7. Prepare the hosted databases from your computer

Render's free plan has no command line, so you set up the tables, the CouchDB databases and the first admin account from your own computer. In cmd, set the hosted values **for this window only**:
```
set DATABASE_URL=<Neon connection string>
set COUCHDB_ENABLED=False
set BLOCKCHAIN_NETWORK=sepolia

python manage.py migrate
python manage.py createsuperuser
```
If you set up Cloudant in step 6, use `set COUCHDB_ENABLED=True` instead, add `set COUCHDB_URL=…`, `set COUCHDB_USERNAME=…` and `set COUCHDB_PASSWORD=…`, and also run `python manage.py init_couchdb`.
Close this cmd window afterwards, so your local site goes back to your local database.

## 8. Deploy on Render

1. Sign in to Render with GitHub and allow access to the `blockland-registry` repository.
2. **New → Blueprint** → choose `blockland-registry`. Render reads `render.yaml`.
3. Fill in the values it asks for:

| Variable | Value |
|---|---|
| `DATABASE_URL` | step 5 |
| `COUCHDB_URL`, `COUCHDB_USERNAME`, `COUCHDB_PASSWORD` | only if you set up Cloudant in step 6 (also set `COUCHDB_ENABLED` to `True`) |
| `BLOCKCHAIN_RPC_URL` | step 3 |
| `CONTRACT_ADDRESS`, `EXPLORER_START_BLOCK` | step 4 |
| `ETHEREUM_PRIVATE_KEY` | registry wallet key, step 1 |

4. Click **Apply**. The first build takes several minutes. Your site is then at `https://<name>.onrender.com`. Log in with the admin from step 7.

## What to expect on the free plans

- **Slow first visit:** the free Render service sleeps after 15 minutes without visitors, and the next visit takes up to a minute to wake it.
- **Uploaded files are temporary:** Render's free disk is wiped on every deploy and restart. Parcel data is safe in Neon and on the blockchain, but uploaded documents in `media/` are lost. Use IPFS (Pinata) for documents if they must persist.
- **No document text reading:** Tesseract OCR isn't installed on Render, so the OCR step is skipped there.
- **Test ETH runs out:** each new user wallet receives `WALLET_FUND_AMOUNT_ETH` (0.005) from the registry wallet. Top the registry wallet up from a faucet when needed.
- **On a public network,** every user gets a new random wallet. The well-known local test keys are never used there.

## Updating the hosted site

Push to the `main` branch on GitHub, and Render rebuilds and redeploys automatically. Database migrations run during the build.
