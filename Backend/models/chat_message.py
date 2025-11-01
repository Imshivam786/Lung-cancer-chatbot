from sqlalchemy import Column, Text, DateTime, ForeignKey, ARRAY
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
import uuid
from connection import Base

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    
    message_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey('case_info.case_id', ondelete='CASCADE'), nullable=False, index=True)
    
    question_text = Column(Text, nullable=False)
    answer_text = Column(Text, nullable=False)
    
    citations = Column(JSONB, nullable=True)
    cited_chunk_ids = Column(ARRAY(UUID(as_uuid=True)), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<ChatMessage(message_id={self.message_id}, case_id={self.case_id})>"
