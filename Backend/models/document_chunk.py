from sqlalchemy import Column, String, Integer, Text, DateTime, ARRAY, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from pgvector.sqlalchemy import Vector
from datetime import datetime
import uuid
from connection import Base

class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    
    chunk_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey('case_info.case_id', ondelete='CASCADE'), nullable=False, index=True)
    page_number = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    word_ids = Column(ARRAY(Integer), nullable=True)
    chunk_metadata = Column(JSONB, nullable=True)  # Changed from 'metadata' to 'chunk_metadata'
    embedding = Column(Vector(384), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<DocumentChunk(chunk_id={self.chunk_id}, case_id={self.case_id}, page={self.page_number})>"
