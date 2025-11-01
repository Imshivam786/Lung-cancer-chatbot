from sqlalchemy import Column, String, Float, DateTime, JSON
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid
from connection import Base

class CaseInfo(Base):
    __tablename__ = "case_info"
    
    # Primary Key
    case_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Case Status
    case_status = Column(String(50), nullable=False, default="pending", index=True)
    
    # Six Most Common Lung Cancer Parameters
    tumor_size = Column(Float, nullable=True)  # Size in cm
    tumor_location = Column(String(100), nullable=True)  # e.g., "Upper lobe, Right lung"
    cell_type = Column(String(200), nullable=True)  # e.g., "Adenocarcinoma", "Squamous cell"
    stage = Column(String(100), nullable=True)  # e.g., "Stage I", "Stage IIA"
    lymph_node_involvement = Column(String(200), nullable=True)  # e.g., "N0", "N1", "N2"
    metastasis_status = Column(String(200), nullable=True)  # e.g., "M0", "M1"

    age = Column(Float, nullable=True)
    gender = Column(String(20), nullable=True)
    cigarettes_per_day = Column(Float, nullable=True)
    family_history = Column(String(10), nullable=True)   # "Yes"/"No"
    alcohol_per_week = Column(Float, nullable=True)
    years_of_smoking = Column(Float, nullable=True)
    lung_cancer_diagnosis = Column(String(50), nullable=True)
    
    # File paths
    pdf_path = Column(String(500), nullable=True)
    ocr_csv_path = Column(String(500), nullable=True)
    
    # Model analysis (full JSON response)
    model_response = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    processed_at = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<CaseInfo(case_id={self.case_id}, status={self.case_status})>"
