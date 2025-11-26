from pydantic import BaseModel


class TicketCloseResponse(BaseModel):
    status: str
    message: str
