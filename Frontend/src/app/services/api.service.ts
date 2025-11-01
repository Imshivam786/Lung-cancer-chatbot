import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

export interface CaseResponse {
  case_id: string;
  status: string;
  uploaded_at: string;
}

export interface CaseListResponse {
  cases: CaseResponse[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface UploadResponse {
  message: string;
  case_id: string;
  status: string;
}

export interface ChatRequest {
  case_id: string;
  question_text: string;
}

export interface BoundingBox {
  left: number | null;
  top: number | null;
  width: number | null;
  height: number | null;
}

export interface Citation {
  citation_id: number;
  chunk_id: string;
  page_number: number;
  text_snippet: string;
  bounding_boxes: BoundingBox[];
  similarity_score: number;
}

export interface ChatResponse {
  message_id: string;
  case_id: string;
  question: string;
  answer: string;
  citations: Citation[];
  created_at: string;
}

export interface ChatHistoryResponse {
  case_id: string;
  messages: Array<{
    message_id: string;
    question: string;
    answer: string;
    citations: Citation[];
    created_at: string;
  }>;
}

@Injectable({
  providedIn: 'root'
})
export class ApiService {
  private baseUrl = 'http://127.0.0.1:8000/api';

  constructor(private http: HttpClient) { }

  /**
   * Upload PDF document
   */
  uploadDocument(file: File): Observable<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    
    return this.http.post<UploadResponse>(`${this.baseUrl}/upload_doc`, formData);
  }

  /**
   * Get paginated list of cases
   */
  getFileList(page: number = 1, pageSize: number = 10): Observable<CaseListResponse> {
    const params = new HttpParams()
      .set('page', page.toString())
      .set('page_size', pageSize.toString());
    
    return this.http.get<CaseListResponse>(`${this.baseUrl}/file-list`, { params });
  }

  sendChatMessage(request: ChatRequest): Observable<ChatResponse> {
  return this.http.post<ChatResponse>(`${this.baseUrl}/chat`, request);
}

/**
 * Get chat history for a case
 */
getChatHistory(caseId: string): Observable<ChatHistoryResponse> {
  return this.http.get<ChatHistoryResponse>(`${this.baseUrl}/chat/history/${caseId}`);
}

/**
 * Get PDF file URL
 */
getPdfUrl(caseId: string): string {
  // Assuming backend serves PDFs from media folder
  return `http://127.0.0.1:8000/media/${caseId}/input.pdf`;
}
}
