#!/usr/bin/env python3
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

from app.database import SessionLocal, init_db  # noqa: E402
from app.schemas.persona import Persona  # noqa: E402
from app.services.persona_seed import get_persona_starters  # noqa: E402


def main() -> None:
    init_db()
    personas = get_persona_starters()
    if not personas:
        raise SystemExit("No personas found in seed list")

    db = SessionLocal()
    try:
        created = 0
        for persona in personas:
            existing = db.query(Persona).filter(Persona.name == persona["name"]).first()
            if existing:
                continue
            db.add(Persona(name=persona["name"], prompt_text=persona["prompt_text"]))
            created += 1
        db.commit()
    finally:
        db.close()

    print(f"Seeded {created} personas.")


if __name__ == "__main__":
    main()
