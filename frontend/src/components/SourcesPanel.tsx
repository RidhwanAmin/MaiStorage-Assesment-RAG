import React, { useState } from 'react';

interface Source {
  id: string;
  file: string;
  page: string;
  content: string;
}

interface SourcesPanelProps {
  sources: Source[];
  activeSource: string | null;
  onSourceClick?: (source: Source) => void;
}

export const SourcesPanel: React.FC<SourcesPanelProps> = ({
  sources,
  activeSource,
  onSourceClick,
}) => {
  const [expandedSources, setExpandedSources] = useState<Set<string>>(new Set());

  const toggleExpand = (sourceId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setExpandedSources((prev) => {
      const next = new Set(prev);
      if (next.has(sourceId)) {
        next.delete(sourceId);
      } else {
        next.add(sourceId);
      }
      return next;
    });
  };

  if (sources.length === 0) {
    return (
      <div className="chat-sidebar">
        <h3>📚 Sources</h3>
        <div style={{ color: '#605e5c', fontSize: '14px', padding: '16px' }}>
          Click on any citation in the chat to view its source details here.
        </div>
      </div>
    );
  }

  return (
    <div className="chat-sidebar">
      <h3>📚 Sources ({sources.length})</h3>
      {sources.map((source) => {
        const isExpanded = expandedSources.has(source.id);
        const isActive = activeSource === source.id;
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
                onClick={(e) => toggleExpand(source.id, e)}
              >
                {isExpanded ? 'Show less' : 'Show more'}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};
