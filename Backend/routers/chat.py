from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import uuid
import json  # Add this import
from datetime import datetime

from connection import get_db
from services import RAGService

router = APIRouter(
    prefix="/api",
    tags=["chat"]
)

class ChatRequest(BaseModel):
    case_id: str = Field(..., description="Case UUID")
    question_text: str = Field(..., min_length=1, description="User's question")

class Citation(BaseModel):
    citation_id: int
    chunk_id: str
    page_number: int
    text_snippet: str
    bounding_boxes: list
    similarity_score: float

class ChatResponse(BaseModel):
    message_id: str
    case_id: str
    question: str
    answer: str
    citations: list[Citation]
    created_at: datetime

@router.post("/chat", response_model=ChatResponse)
async def chat_with_document(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Chat with uploaded medical document using RAG
    
    Args:
        request: Contains case_id and question_text
        db: Database session
        
    Returns:
        Answer with citations for highlighting
    """
    try:
        # Validate case_id format
        try:
            case_uuid = uuid.UUID(request.case_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid case_id format")
        
        # Check if case exists
        case_check = await db.execute(
            text("SELECT case_id FROM case_info WHERE case_id = :case_id"),
            {'case_id': str(case_uuid)}
        )
        if not case_check.fetchone():
            raise HTTPException(status_code=404, detail="Case not found")
        
        # Initialize RAG service
        rag_service = RAGService()
        
        # Perform RAG query
        print(f"Processing question for case {case_uuid}: {request.question_text}")
        answer, citations, cited_chunk_ids = await rag_service.query(
            case_uuid,
            request.question_text,
            db
        )
        
        # Convert citations list to JSON string properly
        citations_json = json.dumps(citations)
        
        # Convert chunk IDs to UUID array for PostgreSQL
        chunk_uuids = [uuid.UUID(cid) for cid in cited_chunk_ids]
        
        # Store chat message in database
        message_id = uuid.uuid4()
        insert_query = text("""
            INSERT INTO chat_messages 
            (message_id, case_id, question_text, answer_text, citations, cited_chunk_ids, created_at)
            VALUES 
            (:message_id, :case_id, :question_text, :answer_text, CAST(:citations AS jsonb), :cited_chunk_ids, :created_at)
        """)
        
        created_at = datetime.utcnow()
        
        await db.execute(insert_query, {
            'message_id': str(message_id),
            'case_id': str(case_uuid),
            'question_text': request.question_text,
            'answer_text': answer,
            'citations': citations_json,  # Now properly JSON string
            'cited_chunk_ids': chunk_uuids,
            'created_at': created_at
        })
        
        await db.commit()
        
        print(f"✅ Chat message saved: {message_id}")
        
        # Return response
        return ChatResponse(
            message_id=str(message_id),
            case_id=str(case_uuid),
            question=request.question_text,
            answer=answer,
            citations=[Citation(**c) for c in citations],
            created_at=created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        print(f"❌ Error in chat: {str(e)}")
        import traceback
        traceback.print_exc()  # This will print full error stack
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")

@router.get("/chat/history/{case_id}")
async def get_chat_history(
    case_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get chat history for a case
    
    Args:
        case_id: Case UUID
        db: Database session
        
    Returns:
        List of chat messages
    """
    try:
        case_uuid = uuid.UUID(case_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid case_id format")
    
    query = text("""
        SELECT message_id, question_text, answer_text, citations, created_at
        FROM chat_messages
        WHERE case_id = :case_id
        ORDER BY created_at ASC
    """)
    
    result = await db.execute(query, {'case_id': str(case_uuid)})
    
    messages = []
    for row in result:
        messages.append({
            'message_id': str(row.message_id),
            'question': row.question_text,
            'answer': row.answer_text,
            'citations': row.citations,  # Already JSONB, will auto-convert
            'created_at': row.created_at
        })
    
    return {'case_id': case_id, 'messages': messages}
