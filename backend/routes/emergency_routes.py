from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import auth
import models
import schemas
from database import get_db
from services.notifications import send_message

router = APIRouter(prefix="/api", tags=["emergency"])


def contact_out(c):
    return {"id": c.id, "name": c.name, "mobile": c.mobile, "relationship": c.relationship_type}


@router.get("/emergency-contacts")
def list_contacts(user=Depends(auth.current_user)):
    return [contact_out(c) for c in user.contacts]


@router.post("/emergency-contacts", status_code=201)
def add_contact(data: schemas.ContactIn, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    c = models.EmergencyContact(user_id=user.id, name=data.name, mobile=data.mobile, relationship_type=data.relationship)
    db.add(c)
    db.commit()
    return contact_out(c)


@router.delete("/emergency-contacts/{contact_id}", status_code=204)
def delete_contact(contact_id: int, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    c = db.get(models.EmergencyContact, contact_id)
    if not c or c.user_id != user.id:
        raise HTTPException(404, "Contact not found")
    db.delete(c)
    db.commit()


@router.post("/sos/trigger")
def trigger_sos(data: schemas.SOSIn, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    """Sends an emergency SMS to the guardian and all emergency contacts.
    Refuses unless the app sends confirm=true (the user must confirm first)."""
    if not data.confirm:
        raise HTTPException(400, "SOS must be confirmed by the user")
    p = user.patient
    text = f"EMERGENCY! {p.full_name} pressed SOS in SmartMed and needs help. Please call {p.mobile} immediately."
    numbers = ([user.guardian.mobile] if user.guardian else []) + [c.mobile for c in user.contacts]
    sent = [schemas.notification_out(send_message(db, user.id, n, "sms", text)) for n in dict.fromkeys(numbers)]
    return {"alerted": len(sent), "notifications": sent}
