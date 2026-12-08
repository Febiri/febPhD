import sys
from pathlib import Path
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from datetime import datetime
from typing import Generator
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, Float, LargeBinary, text, event
from sqlalchemy.orm import declarative_base, sessionmaker, Session, deferred

try:
    from backend.config import DATABASE_URL, IS_SERVERLESS, BASE_DIR, IS_PERSISTENT, STORAGE_MODE
except ImportError:
    from config import DATABASE_URL, IS_SERVERLESS, BASE_DIR, IS_PERSISTENT, STORAGE_MODE

import logging

logger = logging.getLogger("database")

# Runtime storage truth, refined once the engine is actually created. Exposed
# via the API so the UI can warn users when papers will not survive a restart.
STORAGE_INFO = {
    "mode": STORAGE_MODE,
    "durable": bool(IS_PERSISTENT),
    "path": None,
    "reason": "",
}


def _create_safe_engine(url: str):
    import os
    import tempfile
    from sqlalchemy.pool import StaticPool

    def _normalize_db_url(raw: str) -> str:
        if not raw:
            return raw
        clean = raw.strip().strip("'").strip('"')
        if clean.startswith("postgres://"):
            clean = "postgresql://" + clean[len("postgres://"):]
        return clean

    def _is_engine_writable(eng) -> bool:
        if eng.url.drivername.startswith("sqlite"):
            db_path = eng.url.database
            if not db_path or db_path == ":memory:":
                return True
            p = Path(db_path)
            try:
                if p.exists():
                    return os.access(p, os.W_OK)
                else:
                    return os.access(p.parent if p.parent.exists() else Path("."), os.W_OK)
            except Exception:
                return False
        else:
            try:
                with eng.connect() as conn:
                    conn.execute(text("SELECT 1"))
                return True
            except Exception as e:
                logger.warning(f"Engine {eng.url} connection check failed: {e}")
                return False

    def _configure_sqlite_pragmas(eng):
        @event.listens_for(eng, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute("PRAGMA journal_mode = WAL")
                cursor.execute("PRAGMA synchronous = NORMAL")
                cursor.execute("PRAGMA busy_timeout = 30000")
            except Exception:
                pass
            finally:
                cursor.close()

    def _is_temp_path(path: str) -> bool:
        """True when a SQLite file lives under a throwaway temp directory."""
        try:
            rp = str(Path(path).resolve()).lower()
        except Exception:
            return False
        roots = []
        try:
            roots.append(str(Path(tempfile.gettempdir()).resolve()).lower())
        except Exception:
            pass
        try:
            roots.append(str(Path("/tmp").resolve()).lower())
        except Exception:
            pass
        return any(rp.startswith(root) for root in roots if root)

    norm_url = _normalize_db_url(url)

    # Attempt 1: PostgreSQL / Supabase (the only durable option on serverless).
    if norm_url.startswith(("postgres://", "postgresql://")):
        candidates = [norm_url]
        if norm_url.startswith("postgresql://"):
            candidates.append(norm_url.replace("postgresql://", "postgresql+pg8000://", 1))
        elif "postgresql+psycopg2://" in norm_url:
            candidates.append(norm_url.replace("postgresql+psycopg2://", "postgresql+pg8000://", 1))
        for cand in candidates:
            try:
                eng = create_engine(
                    cand,
                    pool_pre_ping=True,
                    pool_recycle=300,
                    pool_size=10,
                    max_overflow=20,
                )
                if _is_engine_writable(eng):
                    STORAGE_INFO.update(
                        mode="postgres",
                        durable=True,
                        path=eng.url.host,
                        reason="Persistent PostgreSQL / Supabase database",
                    )
                    logger.info(f"Using durable PostgreSQL database at {eng.url.host}")
                    return eng
            except Exception as e:
                logger.warning(f"PostgreSQL candidate failed: {e}")
        logger.error(
            "Configured cloud database is unreachable. Refusing to silently "
            "pretend writes are durable — falling back to local ephemeral storage."
        )

    # Attempt 2: Configured SQLite (canonical local file or configured path).
    if norm_url.startswith("sqlite") and ":memory:" not in norm_url:
        try:
            eng = create_engine(
                norm_url,
                connect_args={"check_same_thread": False, "timeout": 30.0},
            )
            _configure_sqlite_pragmas(eng)
            if _is_engine_writable(eng):
                db_path = eng.url.database
                durable = bool(db_path) and bool(IS_PERSISTENT) and not IS_SERVERLESS and not _is_temp_path(db_path)
                STORAGE_INFO.update(
                    mode="local-sqlite" if durable else "ephemeral-sqlite",
                    durable=durable,
                    path=str(db_path),
                    reason="Persistent local SQLite file" if durable else "Ephemeral SQLite — lost on restart",
                )
                logger.info(f"Using SQLite database at {db_path} (durable={durable})")
                return eng
        except Exception as e:
            logger.warning(f"Failed to initialize database at {norm_url}: {e}")

    # Attempt 3: Process-unique writable temp DB. We NEVER reuse a stale shared
    # temp file (that caused split-brain data loss); each process gets its own.
    try:
        tmp_dir = Path("/tmp") if (os.name != "nt" or Path("/tmp").exists()) else Path(tempfile.gettempdir())
        fd, tmp_name = tempfile.mkstemp(prefix="zotero_audio_", suffix=".db", dir=str(tmp_dir))
        os.close(fd)
        tmp_db_file = Path(tmp_name)
        base_db = BASE_DIR / "zotero_audio.db"
        if base_db.exists():
            try:
                import shutil
                shutil.copyfile(base_db, tmp_db_file)
            except Exception:
                pass
        tmp_url = f"sqlite:///{tmp_db_file.as_posix()}"
        eng = create_engine(tmp_url, connect_args={"check_same_thread": False, "timeout": 30.0})
        _configure_sqlite_pragmas(eng)
        if _is_engine_writable(eng):
            STORAGE_INFO.update(
                mode="ephemeral-sqlite",
                durable=False,
                path=str(tmp_db_file),
                reason="Temporary fallback database — lost on restart",
            )
            logger.warning(
                f"Using EPHEMERAL temporary SQLite database at {tmp_url}. "
                "Synced papers will NOT survive a restart."
            )
            return eng
    except Exception as e:
        logger.warning(f"Temporary database fallback failed: {e}")

    # Attempt 4: Last-resort in-memory (never durable).
    logger.error("Falling back to IN-MEMORY SQLite. All data is lost when the process exits.")
    STORAGE_INFO.update(mode="memory", durable=False, path=":memory:", reason="In-memory database — lost on restart")
    return create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False, "timeout": 30.0},
        poolclass=StaticPool,
    )


engine = _create_safe_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Paper(Base):
    __tablename__ = "papers"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    zotero_item_key = Column(String(64), unique=True, index=True, nullable=True)
    title = Column(String(512), nullable=False, index=True)
    authors = Column(String(512), default="")
    abstract = Column(Text, default="")
    publication_year = Column(String(32), default="")
    journal = Column(String(256), default="")
    
    # File & Path attributes
    pdf_path = Column(String(512), nullable=True)
    has_pdf = Column(Boolean, default=False)
    
    # AI Summary attributes
    summary_text = Column(Text, nullable=True)
    summary_problem = Column(Text, nullable=True)
    summary_methodology = Column(Text, nullable=True)
    summary_results = Column(Text, nullable=True)
    summary_limitations = Column(Text, nullable=True)

    # Full Paper Reading attributes
    full_text = Column(Text, nullable=True)
    
    # Audio attributes
    audio_mode = Column(String(32), default="summary")  # "summary" or "full_paper"
    audio_path = Column(String(512), nullable=True)
    audio_duration = Column(Float, default=0.0)
    summary_audio_path = Column(String(512), nullable=True)
    summary_audio_duration = Column(Float, default=0.0)
    full_audio_path = Column(String(512), nullable=True)
    full_audio_duration = Column(Float, default=0.0)
    summary_audio_blob = deferred(Column(LargeBinary, nullable=True))
    full_audio_blob = deferred(Column(LargeBinary, nullable=True))
    voice_used = Column(String(64), default="en-US-ChristopherNeural")
    
    # Processing status: "Pending", "Processing", "Ready", "Failed"
    status = Column(String(32), default="Pending", index=True)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self, include_full_text: bool = True):
        # Resolve active audio path and duration
        active_audio_path = self.audio_path
        active_audio_duration = self.audio_duration or 0.0
        
        # If active audio path is not set but one of the specific paths exists, fallback gracefully
        if not active_audio_path:
            if self.audio_mode == "full_paper" and self.full_audio_path:
                active_audio_path = self.full_audio_path
                active_audio_duration = self.full_audio_duration or 0.0
            elif self.summary_audio_path:
                active_audio_path = self.summary_audio_path
                active_audio_duration = self.summary_audio_duration or 0.0

        d = {
            "id": self.id,
            "zotero_item_key": self.zotero_item_key,
            "title": self.title,
            "authors": self.authors,
            "abstract": self.abstract,
            "publication_year": self.publication_year,
            "journal": self.journal,
            "pdf_path": self.pdf_path,
            "has_pdf": self.has_pdf,
            "has_full_text": bool(self.full_text and self.full_text.strip()),
            "summary_text": self.summary_text,
            "summary_problem": self.summary_problem,
            "summary_methodology": self.summary_methodology,
            "summary_results": self.summary_results,
            "summary_limitations": self.summary_limitations,
            "full_text": self.full_text if include_full_text else None,
            "audio_mode": self.audio_mode or "summary",
            "audio_path": active_audio_path,
            "audio_duration": active_audio_duration,
            "summary_audio_path": self.summary_audio_path or (self.audio_path if self.audio_mode == "summary" else None),
            "summary_audio_duration": self.summary_audio_duration or (self.audio_duration if self.audio_mode == "summary" else 0.0),
            "full_audio_path": self.full_audio_path or (self.audio_path if self.audio_mode == "full_paper" else None),
            "full_audio_duration": self.full_audio_duration or (self.audio_duration if self.audio_mode == "full_paper" else 0.0),
            "has_summary_audio": bool(self.summary_audio_path or (self.audio_path and self.audio_mode == "summary")),
            "has_full_audio": bool(self.full_audio_path or (self.audio_path and self.audio_mode == "full_paper")),
            "voice_used": self.voice_used,
            "status": self.status,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        return d


def init_db():
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as e:
        logger.warning(f"Warning: could not execute create_all on database: {e}")
        return

    # Automatically migrate columns if missing (SQLite or PostgreSQL)
    try:
        dialect_name = getattr(engine.dialect, "name", "sqlite")
        if dialect_name == "sqlite":
            with engine.connect() as conn:
                cursor = conn.connection.cursor()
                cursor.execute("PRAGMA table_info(papers)")
                existing_cols = [row[1] for row in cursor.fetchall()]
                new_cols = [
                    ("full_text", "TEXT"),
                    ("audio_mode", "VARCHAR(32) DEFAULT 'summary'"),
                    ("summary_audio_path", "VARCHAR(512)"),
                    ("summary_audio_duration", "FLOAT DEFAULT 0.0"),
                    ("full_audio_path", "VARCHAR(512)"),
                    ("full_audio_duration", "FLOAT DEFAULT 0.0"),
                    ("summary_audio_blob", "BLOB"),
                    ("full_audio_blob", "BLOB"),
                ]
                for col_name, col_def in new_cols:
                    if col_name not in existing_cols:
                        cursor.execute(f"ALTER TABLE papers ADD COLUMN {col_name} {col_def}")
                conn.connection.commit()
        elif dialect_name == "postgresql":
            with engine.begin() as conn:
                pg_cols = [
                    ("full_text", "TEXT"),
                    ("audio_mode", "VARCHAR(32) DEFAULT 'summary'"),
                    ("summary_audio_path", "VARCHAR(512)"),
                    ("summary_audio_duration", "FLOAT DEFAULT 0.0"),
                    ("full_audio_path", "VARCHAR(512)"),
                    ("full_audio_duration", "FLOAT DEFAULT 0.0"),
                    ("summary_audio_blob", "BYTEA"),
                    ("full_audio_blob", "BYTEA"),
                ]
                for col_name, col_def in pg_cols:
                    conn.execute(text(f"ALTER TABLE papers ADD COLUMN IF NOT EXISTS {col_name} {col_def}"))
    except Exception as e:
        logger.warning(f"Database migration check notice: {e}")

    # Backfill: If existing papers have audio files on local disk but blobs are not yet populated,
    # read the audio files and cache them into the database so they are permanently preserved.
    try:
        from backend.config import AUDIO_DIR, STATIC_DIR
        search_dirs = [AUDIO_DIR, STATIC_DIR / "audio"]
        db = SessionLocal()
        try:
            # Query only papers where at least one audio blob is missing
            papers_to_backfill = db.query(Paper).filter(
                (Paper.summary_audio_blob.is_(None)) | (Paper.full_audio_blob.is_(None))
            ).all()
            updated_count = 0
            for paper in papers_to_backfill:
                # Check summary audio
                if paper.summary_audio_blob is None:
                    candidate = None
                    if paper.summary_audio_path:
                        fname = Path(paper.summary_audio_path).name
                        for sdir in search_dirs:
                            p = sdir / fname
                            if p.exists() and p.stat().st_size > 0:
                                candidate = p
                                break
                    if not candidate:
                        # Glob search for summary mp3
                        for sdir in search_dirs:
                            if sdir.exists():
                                matches = [f for f in sdir.glob(f"paper_{paper.id}_*.mp3") if "_full_" not in f.name]
                                if matches and matches[0].stat().st_size > 0:
                                    candidate = matches[0]
                                    paper.summary_audio_path = f"/api/audio/{candidate.name}"
                                    break
                    if candidate:
                        paper.summary_audio_blob = candidate.read_bytes()
                        updated_count += 1

                # Check full audio (store in DB if under 25MB threshold)
                if paper.full_audio_blob is None:
                    candidate = None
                    if paper.full_audio_path:
                        fname = Path(paper.full_audio_path).name
                        for sdir in search_dirs:
                            p = sdir / fname
                            if p.exists() and p.stat().st_size > 0:
                                candidate = p
                                break
                    if not candidate:
                        # Glob search for full mp3
                        for sdir in search_dirs:
                            if sdir.exists():
                                matches = [f for f in sdir.glob(f"paper_{paper.id}_full_*.mp3")]
                                if matches and matches[0].stat().st_size > 0:
                                    candidate = matches[0]
                                    paper.full_audio_path = f"/api/audio/{candidate.name}"
                                    break
                    if candidate and candidate.stat().st_size < 25 * 1024 * 1024:
                        paper.full_audio_blob = candidate.read_bytes()
                        updated_count += 1

            if updated_count > 0:
                db.commit()
                logger.info(f"Backfilled {updated_count} existing audio tracks into database blobs for persistent storage.")
        finally:
            db.close()
    except Exception as e:
        logger.warning(f"Audio blob backfill notice: {e}")

    # Auto-seed initial research library if database is empty (critical for ephemeral serverless / Vercel instances)
    try:
        db = SessionLocal()
        try:
            if db.query(Paper).count() == 0:
                seed_file = _ROOT / "data" / "seed_papers.json"
                if seed_file.exists():
                    import json
                    seed_papers = json.loads(seed_file.read_text(encoding="utf-8"))
                    for sp in seed_papers:
                        paper = Paper(
                            zotero_item_key=sp.get("zotero_item_key"),
                            title=sp.get("title") or "Untitled Document",
                            authors=sp.get("authors") or "",
                            abstract=sp.get("abstract") or "",
                            publication_year=sp.get("publication_year") or "",
                            journal=sp.get("journal") or "",
                            pdf_path=sp.get("pdf_path"),
                            has_pdf=sp.get("has_pdf", False),
                            summary_text=sp.get("summary_text"),
                            summary_problem=sp.get("summary_problem"),
                            summary_methodology=sp.get("summary_methodology"),
                            summary_results=sp.get("summary_results"),
                            summary_limitations=sp.get("summary_limitations"),
                            full_text=sp.get("full_text"),
                            audio_mode=sp.get("audio_mode") or "summary",
                            audio_path=sp.get("audio_path"),
                            audio_duration=sp.get("audio_duration", 0.0),
                            summary_audio_path=sp.get("summary_audio_path"),
                            summary_audio_duration=sp.get("summary_audio_duration", 0.0),
                            full_audio_path=sp.get("full_audio_path"),
                            full_audio_duration=sp.get("full_audio_duration", 0.0),
                            voice_used=sp.get("voice_used") or "en-NG-AbeoNeural",
                            status=sp.get("status") or "Ready"
                        )
                        db.add(paper)
                    db.commit()
                    logger.info(f"Auto-seeded {len(seed_papers)} papers into clean database.")
        finally:
            db.close()
    except Exception as seed_err:
        logger.warning(f"Auto-seed check notice: {seed_err}")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

