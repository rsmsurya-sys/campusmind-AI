"""Support Ticket API endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database.db import create_ticket, get_ticket, list_tickets, update_ticket
from app.models import TicketCreateRequest, TicketResponse, TicketStatus, TicketUpdateRequest
from app.security import verify_admin_key

router = APIRouter(tags=["Tickets"])


@router.post("/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_support_ticket(payload: TicketCreateRequest) -> TicketResponse:
    """Create a new support ticket when the chatbot cannot answer a student question."""
    if "@" not in payload.student_email or "." not in payload.student_email.split("@")[-1]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a valid email address.",
        )

    row = create_ticket(
        student_name=payload.student_name,
        student_email=payload.student_email,
        department=payload.department,
        category=payload.category,
        language=payload.language,
        question=payload.question,
        chatbot_note=payload.chatbot_note,
    )
    return TicketResponse(**row)


@router.get("/tickets", response_model=List[TicketResponse])
def get_all_tickets(
    ticket_status: Optional[TicketStatus] = Query(default=None, alias="status"),
    category: Optional[str] = Query(default=None),
    _admin: str = Depends(verify_admin_key),
) -> List[TicketResponse]:
    """Admin-only endpoint to list all support tickets with optional filtering."""
    rows = list_tickets(status=ticket_status, category=category)
    return [TicketResponse(**r) for r in rows]


@router.get("/tickets/{ticket_id}", response_model=TicketResponse)
def get_ticket_by_id(ticket_id: str) -> TicketResponse:
    """Student-friendly lookup to check a ticket's status using its unique Ticket ID."""
    row = get_ticket(ticket_id)
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No support ticket found with ID '{ticket_id.upper()}'.",
        )
    return TicketResponse(**row)


@router.patch("/tickets/{ticket_id}", response_model=TicketResponse)
def update_ticket_status(
    ticket_id: str,
    payload: TicketUpdateRequest,
    _admin: str = Depends(verify_admin_key),
) -> TicketResponse:
    """Admin-only endpoint to update ticket status and add a staff response."""
    row = update_ticket(
        ticket_id=ticket_id,
        status=payload.status,
        admin_response=payload.admin_response,
    )
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No support ticket found with ID '{ticket_id.upper()}'.",
        )
    return TicketResponse(**row)
