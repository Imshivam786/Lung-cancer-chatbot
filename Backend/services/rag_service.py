import uuid
import json
import time
from typing import List, Dict, Tuple
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from langchain_huggingface import HuggingFaceEmbeddings
from config import get_settings

settings = get_settings()

class RAGService:
    """Service for Retrieval Augmented Generation with citations"""
    
    def __init__(self):
        print("Loading embedding model for RAG...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        print("✅ Embedding model loaded!")
        
        # Perplexity API setup
        self.perplexity_api_url = "https://api.perplexity.ai/chat/completions"
        self.perplexity_api_key = settings.perplexity_api_key
    
    async def retrieve_relevant_chunks(
        self, 
        case_id: uuid.UUID, 
        question: str, 
        db: AsyncSession,
        top_k: int = 5
    ) -> List[Dict]:
        """
        Retrieve most relevant chunks for a question using vector similarity
        
        Args:
            case_id: Case UUID
            question: User's question
            db: Database session
            top_k: Number of chunks to retrieve
            
        Returns:
            List of relevant chunks with metadata
        """
        print(f"Generating embedding for question: {question[:50]}...")
        
        # Generate embedding for the question
        question_embedding = self.embeddings.embed_query(question)
        embedding_str = '[' + ','.join(map(str, question_embedding)) + ']'
        
        # Retrieve similar chunks using cosine similarity
        query = text("""
            SELECT 
                chunk_id,
                page_number,
                chunk_text,
                word_ids,
                chunk_metadata,
                1 - (embedding <=> CAST(:query_embedding AS vector)) as similarity_score
            FROM document_chunks
            WHERE case_id = :case_id
            ORDER BY embedding <=> CAST(:query_embedding AS vector)
            LIMIT :top_k
        """)
        
        result = await db.execute(query, {
            'query_embedding': embedding_str,
            'case_id': str(case_id),
            'top_k': top_k
        })
        
        chunks = []
        for row in result:
            # Handle chunk_metadata - it's already a dict from JSONB
            metadata = row.chunk_metadata if row.chunk_metadata else {}
            
            # If metadata is string, parse it
            if isinstance(metadata, str):
                metadata = json.loads(metadata)
            print("printing the row score: ", float(row.similarity_score))
            if (float(row.similarity_score) > 0.35):
                print("appending the result: ")
            
                chunks.append({
                    'chunk_id': str(row.chunk_id),
                    'page_number': row.page_number,
                    'chunk_text': row.chunk_text,
                    'word_ids': row.word_ids,
                    'bboxes': metadata.get('bboxes', []),
                    'similarity_score': float(row.similarity_score)
                })
        print(f"✅ Retrieved {len(chunks)} relevant chunks")
        return chunks
    
    def build_prompt(self, question: str, chunks: List[Dict]) -> str:
        """Build prompt for LLM with retrieved context"""
        context_parts = []
        for idx, chunk in enumerate(chunks, 1):
            context_parts.append(f"[{idx}] (Page {chunk['page_number']}): {chunk['chunk_text']}")
        
        context = "\n\n".join(context_parts)
        
        # Enhanced prompt with strict boundaries
        prompt = f"""You are a specialized medical assistant for analyzing lung cancer patient reports ONLY. 

    CRITICAL RULES:
    1. ONLY answer questions directly related to the medical report content
    2. REJECT casual greetings, chitchat, or off-topic questions
    3. If asked anything unrelated to the medical report, respond EXACTLY: "I can only answer questions about the uploaded medical report. Please ask about the patient's condition, diagnosis, treatment, or test results."
    4. Do NOT summarize the report unless explicitly asked
    5. Always cite sources using [1], [2] format

    Context from patient report:
    {context}

    Question: {question}

    Instructions:
    - First, determine if this question is about the medical report
    - If NOT medical-related (greetings, general chat, etc.), use the rejection message above
    - If medical-related, answer based ONLY on the provided context
    - Include citation numbers [1], [2] after relevant statements
    - Be concise and medically accurate

Answer:"""
    
        return prompt

    
    async def generate_answer(self, prompt: str) -> str:
        """
        Call Perplexity API to generate answer (OpenAI-compatible)
        
        Args:
            prompt: Formatted prompt with context
            
        Returns:
            Generated answer text
        """
        print("Calling Perplexity API...")
        
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    self.perplexity_api_url,
                    headers={
                        "Authorization": f"Bearer {self.perplexity_api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "sonar",
                        "messages": [
                            {
                                "role": "system",
                                "content": "You are a medical assistant analyzing lung cancer patient reports. Answer based only on provided context and cite sources."
                            },
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ],
                        "temperature": 0.3,
                        "max_tokens": 2000
                    }
                )
                
                print(f"Response status: {response.status_code}")
                
                if response.status_code == 200:
                    result = response.json()
                    answer = result['choices'][0]['message']['content']
                    
                    # Log usage/cost info
                    usage = result.get('usage', {})
                    cost_info = usage.get('cost', {})
                    print(f"✅ Generated answer (Cost: ${cost_info.get('total_cost', 0)})")
                    print(f"   Tokens: {usage.get('total_tokens', 0)}")
                    
                    return answer
                else:
                    error_text = response.text
                    print(f"Error: {error_text}")
                    raise Exception(f"Perplexity API error: {response.status_code} - {error_text}")
                    
        except Exception as e:
            print(f"❌ Error calling Perplexity: {str(e)}")
            raise
    
    def format_citations(self, chunks: List[Dict]) -> List[Dict]:
        """
        Format chunks into citation objects for frontend
        
        Args:
            chunks: Retrieved chunks with metadata
            
        Returns:
            List of formatted citations
        """
        citations = []
        
        for idx, chunk in enumerate(chunks, 1):
            citations.append({
                'citation_id': idx,
                'chunk_id': chunk['chunk_id'],
                'page_number': chunk['page_number'],
                'text_snippet': chunk['chunk_text'][:200] + '...' if len(chunk['chunk_text']) > 200 else chunk['chunk_text'],
                'bounding_boxes': chunk['bboxes'],
                'similarity_score': round(chunk['similarity_score'], 3)
            })
        
        return citations
    
    async def query(
        self, 
        case_id: uuid.UUID, 
        question: str, 
        db: AsyncSession
    ) -> Tuple[str, List[Dict], List[str]]:
        """
        Complete RAG pipeline: Retrieve -> Generate -> Format
        
        Args:
            case_id: Case UUID
            question: User's question
            db: Database session
            
        Returns:
            Tuple of (answer_text, citations, cited_chunk_ids)
        """
        start_time = time.time()
        
        # Step 1: Retrieve relevant chunks
        chunks = await self.retrieve_relevant_chunks(case_id, question, db)
        
        if not chunks:
            return "I cannot find relevant information in the uploaded report.", [], []
        
        # Step 2: Build prompt
        prompt = self.build_prompt(question, chunks)
        
        # Step 3: Generate answer
        answer = await self.generate_answer(prompt)
        
        # Step 4: Format citations
        citations = self.format_citations(chunks)
        cited_chunk_ids = [chunk['chunk_id'] for chunk in chunks]
        
        elapsed = time.time() - start_time
        print(f"✅ RAG query completed in {elapsed:.2f}s")
        
        return answer, citations, cited_chunk_ids
