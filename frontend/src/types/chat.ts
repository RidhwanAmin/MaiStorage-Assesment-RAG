export interface ChatMessage {
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp?: string;
}

export interface Citation {
  sourcefile: string;
  sourcepage: string;
  content: string;
}

export interface DataPoint {
  type: string;
  id: string;
  content: string;
  category?: string;
  sourcepage: string;
  sourcefile: string;
  score?: number;
  reranker_score?: number;
}

export interface ChatResponse {
  message: {
    role: string;
    content: string;
  };
  context: {
    data_points: {
      text?: string[];
      images?: string[];
      citations?: string[];
    };
    thoughts?: Thought[];
  };
  session_state?: string;
}

export interface Thought {
  title: string;
  description: string | any[];
  props?: {
    model?: string;
    deployment?: string;
    token_usage?: {
      prompt_tokens: number;
      completion_tokens: number;
      total_tokens: number;
    };
    [key: string]: any;
  };
}

export interface ChatRequest {
  messages: ChatMessage[];
  session_state?: string | null;
  context?: {
    overrides?: {
      retrieval_mode?: string;
      semantic_ranker?: boolean;
      top?: number;
      [key: string]: any;
    };
  };
}
