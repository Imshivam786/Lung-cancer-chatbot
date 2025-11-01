import uuid
from typing import List, Dict
from pathlib import Path
import csv
import pandas as pd
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from .rag_service import RAGService
from config import get_settings
import json
import numpy as np
import requests
import re

settings = get_settings()

class EmbeddingService:
    """Service for generating and storing embeddings using LangChain"""
    
    def __init__(self):
        # Initialize HuggingFace embeddings (runs on CPU)
        # Using all-MiniLM-L6-v2: 384 dimensions, fast, good quality
        print("Loading embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        print("✅ Embedding model loaded!")
        
        # Text splitter for chunking
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,  # Characters per chunk
            chunk_overlap=50,  # Overlap to maintain context
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )
        self.rag_service = RAGService()
    
    def load_ocr_data(self, ocr_csv_path: str) -> Dict[int, List[Dict]]:
        """
        Load OCR data from CSV and group by page
        
        Args:
            ocr_csv_path: Path to OCR CSV file
            
        Returns:
            Dictionary mapping page_number to list of word data
        """
        df = pd.read_csv(ocr_csv_path)
        
        # Group by page number
        pages_data = {}
        for page_num in df['page_number'].unique():
            page_df = df[df['page_number'] == page_num]
            pages_data[page_num] = page_df.to_dict('records')
        
        return pages_data
    
    def create_chunks_from_ocr(self, pages_data: Dict[int, List[Dict]]) -> List[Dict]:
        chunks = []

        for page_num, words_data in pages_data.items():
            # Step 1: Combine OCR words in order
            page_words = [w['word'] for w in words_data]
            page_text = " ".join(page_words)
            if not page_text.strip():
                continue

            # Step 2: Split page text into logical chunks
            text_chunks = self.text_splitter.split_text(page_text)
            current_index = 0

            for chunk_idx, chunk_text in enumerate(text_chunks):
                # Step 3: Get substring boundaries
                start_idx = page_text.find(chunk_text, current_index)
                end_idx = start_idx + len(chunk_text)
                current_index = end_idx  # prevent matching same segment again

                word_ids, bboxes = [], []
                running_pos = 0

                # Step 4: scan OCR words sequentially
                for word_data in words_data:
                    word_len = len(str(word_data['word'])) + 1  # +1 for space
                    if start_idx <= running_pos <= end_idx:
                        word_ids.append(word_data['word_id'])
                        if word_data['left'] is not None:
                            bboxes.append({
                                'left': word_data['left'],
                                'top': word_data['top'],
                                'width': word_data['width'],
                                'height': word_data['height'],
                                'page_width': word_data.get('page_width'),
                                'page_height': word_data.get('page_height')
                            })
                    running_pos += word_len

                # Step 5: store chunk with only its span’s words
                chunks.append({
                    'page_number': page_num,
                    'chunk_text': chunk_text,
                    'word_ids': word_ids,
                    'bboxes': bboxes,
                    'chunk_index': chunk_idx
                })

        return chunks

    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of texts
        
        Args:
            texts: List of text strings
            
        Returns:
            List of embedding vectors
        """
        print(f"Generating embeddings for {len(texts)} chunks...")
        embeddings = self.embeddings.embed_documents(texts)
        print("✅ Embeddings generated!")
        return embeddings
    
    async def store_chunks_in_db(
    self, 
    case_id: uuid.UUID, 
    chunks: List[Dict], 
    embeddings: List[List[float]],
    db: AsyncSession
):
        """Store chunks with embeddings in PostgreSQL"""
        print(f"Storing {len(chunks)} chunks in database...")
        
        for chunk, embedding in zip(chunks, embeddings):
            # Clean bboxes
            clean_bboxes = []
            page_width = None
            page_height = None
            
            for bbox in chunk['bboxes']:
                # Extract page dimensions from first bbox
                if page_width is None and 'page_width' in bbox:
                    page_width = bbox.get('page_width')
                    page_height = bbox.get('page_height')
                
                clean_bbox = {
                    'left': None if (isinstance(bbox['left'], float) and np.isnan(bbox['left'])) else bbox['left'],
                    'top': None if (isinstance(bbox['top'], float) and np.isnan(bbox['top'])) else bbox['top'],
                    'width': None if (isinstance(bbox['width'], float) and np.isnan(bbox['width'])) else bbox['width'],
                    'height': None if (isinstance(bbox['height'], float) and np.isnan(bbox['height'])) else bbox['height'],
                    "page_width": bbox.get("page_width"),   # ✅ Preserve these
                    "page_height": bbox.get("page_height")
                }
                clean_bboxes.append(clean_bbox)
            
            # Prepare metadata with page dimensions
            metadata = {
                'chunk_index': chunk['chunk_index'],
                'bboxes': clean_bboxes,
                'page_width': page_width,  # Add OCR image width
                'page_height': page_height  # Add OCR image height
            }
            print("printing the metadata chunk")
            print(metadata)
            
            metadata_json = json.dumps(metadata)
            embedding_str = '[' + ','.join(map(str, embedding)) + ']'
            
            query = text("""
                INSERT INTO document_chunks 
                (case_id, page_number, chunk_text, word_ids, chunk_metadata, embedding)
                VALUES 
                (:case_id, :page_number, :chunk_text, :word_ids, CAST(:chunk_metadata AS jsonb), CAST(:embedding AS vector))
            """)
            
            await db.execute(query, {
                'case_id': str(case_id),
                'page_number': int(chunk['page_number']),
                'chunk_text': chunk['chunk_text'],
                'word_ids': chunk['word_ids'],
                'chunk_metadata': metadata_json,
                'embedding': embedding_str
            })
        
        await db.commit()
        print(f"✅ Stored {len(chunks)} chunks successfully!")



    
    async def process_and_store_embeddings(self, case_id: uuid.UUID, ocr_csv_path: str, db: AsyncSession):
        print("Loading OCR data...")
        pages_data = self.load_ocr_data(ocr_csv_path)
        text_pages = [" ".join([w['word'] for w in pages_data[p]]) for p in pages_data]
        full_text = "\n".join(text_pages)

        print("Creating text chunks...")
        chunks = self.create_chunks_from_ocr(pages_data)
        if not chunks:
            return print("⚠️ No chunks created")

        print("Embedding chunks...")
        texts = [chunk['chunk_text'] for chunk in chunks]
        embeddings = self.generate_embeddings(texts)
        await self.store_chunks_in_db(case_id, chunks, embeddings, db)

        # ✅ After embeddings → extract metadata
        print("Extracting case metadata...")
        metadata = await self.extract_case_metadata(full_text)
        print("Metadata extracted:", metadata)

        # ✅ Save it to CaseInfo - CORRECTED VERSION
        query = text("""
            UPDATE case_info
            SET model_response = :meta_json,
                tumor_size = :tumor_size,
                tumor_location = :tumor_location,
                cell_type = :cell_type,
                stage = :stage,
                lymph_node_involvement = :lymph,
                metastasis_status = :meta,
                age = :age,
                gender = :gender,
                cigarettes_per_day = :cigs,
                family_history = :history,
                alcohol_per_week = :alc,
                years_of_smoking = :years,
                lung_cancer_diagnosis = :diagnosis,
                case_status = 'completed',
                processed_at = NOW()
            WHERE case_id = :case_id
        """)

        await db.execute(query, {
            "case_id": str(case_id),
            "meta_json": json.dumps(metadata),  # ✅ Keep json.dumps() for JSON column
            "tumor_size": metadata.get("tumor_size"),
            "tumor_location": metadata.get("tumor_location"),
            "cell_type": metadata.get("cell_type"),
            "stage": metadata.get("stage"),
            "lymph": metadata.get("lymph_node_involvement"),
            "meta": metadata.get("metastasis_status"),
            "age": metadata.get("age"),
            "gender": metadata.get("gender"),
            "cigs": metadata.get("cigarettes_per_day"),
            "history": metadata.get("family_history"),
            "alc": metadata.get("alcohol_per_week"),
            "years": metadata.get("years_of_smoking"),
            "diagnosis": metadata.get("lung_cancer_diagnosis"),
        })

        await db.commit()
        print("✅ Case metadata saved successfully.")





    async def extract_case_metadata(self, case_text: str) -> dict:
        """
        Extract key patient metadata from the text using RAG service.
        """
        prompt = f"""
                You are analyzing a clinical oncology report.

                From the provided text, extract the following information if available:
                - Tumor size (in cm)
                - Tumor location (e.g., upper lobe right lung)
                - Cell type (e.g., Adenocarcinoma, Squamous)
                - Stage (e.g., Stage IIB)
                - Lymph node involvement (e.g., N0, N1)
                - Metastasis status (e.g., M0, M1)
                - Age of the patient
                - Gender
                - Cigarettes per day
                - Family history of lung cancer (Yes/No)
                - Alcohol consumption (drinks per week)
                - Years of smoking
                - Based on overall information, is lung cancer diagnosed as Positive or Negative?

                Return ONLY a valid JSON dictionary with these exact keys, for example:
                {{
                "tumor_size": 3.5,
                "tumor_location": "Upper lobe right lung",
                "cell_type": "Adenocarcinoma",
                "stage": "Stage IIB",
                "lymph_node_involvement": "N1",
                "metastasis_status": "M0",
                "age": 59,
                "gender": "Female",
                "cigarettes_per_day": 10,
                "family_history": "No",
                "alcohol_per_week": 3,
                "years_of_smoking": 25,
                "lung_cancer_diagnosis": "Positive"
                }}

                If you cannot find a value, return null for that field.

                Report text:
                {case_text}
                """
                        
        try:
            # ✅ Use RAG service's generate_answer method
            raw_text = await self.rag_service.generate_answer(prompt)
            
            # Extract JSON from response
            match = re.search(r'\{.*\}', raw_text, re.DOTALL)
            if match:
                return json.loads(match.group())
            else:
                print("No JSON found in response:", raw_text)
                return {}
                
        except Exception as e:
            print("Metadata extraction failed:", e)
            return {}

    


    
