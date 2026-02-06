from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import logging
from app.services.persona_seed import get_persona_starters

from app.database import get_db
from app.schemas.persona import Persona
from app.models import PersonaResponse, PersonaListResponse, PersonaCreate, PersonaUpdate
from app.auth import require_auth

logger = logging.getLogger(__name__)
router = APIRouter(dependencies=[Depends(require_auth)])


def _parse_persona_starters() -> List[dict]:
    return get_persona_starters()


@router.get("", response_model=PersonaListResponse)
async def list_personas(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all personas."""
    logger.info(f"Listing personas: skip={skip}, limit={limit}")
    personas = db.query(Persona).order_by(Persona.created_at.desc()).offset(skip).limit(limit).all()
    total = db.query(Persona).count()
    logger.info(f"Found {total} personas")
    
    return PersonaListResponse(personas=personas, total=total)


@router.post("", response_model=PersonaResponse)
async def create_persona(
    persona_data: PersonaCreate,
    db: Session = Depends(get_db)
):
    """Create a new persona."""
    logger.info(f"Creating persona: name='{persona_data.name}'")
    persona = Persona(
        name=persona_data.name,
        prompt_text=persona_data.prompt_text
    )
    
    db.add(persona)
    db.commit()
    db.refresh(persona)
    logger.info(f"Created persona id={persona.id}")
    
    return persona


@router.post("/seed")
async def seed_personas(db: Session = Depends(get_db)):
    """Seed starter personas from persona_starters.md (skips existing names)."""
    starters = _parse_persona_starters()

    if not starters:
        raise HTTPException(status_code=500, detail="No personas found in seed list")

    created = 0
    skipped = 0
    try:
        for persona_data in starters:
            exists = db.query(Persona).filter(Persona.name == persona_data["name"]).first()
            if exists:
                skipped += 1
                continue
            db.add(Persona(name=persona_data["name"], prompt_text=persona_data["prompt_text"]))
            created += 1

        db.commit()
        return {"created": created, "skipped": skipped, "total": len(starters)}
    except Exception as exc:
        logger.error(f"Seed personas failed: {exc}")
        raise HTTPException(status_code=500, detail=f"Seed personas failed: {exc}")


@router.get("/seed/status")
async def seed_status(db: Session = Depends(get_db)):
    """Return how many starter personas are missing."""
    starters = _parse_persona_starters()

    existing = {p.name for p in db.query(Persona).all()}
    missing = [p for p in starters if p["name"] not in existing]
    return {"missing": len(missing), "total": len(starters)}


@router.get("/{persona_id}", response_model=PersonaResponse)
async def get_persona(persona_id: int, db: Session = Depends(get_db)):
    """Get a specific persona by ID."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()
    
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    
    return persona


@router.put("/{persona_id}", response_model=PersonaResponse)
async def update_persona(
    persona_id: int,
    persona_data: PersonaUpdate,
    db: Session = Depends(get_db)
):
    """Update an existing persona."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()
    
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    
    # Update fields if provided
    if persona_data.name is not None:
        persona.name = persona_data.name
    
    if persona_data.prompt_text is not None:
        persona.prompt_text = persona_data.prompt_text
    
    db.commit()
    db.refresh(persona)
    
    return persona


@router.delete("/{persona_id}")
async def delete_persona(persona_id: int, db: Session = Depends(get_db)):
    """Delete a persona."""
    logger.info(f"Deleting persona: id={persona_id}")
    persona = db.query(Persona).filter(Persona.id == persona_id).first()
    
    if not persona:
        logger.warning(f"Persona not found: id={persona_id}")
        raise HTTPException(status_code=404, detail="Persona not found")
    
    db.delete(persona)
    db.commit()
    logger.info(f"Deleted persona: id={persona_id}")
    
    return {"message": "Persona deleted successfully"}
