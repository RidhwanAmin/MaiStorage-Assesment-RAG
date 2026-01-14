import React, { useState } from 'react';
import { ReasoningPanel, ReasoningData } from './ReasoningPanel';

interface Source {
  id: string;
  file: string;
  page: string;
  content: string;
}

interface SourceItemProps {
  source: Source;
  isActive: boolean;
  onSourceClick?: (source: Source) => void;
}

// Separate component for source item to properly use hooks
const SourceItem: React.FC<SourceItemProps> = ({ source, isActive, onSourceClick }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const contentPreview = source.content.substring(0, 200);
  const needsExpansion = source.content.length > 200;

  return (
    <div
      key={source.id}
      className={`source-item ${isActive ? 'active' : ''}`}
      onClick={() => onSourceClick?.(source)}
    >
      <div className="source-header">
        <span>📄</span>
        <span>{source.file}</span>
      </div>
      <div style={{ fontSize: '12px', color: '#888', marginBottom: '8px' }}>
        {source.page}
      </div>
      <div className={`source-content ${isExpanded ? 'expanded' : ''}`}>
        {isExpanded ? source.content : contentPreview}
        {!isExpanded && needsExpansion && '...'}
      </div>
      {needsExpansion && (
        <div
          className="source-toggle"
          onClick={(e) => {
            e.stopPropagation();
            setIsExpanded(!isExpanded);
          }}
        >
          {isExpanded ? 'Show less' : 'Show more'}
        </div>
      )}
    </div>
  );
};

interface TabbedSidebarProps {
  sources: Source[];
  activeSource: string | null;
  onSourceClick?: (source: Source) => void;
  reasoning: ReasoningData | null;
}

type TabType = 'sources' | 'reasoning';

export const TabbedSidebar: React.FC<TabbedSidebarProps> = ({
  sources,
  activeSource,
  onSourceClick,
  reasoning,
}) => {
  const [activeTab, setActiveTab] = useState<TabType>('sources');

  const isAgentic = reasoning?.ragMode === 'Agentic RAG';

  return (
    <div className="chat-sidebar">
      {/* Tab Headers */}
      <div
        style={{
          display: 'flex',
          borderBottom: '1px solid #e0e0e0',
          marginBottom: '16px',
        }}
      >
        <button
          onClick={() => setActiveTab('sources')}
          style={{
            flex: 1,
            padding: '12px 16px',
            border: 'none',
            backgroundColor: 'transparent',
            cursor: 'pointer',
            fontSize: '14px',
            fontWeight: activeTab === 'sources' ? '600' : '400',
            color: activeTab === 'sources' ? '#0078d4' : '#605e5c',
            borderBottom: activeTab === 'sources' ? '2px solid #0078d4' : '2px solid transparent',
            transition: 'all 0.2s ease',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '6px',
          }}
        >
          <span>📚</span>
          <span>Sources</span>
          {sources.length > 0 && (
            <span
              style={{
                fontSize: '11px',
                backgroundColor: activeTab === 'sources' ? '#0078d4' : '#e0e0e0',
                color: activeTab === 'sources' ? 'white' : '#605e5c',
                padding: '2px 6px',
                borderRadius: '10px',
                fontWeight: '600',
              }}
            >
              {sources.length}
            </span>
          )}
        </button>
        <button
          onClick={() => setActiveTab('reasoning')}
          style={{
            flex: 1,
            padding: '12px 16px',
            border: 'none',
            backgroundColor: 'transparent',
            cursor: 'pointer',
            fontSize: '14px',
            fontWeight: activeTab === 'reasoning' ? '600' : '400',
            color: activeTab === 'reasoning' ? '#0078d4' : '#605e5c',
            borderBottom: activeTab === 'reasoning' ? '2px solid #0078d4' : '2px solid transparent',
            transition: 'all 0.2s ease',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '6px',
          }}
        >
          <span>{isAgentic ? '🤖' : '🧠'}</span>
          <span>Reasoning</span>
          {isAgentic && (
            <span
              style={{
                fontSize: '10px',
                backgroundColor: '#e3f2fd',
                color: '#1976d2',
                padding: '2px 6px',
                borderRadius: '8px',
                fontWeight: '600',
                textTransform: 'uppercase',
              }}
            >
              Agentic
            </span>
          )}
        </button>
      </div>

      {/* Tab Content */}
      <div style={{ overflowY: 'auto', maxHeight: 'calc(100vh - 120px)' }}>
        {activeTab === 'sources' ? (
          <>
            {sources.length === 0 ? (
              <div style={{ color: '#605e5c', fontSize: '14px', padding: '16px' }}>
                Click on any citation in the chat to view its source details here.
              </div>
            ) : (
              <div>
                {sources.map((source) => (
                  <SourceItem
                    key={source.id}
                    source={source}
                    isActive={activeSource === source.id}
                    onSourceClick={onSourceClick}
                  />
                ))}
              </div>
            )}
          </>
        ) : (
          <ReasoningPanel reasoning={reasoning} />
        )}
      </div>
    </div>
  );
};
