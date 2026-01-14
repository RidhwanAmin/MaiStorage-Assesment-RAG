import React, { useState, useRef, useEffect } from 'react';
import { ChatMessage } from './ChatMessage';
import { TabbedSidebar } from './TabbedSidebar';
import { ReasoningData, ActivityDetail } from './ReasoningPanel';
import { sendChatMessage } from '../api/chatApi';
import { ChatMessage as ChatMessageType, ChatResponse } from '../types/chat';

interface Source {
  id: string;
  file: string;
  page: string;
  content: string;
}

export const Chat: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessageType[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sessionState, setSessionState] = useState<string | null>(null);
  const [allSources, setAllSources] = useState<Source[]>([]); // Store all sources
  const [displayedSources, setDisplayedSources] = useState<Source[]>([]); // Sources to show in sidebar
  const [activeSource, setActiveSource] = useState<string | null>(null);
  const [reasoning, setReasoning] = useState<ReasoningData | null>(null); // Store reasoning data
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const parseSourcesFromResponse = (response: ChatResponse): Source[] => {
    const newSources: Source[] = [];

    if (response.context?.data_points?.text) {
      response.context.data_points.text.forEach((text: string, index: number) => {
        // Parse format: "filename.pdf#page=X: content"
        const match = text.match(/^([^:]+):\s*(.+)$/);
        if (match) {
          const [, sourceRef, fullContent] = match;
          const trimmedContent = fullContent.trim();

          // Extract excerpt (first 250 characters) for preview
          const excerptLength = 250;
          const excerpt = trimmedContent.length > excerptLength
            ? trimmedContent.substring(0, excerptLength) + '...'
            : trimmedContent;

          newSources.push({
            id: `source-${Date.now()}-${index}`,
            file: sourceRef.split('#')[0] || sourceRef,
            page: sourceRef,
            content: excerpt,  // Use excerpt for display
          });
        }
      });
    }

    return newSources;
  };

  const parseReasoningFromResponse = (response: any): ReasoningData | null => {
    // Extract RAG mode and decision reasoning
    const ragMode = response.rag_mode || 'Traditional RAG';
    const decisionReasoning = response.decision_reasoning || 'No reasoning information available';

    // Extract complexity score from decision reasoning if available
    let complexityScore: number | undefined;
    const scoreMatch = decisionReasoning.match(/score:\s*(\d+)/i);
    if (scoreMatch) {
      complexityScore = parseInt(scoreMatch[1], 10);
    }

    // Extract reasoning effort
    let reasoningEffort: string | undefined;
    const effortMatch = decisionReasoning.match(/reasoning effort:\s*(\w+)/i);
    if (effortMatch) {
      reasoningEffort = effortMatch[1];
    }

    // Extract activities from thoughts (query_plan)
    const activities: ActivityDetail[] = [];
    if (response.context?.thoughts) {
      for (const thought of response.context.thoughts) {
        if (thought.props?.query_plan && Array.isArray(thought.props.query_plan)) {
          thought.props.query_plan.forEach((activity: any, index: number) => {
            activities.push({
              id: activity.id || index,
              number: index + 1,
              type: activity.type || 'UNKNOWN',
              source: activity.knowledge_source_name || '',
              query: activity.search_index_arguments?.search ||
                     activity.web_arguments?.search ||
                     activity.remote_share_point_arguments?.search || '',
            });
          });
        }
      }
    }

    return {
      ragMode: ragMode as 'Traditional RAG' | 'Agentic RAG',
      decisionReasoning,
      complexityScore,
      reasoningEffort,
      activities: activities.length > 0 ? activities : undefined,
    };
  };

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: ChatMessageType = {
      role: 'user',
      content: input.trim(),
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);
    setError(null);
    // Clear reasoning when new user message is sent
    setReasoning(null);

    try {
      const request = {
        messages: [...messages, userMessage],
        session_state: sessionState,
        context: {
          overrides: {
            retrieval_mode: 'hybrid',
            semantic_ranker: true,
            top: 3,
          },
        },
      };

      const response = await sendChatMessage(request);

      // Update session state
      if (response.session_state) {
        setSessionState(response.session_state);
      }

      // Add assistant message
      const assistantMessage: ChatMessageType = {
        role: 'assistant',
        content: response.message.content,
        timestamp: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMessage]);

      // Parse and add sources
      const newSources = parseSourcesFromResponse(response);
      if (newSources.length > 0) {
        setAllSources((prev) => [...prev, ...newSources]);
        // Don't automatically show sources - wait for user to click a citation
      }

      // Parse and set reasoning data
      const reasoningData = parseReasoningFromResponse(response);
      setReasoning(reasoningData);
    } catch (err) {
      console.error('Error sending message:', err);
      setError(err instanceof Error ? err.message : 'Failed to send message');
    } finally {
      setIsLoading(false);
      inputRef.current?.focus();
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleClearChat = () => {
    if (window.confirm('Are you sure you want to clear the chat history?')) {
      setMessages([]);
      setAllSources([]);
      setDisplayedSources([]);
      setSessionState(null);
      setActiveSource(null);
      setReasoning(null);
      setError(null);
    }
  };

  const handleCitationClick = (citation: string) => {
    // Find the source that matches this citation from all sources
    const source = allSources.find((s: Source) => s.page === citation);
    if (source) {
      // Show only this clicked citation in the sidebar
      setDisplayedSources([source]);
      setActiveSource(source.id);
      // Scroll to source in sidebar
      setTimeout(() => {
        const element = document.getElementById(source.id);
        element?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }, 100);
    }
  };

  const handleSourceClick = (source: Source) => {
    setActiveSource(source.id);
  };

  return (
    <div className="chat-container">
      <div className="chat-main">
        {/* Messages Area */}
        <div className="chat-messages">
          {messages.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon">💬</div>
              <div className="empty-state-title">Start a conversation</div>
              <div className="empty-state-subtitle">
                Ask questions about your documents. The system will search through indexed content
                and provide answers with citations.
              </div>
            </div>
          ) : (
            <>
              {messages.map((message, index) => (
                <ChatMessage
                  key={index}
                  message={message}
                  onCitationClick={handleCitationClick}
                />
              ))}
              {isLoading && (
                <div className="loading-indicator">
                  <div className="loading-dots">
                    <div className="loading-dot"></div>
                    <div className="loading-dot"></div>
                    <div className="loading-dot"></div>
                  </div>
                  <span>Thinking...</span>
                </div>
              )}
              <div ref={messagesEndRef} />
            </>
          )}
          {error && (
            <div className="error-message">
              <strong>Error:</strong> {error}
            </div>
          )}
        </div>

        {/* Input Area */}
        <div className="chat-input-container">
          <div className="chat-input-wrapper">
            <input
              ref={inputRef}
              type="text"
              className="chat-input"
              placeholder="Ask a question about your documents..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              disabled={isLoading}
            />
            <button
              className="button"
              onClick={handleSend}
              disabled={isLoading || !input.trim()}
            >
              Send
            </button>
            {messages.length > 0 && (
              <button
                className="button button-secondary"
                onClick={handleClearChat}
                disabled={isLoading}
              >
                Clear Chat
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Tabbed Sidebar with Sources and Reasoning */}
      <TabbedSidebar
        sources={displayedSources}
        activeSource={activeSource}
        onSourceClick={handleSourceClick}
        reasoning={reasoning}
      />
    </div>
  );
};
