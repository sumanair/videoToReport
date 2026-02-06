from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import get_settings

settings = get_settings()

engine_kwargs = {}
if settings.database_url.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_recycle"] = 300

engine = create_engine(
    settings.database_url,
    **engine_kwargs
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from app.schemas import video, persona  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _ensure_video_metadata_columns()


def _ensure_video_metadata_columns():
    """Add metadata columns if they don't exist (SQLite only)."""
    if not settings.database_url.startswith("sqlite"):
        return

    with engine.connect() as conn:
        columns = conn.execute(text("PRAGMA table_info(videos)")).fetchall()
        existing = {col[1] for col in columns}

        if "transcription_timestamps" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN transcription_timestamps TEXT"))
        if "transcription_speaker_labels" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN transcription_speaker_labels TEXT"))
        if "key_moments" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN key_moments TEXT"))
        if "transition_moments" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN transition_moments TEXT"))
        if "report_markdown" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN report_markdown TEXT"))
        if "report_html" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN report_html TEXT"))
        if "report_storage_url" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN report_storage_url TEXT"))
        if "report_density" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN report_density TEXT"))
        if "report_source" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN report_source TEXT"))
        if "report_saved_at" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN report_saved_at DATETIME"))
        if "processing_started_at" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN processing_started_at DATETIME"))
        if "processing_completed_at" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN processing_completed_at DATETIME"))
        if "processing_duration_seconds" not in existing:
            conn.execute(text("ALTER TABLE videos ADD COLUMN processing_duration_seconds FLOAT"))
        conn.commit()
