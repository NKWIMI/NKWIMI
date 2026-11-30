# Blockland – how to run it

Blockchain land registration system (Django + Ethereum smart contract + CouchDB + IPFS).
These steps are for **Windows 10/11**.

## What you need

| Tool | Version | Install | Used for |
|---|---|---|---|
| Python | **3.13** | `winget install -e --id Python.Python.3.13` | the Django web app |
| Node.js | 20 or 22 LTS | `winget install -e --id OpenJS.NodeJS.LTS` | Hardhat: compiles the contract and runs the local blockchain |
| Git | any | `winget install -e --id Git.Git` | cloning the project; one Python package is installed from GitHub |
| Apache CouchDB | 3.x | Windows installer (.msi) from https://couchdb.apache.org/#download | metadata database on port **5984** |
| Tesseract OCR | 5.x | `winget install -e --id UB-Mannheim.TesseractOCR` | reading text from uploaded documents |
| Redis *(optional)* | – | `winget install -e --id Redis.Redis` | only if live notifications are set to use Redis |

You do **not** need Ganache: Hardhat (installed by `setup.bat`) runs the local blockchain on the same port, 7545.

After installing, **close cmd and open a new one** so Windows finds the new tools.

## Setup (first time)

1. **Get the project** and open cmd in its folder:
   ```
   git clone https://github.com/NKWIMI/blockland-registry.git blockland
   cd blockland
   ```
2. **Run the setup script.** It creates `venv`, installs all packages, compiles the contract, creates `.env` from the template, and builds the database:
   ```
   setup.bat
   ```
3. **Install CouchDB** with the .msi installer. When it asks for an admin account, use the username `admin` and choose a password. Check it at http://127.0.0.1:5984/_utils.
4. **Start the local blockchain** in a separate cmd window and leave it open:
   ```
   cd blockchain
   npx hardhat node --port 7545
   ```
   It prints 20 test accounts with 10000 ETH each.
5. **Fill in `.env`** (`notepad .env`):
   - `COUCHDB_PASSWORD`: the CouchDB password from step 3
   - `ETHEREUM_PRIVATE_KEY` and `FUNDER_PRIVATE_KEY`: the **Private Key of Account #0** from step 4. This wallet deploys the contract and is the registry's admin wallet.
   - `SECRET_KEY`: make one with `python -c "import secrets; print(secrets.token_urlsafe(50))"`
   - `IPFS_API_KEY` / `IPFS_API_SECRET`: from https://app.pinata.cloud → API Keys, or set `REQUIRE_IPFS=False`

   Put the same Account #0 key in `blockchain\.env` as `PRIVATE_KEY=`.
6. **Deploy the smart contract** (in another cmd window, with the node from step 4 still running):
   ```
   cd blockchain
   npx hardhat run scripts/deploy.js --network ganache
   cd ..
   ```
   Copy the **contract address** it prints into `.env` as `CONTRACT_ADDRESS=`.
7. **Prepare CouchDB and an admin account:**
   ```
   venv\Scripts\activate
   python manage.py init_couchdb
   python manage.py createsuperuser
   ```

## Run

```
run.bat
```
Open **http://127.0.0.1:8000**. The blockchain node (step 4) and CouchDB must be running.

## Useful commands

Run these in cmd after `venv\Scripts\activate`:

| Command | What it does |
|---|---|
| `python manage.py test registration.tests` | runs the test suite (no blockchain or CouchDB needed) |
| `python manage.py changepassword <username>` | sets a new password for an account |
| `python manage.py sync_explorer` | copies new blocks into the block explorer (also happens when the explorer page opens) |
| `python manage.py init_couchdb` | creates the CouchDB databases and views |
| `python manage.py check_blockchain_state` | checks the connection to the contract |

Use `registration.tests`, not `registration`: the plain label breaks Django's test discovery for this app.

> The Hardhat node starts a **new, empty blockchain** every time it starts. After restarting it, redo step 6 (deploy, then update `CONTRACT_ADDRESS`). Parcels must then be registered again on the new contract.

## Troubleshooting

- **`did not find executable at ...python.exe`**: the `venv` was made on another computer. Delete the `venv` folder and run `setup.bat` again.
- **`detected dubious ownership in repository`** (git or GitHub Desktop): the folder was created by another Windows user. Run once: `git config --global --add safe.directory <full path of the folder>`
- **YouTube videos show "Error 153"**: `settings.py` must contain `SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"` (already included).
- **Connection refused 7545**: the blockchain node (step 4) isn't running.
- **"No code at contract address"**: the node was restarted; redo step 6.
- **Connection refused 5984**: CouchDB isn't running, or the password in `.env` is wrong.
- **`TesseractNotFoundError`**: install Tesseract OCR (see the table above). The app looks for it in `C:\Program Files\Tesseract-OCR\`.

## Security

`.env`, `blockchain\.env`, the database (`db.sqlite3` and any copies), `media/`, `identity_proofs/` and the folders with uploaded documents are **never** uploaded to GitHub (see `.gitignore`). The Hardhat and Ganache keys in the code are public test keys. Never put a real wallet key in this project.
