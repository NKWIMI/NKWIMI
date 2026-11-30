# settings.py
import os
from pathlib import Path
import couchdb
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('SECRET_KEY')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'

ALLOWED_HOSTS = [h.strip() for h in os.getenv('ALLOWED_HOSTS', '127.0.0.1,localhost').split(',') if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',') if o.strip()]
# Render sets this to the app's public host name (e.g. blockland.onrender.com).
RENDER_EXTERNAL_HOSTNAME = os.getenv('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
    CSRF_TRUSTED_ORIGINS.append(f'https://{RENDER_EXTERNAL_HOSTNAME}')
SITE_URL = os.getenv('SITE_URL', f'https://{RENDER_EXTERNAL_HOSTNAME}' if RENDER_EXTERNAL_HOSTNAME else '')

# Tesseract OCR: Windows install path, or whatever is on PATH elsewhere.
import shutil as _shutil
TESSERACT_CMD = os.getenv('TESSERACT_CMD') or (
    r'C:\Program Files\Tesseract-OCR\tesseract.exe' if os.name == 'nt' else (_shutil.which('tesseract') or ''))

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'registration',  # your registration app
    'django_extensions',
    'widget_tweaks',
    'django.contrib.humanize',
    'crispy_forms',
    'crispy_bootstrap5', 
    'channels',
    'ai',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # serves static files in production
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',  # picks each visitor's language
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'blockland.urls' 

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'registration.wsgi.application'

# Database: DATABASE_URL (e.g. Neon Postgres) when set, otherwise local SQLite.
if os.getenv('DATABASE_URL'):
    import dj_database_url
    DATABASES = {'default': dj_database_url.parse(os.environ['DATABASE_URL'], conn_max_age=600, ssl_require=True)}
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# CouchDB Configuration with authentication
# Set COUCHDB_ENABLED=False to run without CouchDB (e.g. the hosted site when no
# Cloudant account is available). Records are then kept only in the main
# database and on the blockchain; every CouchDB copy step is skipped.
COUCHDB_ENABLED = os.getenv('COUCHDB_ENABLED', 'True').strip().lower() in ('1', 'true', 'yes', 'on')
COUCHDB_URL = os.getenv('COUCHDB_URL', 'http://localhost:5984/').rstrip('/') + '/'  # local CouchDB or Cloudant
COUCHDB_USER = os.getenv('COUCHDB_USERNAME', 'admin')
COUCHDB_USERNAME = COUCHDB_USER
COUCHDB_PASSWORD = os.getenv('COUCHDB_PASSWORD', '')
COUCHDB_DB_NAME = 'land_registration'
COUCHDB_CONFIG = {
    'SERVER': COUCHDB_URL,
    'USERNAME': os.getenv('COUCHDB_USERNAME', 'admin'),
    'PASSWORD': os.getenv('COUCHDB_PASSWORD'),
    'DATABASE': 'land_registration',
}

# Same credentials in the shape registration/couchdb_client.py expects
# (used by init_couchdb and the CouchDB health/by-owner views).
COUCHDB = {
    'URL': COUCHDB_CONFIG['SERVER'],
    'USERNAME': COUCHDB_CONFIG['USERNAME'],
    'PASSWORD': COUCHDB_CONFIG['PASSWORD'],
    'DBS': {
        'parcels': 'parcels',
        'properties': 'properties',
        'transfers': 'transfers',
        'audit': 'audit',
        'blockchain': 'blockchain',
        'contacts': 'contacts',
    },
}

# Initialize CouchDB connection with proper authentication
COUCHDB_DB = None
if not COUCHDB_ENABLED:
    print("CouchDB is switched off (COUCHDB_ENABLED=False); records are not copied to CouchDB.")
else:
    try:
        # Create authenticated server connection
        couch_server = couchdb.Server(COUCHDB_CONFIG['SERVER'])
        couch_server.resource.credentials = (COUCHDB_CONFIG['USERNAME'], COUCHDB_CONFIG['PASSWORD'])

        # Test connection
        couch_server.version()

        # Try to access the database, create if it doesn't exist
        try:
            COUCHDB_DB = couch_server[COUCHDB_CONFIG['DATABASE']]
            print(f"✅ Connected to existing CouchDB database: {COUCHDB_CONFIG['DATABASE']}")
        except couchdb.ResourceNotFound:
            COUCHDB_DB = couch_server.create(COUCHDB_CONFIG['DATABASE'])
            print(f"✅ Created new CouchDB database: {COUCHDB_CONFIG['DATABASE']}")

        print(f"✅ Successfully connected to CouchDB with authentication")

    except couchdb.Unauthorized:
        print(f"❌ CouchDB authentication failed. Please check username and password.")
        COUCHDB_DB = None
    except couchdb.ServerError as e:
        print(f"❌ CouchDB server error: {e}")
        COUCHDB_DB = None
    except Exception as e:
        print(f"⚠️ Warning: Could not connect to CouchDB: {e}")
        COUCHDB_DB = None

# COUCHDB_DB is now available globally
# settings.py
# Blockchain network: 'local' (Hardhat/Ganache on this computer) or a public
# test network such as 'sepolia'. On public networks every user gets a fresh
# random wallet; the well-known local test keys are never used there.
BLOCKCHAIN_NETWORK = os.getenv('BLOCKCHAIN_NETWORK', 'local').lower()
BLOCKCHAIN_IS_LOCAL = BLOCKCHAIN_NETWORK == 'local'
BLOCKCHAIN_RPC_URL = (os.getenv('BLOCKCHAIN_RPC_URL') or os.getenv('GANACHE_URL') or 'http://127.0.0.1:7545').strip()
# ETH given to a new user wallet, and the balance below which it is topped up.
WALLET_FUND_AMOUNT_ETH = float(os.getenv('WALLET_FUND_AMOUNT_ETH', '1.0' if BLOCKCHAIN_IS_LOCAL else '0.005'))
WALLET_MIN_BALANCE_ETH = float(os.getenv('WALLET_MIN_BALANCE_ETH', '0.1' if BLOCKCHAIN_IS_LOCAL else '0.002'))
# Public networks: the block the contract was deployed in (the explorer scans from
# there for the contract's events), and how many blocks one scan covers.
EXPLORER_START_BLOCK = int(os.getenv('EXPLORER_START_BLOCK', '0'))
EXPLORER_MAX_BLOCK_RANGE = int(os.getenv('EXPLORER_MAX_BLOCK_RANGE', '2000'))

BLOCKCHAIN_CONFIG = {
    'GANACHE_URL': BLOCKCHAIN_RPC_URL,
    'CONTRACT_ADDRESS': os.getenv('CONTRACT_ADDRESS', ''),
    'ETHEREUM_PRIVATE_KEY': os.getenv('ETHEREUM_PRIVATE_KEY'),
    # Relative paths are resolved against the project folder, so the project
    # works wherever it is cloned.
    # Compiled artifact locally; the committed abi.json where artifacts don't exist (hosting).
    'CONTRACT_ABI_PATH': str(BASE_DIR / os.getenv(
        'CONTRACT_ABI_PATH',
        'blockchain/artifacts/contracts/LandRegistry.sol/LandRegistry.json'
        if (BASE_DIR / 'blockchain/artifacts/contracts/LandRegistry.sol/LandRegistry.json').exists()
        else 'abi.json')),
}

# AI Configuration
AI_CONFIG = {
    'DOCUMENT_VERIFICATION_ENABLED': True,
    'FRAUD_DETECTION_ENABLED': True,
    'MIN_CONFIDENCE_THRESHOLD': 0.7,
    'RISK_THRESHOLD': 50,
    'MODEL_PATH': os.path.join(BASE_DIR, 'ml_models'),
}


# IPFS Configuration
IPFS_CONFIG = {
    'API_URL': os.getenv('IPFS_API_URL', 'https://api.pinata.cloud'),
    'API_KEY': os.getenv('IPFS_API_KEY'),
    'API_SECRET': os.getenv('IPFS_API_SECRET'),
    'REQUIRE_IPFS': os.getenv('REQUIRE_IPFS', 'True').lower() == 'true',
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'en'
TIME_ZONE = 'UTC'
USE_I18N = True

from django.utils.translation import gettext_lazy as _
LANGUAGES = [
    ('en', _('English')),
    ('fr', _('French')),
    ('ko', _('Korean')),
    ('zh-hans', _('Simplified Chinese')),
    ('sw', _('Swahili')),
]
# Translation files: locale/<lang>/LC_MESSAGES/django.po (compiled to .mo)
LOCALE_PATHS = [BASE_DIR / 'locale']
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    # Compressed (gzip/brotli) copies served by WhiteNoise; no manifest, so a
    # missing file referenced from a third-party CSS file can't break the deploy.
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},
}

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
AUTH_USER_MODEL = 'registration.User'

# registration/settings.py
#ROOT_URLCONF = 'registration.urls'
WSGI_APPLICATION = 'registration.wsgi.application'
# Logging configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
}
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

# IPFS Configuration (optional - for file storage)
IPFS_API_KEY = os.environ.get('IPFS_API_KEY', '')
IPFS_API_SECRET = os.environ.get('IPFS_API_SECRET', '')
# settings.py
# Email settings
# For development only - emails will print to console
# settings.py
# Email settings for development (emails print to console)
if DEBUG:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
else:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    # Add your production email settings here when needed

# Default email settings
DEFAULT_FROM_EMAIL = 'noreply@blockland.com'
CONTACT_EMAIL = 'admin@blockland.com'

# Or use ADMINS as fallback
ADMINS = [
    ('Admin Name', 'admin@yourdomain.com'),
]
# Crispy Forms Configuration
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# Configure ASGI application
ASGI_APPLICATION = 'blockland.asgi.application'

# Channel layers: Redis when REDIS_URL is set, otherwise in-memory (no Redis needed).
if os.getenv('REDIS_URL'):
    CHANNEL_LAYERS = {'default': {'BACKEND': 'channels_redis.core.RedisChannelLayer',
                                  'CONFIG': {'hosts': [os.environ['REDIS_URL']]}}}
else:
    CHANNEL_LAYERS = {'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'}}

# Production hardening (anything not running with DEBUG=True)
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(os.getenv('SECURE_HSTS_SECONDS', '3600'))
    SECURE_CONTENT_TYPE_NOSNIFF = True
    if not SECRET_KEY:
        from django.core.exceptions import ImproperlyConfigured
        raise ImproperlyConfigured('SECRET_KEY must be set when DEBUG is False.')

SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
