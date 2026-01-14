import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { ChatMessage as ChatMessageType } from '../types/chat';

interface ChatMessageProps {
  message: ChatMessageType;
  onCitationClick?: (citation: string) => void;
}

export const ChatMessage: React.FC<ChatMessageProps> = ({ message, onCitationClick }) => {
  const isUser = message.role === 'user';

  // Parse citations from content [sourcefile.pdf#page=1] or [sourcefile.pdf#page=1#chunk=2]
  const renderContentWithCitations = (content: string) => {
    // Helper function to format citation display
    const formatCitationDisplay = (fullCitation: string): string => {
      // Extract page and chunk from citation
      // Format: "filename.pdf#page=3#chunk=2" -> "Page 3, Chunk 2"
      const pageMatch = fullCitation.match(/#page=(\d+)/);
      const chunkMatch = fullCitation.match(/#chunk=(\d+)/);

      if (pageMatch && chunkMatch) {
        return `Page ${pageMatch[1]}, Chunk ${chunkMatch[1]}`;
      } else if (pageMatch) {
        // Just page number, no chunk (fallback case)
        return `Page ${pageMatch[1]}`;
      }
      // Fallback to shortened filename
      const filename = fullCitation.split('/').pop()?.split('#')[0] || fullCitation;
      return filename.length > 20 ? filename.substring(0, 17) + '...' : filename;
    };

    // Replace citations with clickable elements
    // Updated regex to support optional #chunk=N or #id=XXX suffix
    const citationRegex = /\[([^\]]+\.pdf#page=\d+(?:#(?:chunk|id)=[^\]]+)?)\]/g;
    const parts = content.split(citationRegex);

    return parts.map((part, index) => {
      if (index % 2 === 1) {
        // This is a citation
        const displayText = formatCitationDisplay(part);
        return (
          <span
            key={index}
            className="citation"
            onClick={() => onCitationClick?.(part)}
            title={`Click to view source: ${part}`}
          >
            [{displayText}]
          </span>
        );
      }
      // Regular text - render with markdown
      return (
        <ReactMarkdown
          key={index}
          remarkPlugins={[remarkGfm]}
          components={{
            // Custom rendering for links
            a: ({ node, ...props }) => (
              <a {...props} target="_blank" rel="noopener noreferrer" />
            ),
          }}
        >
          {part}
        </ReactMarkdown>
      );
    });
  };

  return (
    <div className={`message ${isUser ? 'user' : 'assistant'}`}>
      <div className={`message-avatar ${isUser ? 'user' : 'assistant'}`}>
        {isUser ? 'U' : 'AI'}
      </div>
      <div className="message-content">
        <div className="message-text">
          {renderContentWithCitations(message.content)}
        </div>
        {message.timestamp && (
          <div style={{ fontSize: '12px', color: '#888', marginTop: '8px' }}>
            {new Date(message.timestamp).toLocaleTimeString()}
          </div>
        )}
      </div>
    </div>
  );
};
