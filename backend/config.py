import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root or backend directory if present
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_DIR = BASE_DIR / "frontend"
STATIC_DIR = BASE_DIR / "static"

# Robust detection of serverless / read-only environment
IS_SERVERLESS = (
    bool(os.getenv("VERCEL"))
    or bool(os.getenv("VERCEL_ENV"))
    or bool(os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
    or bool(os.getenv("LAMBDA_TASK_ROOT"))
)

# Test if local base directory is writable
def _check_writable(dir_path: Path) -> bool:
    try:
        test_file = dir_path / ".test_write_perm"
        test_file.touch()
        test_file.unlink()
        return True
    except Exception:
        return False

is_writable = _check_writable(BASE_DIR)

import tempfile

def normalize_database_url(url: str) -> str:
    """Normalizes Postgres/Supabase URLs for SQLAlchemy compatibility."""
    if not url:
        return ""
    clean = url.strip().strip("'").strip('"')
    if clean.startswith("postgres://"):
        clean = "postgresql://" + clean[len("postgres://"):]
    return clean

# Check Supabase / PostgreSQL environment variables
raw_remote_db = (
    os.getenv("SUPABASE_DB_URL", "").strip()
    or os.getenv("POSTGRES_URL", "").strip()
    or os.getenv("POSTGRES_PRISMA_URL", "").strip()
    or os.getenv("POSTGRES_URL_NON_POOLING", "").strip()
    or os.getenv("DATABASE_URL", "").strip()
)

# A real, durable cloud database (Supabase / PostgreSQL) survives restarts.
REMOTE_DB_URL = (
    normalize_database_url(raw_remote_db)
    if raw_remote_db.startswith(("postgres://", "postgresql://"))
    else ""
)

# Storage durability is a first-class concept. Papers written to an ephemeral
# filesystem (serverless /tmp or a read-only container) are LOST when the
# process restarts. STORAGE_MODE / IS_PERSISTENT let the API and UI warn the
# user instead of silently dropping their synced Zotero papers.
STORAGE_MODE = "unknown"
IS_PERSISTENT = False
DATABASE_FILE = None

if IS_SERVERLESS or not is_writable:
    # On serverless (Vercel, AWS Lambda) or read-only containers, only /tmp
    # (or the system temp dir) is writable, and it is WIPED between restarts.
    TMP_DIR = Path("/tmp") if (os.name != "nt" or Path("/tmp").exists()) else Path(tempfile.gettempdir())
    AUDIO_DIR = TMP_DIR / "audio"
    PDFS_DIR = TMP_DIR / "pdfs"
    default_db_file = TMP_DIR / "zotero_audio.db"

    if REMOTE_DB_URL:
        # Durable cloud database configured -> papers persist across restarts.
        DATABASE_URL = REMOTE_DB_URL
        STORAGE_MODE = "postgres"
        IS_PERSISTENT = True
    else:
        # No durable DB configured: seed an ephemeral copy once so the demo
        # library still loads, but flag the storage as non-durable.
        initial_db = BASE_DIR / "zotero_audio.db"
        if initial_db.exists() and not default_db_file.exists():
            try:
                import shutil
                # copyfile copies contents without copying read-only permission bits
                shutil.copyfile(initial_db, default_db_file)
                try:
                    os.chmod(default_db_file, 0o666)
                except Exception:
                    pass
            except Exception:
                pass
        DATABASE_URL = f"sqlite:///{default_db_file.as_posix()}"
        STORAGE_MODE = "ephemeral-sqlite"
        IS_PERSISTENT = False
        DATABASE_FILE = str(default_db_file)
else:
    AUDIO_DIR = STATIC_DIR / "audio"
    PDFS_DIR = STATIC_DIR / "pdfs"
    if REMOTE_DB_URL:
        DATABASE_URL = REMOTE_DB_URL
        STORAGE_MODE = "postgres"
        IS_PERSISTENT = True
    else:
        sqlite_env = os.getenv("DATABASE_URL", "").strip()
        if sqlite_env.startswith("sqlite:///") and not sqlite_env.startswith("sqlite:///./"):
            DATABASE_URL = sqlite_env
        else:
            # Canonical, durable local file at the project root.
            DATABASE_URL = f"sqlite:///{BASE_DIR / 'zotero_audio.db'}"
        STORAGE_MODE = "local-sqlite"
        IS_PERSISTENT = True
        DATABASE_FILE = str(BASE_DIR / "zotero_audio.db")

# Ensure directories exist safely without raising uncaught exceptions
try:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    PDFS_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    pass

# Gemini API Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Zotero API Configuration
ZOTERO_LIBRARY_ID = os.getenv("ZOTERO_LIBRARY_ID", "")
ZOTERO_API_KEY = os.getenv("ZOTERO_API_KEY", "")
ZOTERO_LIBRARY_TYPE = os.getenv("ZOTERO_LIBRARY_TYPE", "user")

# Text-to-Speech Configuration (edge-tts voices)
DEFAULT_TTS_VOICE = os.getenv("DEFAULT_TTS_VOICE", "en-NG-AbeoNeural")

# GitHub Personal Access Token (PAT) for Autonomous Digital Twin Execution
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
GITHUB_USERNAME = os.getenv("GITHUB_USERNAME", "Febiri").strip()

AVAILABLE_VOICES = [
    {"id": "en-NG-AbeoNeural", "name": "🇬🇭 Abeo (West Africa / Ghana - Male, Expressive & Natural)", "gender": "Male", "region": "Africa"},
    {"id": "en-NG-EzinneNeural", "name": "🇬🇭 Ezinne (West Africa / Ghana - Female, Melodic & Clear)", "gender": "Female", "region": "Africa"},
    {"id": "en-KE-ChilembaNeural", "name": "🇰🇪 Chilemba (East Africa / Kenya - Male, Scholarly)", "gender": "Male", "region": "Africa"},
    {"id": "en-KE-AsiliaNeural", "name": "🇰🇪 Asilia (East Africa / Kenya - Female, Articulate)", "gender": "Female", "region": "Africa"},
    {"id": "en-ZA-LukeNeural", "name": "🇿🇦 Luke (South Africa - Male, Crisp & Modern)", "gender": "Male", "region": "Africa"},
    {"id": "en-ZA-LeahNeural", "name": "🇿🇦 Leah (South Africa - Female, Warm)", "gender": "Female", "region": "Africa"},
    {"id": "en-TZ-ElimuNeural", "name": "🇹🇿 Elimu (Tanzania - Male, Calm & Clear)", "gender": "Male", "region": "Africa"},
    {"id": "en-US-ChristopherNeural", "name": "🇺🇸 Christopher (US - Authoritative, Mentor)", "gender": "Male", "region": "US"},
    {"id": "en-US-JennyNeural", "name": "🇺🇸 Jenny (US - Warm, Engaging)", "gender": "Female", "region": "US"},
    {"id": "en-US-GuyNeural", "name": "🇺🇸 Guy (US - Natural, Conversational)", "gender": "Male", "region": "US"},
    {"id": "en-US-AriaNeural", "name": "🇺🇸 Aria (US - Professional, Clear)", "gender": "Female", "region": "US"},
    {"id": "en-GB-RyanNeural", "name": "🇬🇧 Ryan (UK - Academic, Articulate)", "gender": "Male", "region": "UK"},
    {"id": "en-GB-SoniaNeural", "name": "🇬🇧 Sonia (UK - Formal, Scholarly)", "gender": "Female", "region": "UK"},
    {"id": "en-AU-WilliamNeural", "name": "🇦🇺 William (Australia - Relaxed, Direct)", "gender": "Male", "region": "AU"},
    {"id": "en-IN-PrabhatNeural", "name": "🇮🇳 Prabhat (India - Professional, Articulate)", "gender": "Male", "region": "India"},
    {"id": "en-IN-NeerjaNeural", "name": "🇮🇳 Neerja (India - Melodic, Clear)", "gender": "Female", "region": "India"},
    {"id": "en-CA-LiamNeural", "name": "🇨🇦 Liam (Canada - Calm & Modern)", "gender": "Male", "region": "Canada"},
    {"id": "en-IE-ConnorNeural", "name": "🇮🇪 Connor (Ireland - Scholarly & Warm)", "gender": "Male", "region": "Ireland"},
]

