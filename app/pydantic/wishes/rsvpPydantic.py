from typing import Optional

from pydantic import BaseModel


class RSVPGuestCreate(BaseModel):
    full_name: Optional[str] = None
    whatsapp_number: Optional[str] = None
    address_company: Optional[str] = None
    response: Optional[str] = None
