import { Component } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { ApiService, ChatResponse, Citation } from '../../services/api.service';

interface Message {
  type: 'user' | 'assistant';
  text: string;
  citations?: Citation[];
  timestamp: Date;
  isLoading?: boolean;
}

@Component({
  selector: 'app-chat',
  templateUrl: './chat.component.html',
  styleUrl: './chat.component.scss'
})
export class ChatComponent {
  caseId: string = '';
  messages: Message[] = [];
  currentQuestion: string = '';
  isLoading: boolean = false;
  pdfUrl: string = '';
  
  
  // PDF Highlighting
  selectedCitation: Citation | null = null;
  highlightPage: number | null = null;
  highlightBoxes: any[] = [];

  constructor(
    private route: ActivatedRoute,
    private apiService: ApiService
  ) {}

  ngOnInit(): void {
    this.caseId = this.route.snapshot.paramMap.get('caseId') || '';
    
    if (this.caseId) {
      this.pdfUrl = this.apiService.getPdfUrl(this.caseId);
      this.loadChatHistory();
    }
  }

  loadChatHistory(): void {
    this.apiService.getChatHistory(this.caseId).subscribe({
      next: (response) => {
        response.messages.forEach(msg => {
          this.messages.push({
            type: 'user',
            text: msg.question,
            timestamp: new Date(msg.created_at)
          });
          this.messages.push({
            type: 'assistant',
            text: msg.answer,
            citations: msg.citations,
            timestamp: new Date(msg.created_at)
          });
        });
      },
      error: (error) => {
        console.error('Error loading chat history:', error);
      }
    });
  }

  sendMessage(): void {
    if (!this.currentQuestion.trim() || this.isLoading) return;

    const question = this.currentQuestion.trim();
    
    // Add user message
    this.messages.push({
      type: 'user',
      text: question,
      timestamp: new Date()
    });

    // Add loading message
    const loadingMessage: Message = {
      type: 'assistant',
      text: '',
      isLoading: true,
      timestamp: new Date()
    };
    this.messages.push(loadingMessage);

    this.currentQuestion = '';
    this.isLoading = true;

    // Send to API
    this.apiService.sendChatMessage({
      case_id: this.caseId,
      question_text: question
    }).subscribe({
      next: (response: ChatResponse) => {
        // Remove loading message
        this.messages = this.messages.filter(m => !m.isLoading);
        
        // Add actual response
        this.messages.push({
          type: 'assistant',
          text: response.answer,
          citations: response.citations,
          timestamp: new Date(response.created_at)
        });
        
        this.isLoading = false;
      },
      error: (error) => {
        // Remove loading message
        this.messages = this.messages.filter(m => !m.isLoading);
        
        // Add error message
        this.messages.push({
          type: 'assistant',
          text: 'Sorry, I encountered an error processing your question. Please try again.',
          timestamp: new Date()
        });
        
        this.isLoading = false;
        console.error('Chat error:', error);
      }
    });
  }

  selectCitation(citation: Citation): void {
    this.selectedCitation = citation;
    this.highlightPage = citation.page_number;
    this.highlightBoxes = citation.bounding_boxes;
  }

  clearHighlight(): void {
    this.selectedCitation = null;
    this.highlightPage = null;
    this.highlightBoxes = [];
  }
}
