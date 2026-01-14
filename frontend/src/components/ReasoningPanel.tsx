import React from 'react';

export interface ActivityDetail {
  id: number;
  number: number;
  type: string;
  source: string;
  query: string;
}

export interface ReasoningData {
  ragMode: 'Traditional RAG' | 'Agentic RAG';
  decisionReasoning: string;
  complexityScore?: number;
  reasoningEffort?: string;
  activities?: ActivityDetail[];
  queryPlan?: any[];
}

interface ReasoningPanelProps {
  reasoning: ReasoningData | null;
}

export const ReasoningPanel: React.FC<ReasoningPanelProps> = ({ reasoning }) => {
  if (!reasoning) {
    return (
      <div style={{ color: '#605e5c', fontSize: '14px', padding: '16px' }}>
        Send a message to see reasoning details here.
      </div>
    );
  }

  const isAgentic = reasoning.ragMode === 'Agentic RAG';

  return (
    <div style={{ padding: '16px' }}>
      {/* RAG Mode Badge */}
      <div style={{ marginBottom: '20px' }}>
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '8px',
            padding: '8px 16px',
            borderRadius: '20px',
            backgroundColor: isAgentic ? '#e3f2fd' : '#f5f5f5',
            border: `1px solid ${isAgentic ? '#2196f3' : '#ccc'}`,
          }}
        >
          <span style={{ fontSize: '16px' }}>{isAgentic ? '🤖' : '📚'}</span>
          <span style={{ fontSize: '14px', fontWeight: '600', color: isAgentic ? '#1976d2' : '#666' }}>
            {reasoning.ragMode}
          </span>
        </div>
      </div>

      {/* Decision Reasoning */}
      <div style={{ marginBottom: '20px' }}>
        <h4 style={{ fontSize: '14px', fontWeight: '600', marginBottom: '8px', color: '#323130' }}>
          Decision
        </h4>
        <div
          style={{
            padding: '12px',
            backgroundColor: '#f9f9f9',
            borderRadius: '8px',
            fontSize: '13px',
            lineHeight: '1.6',
            color: '#605e5c',
          }}
        >
          {reasoning.decisionReasoning}
        </div>
      </div>

      {/* Complexity Score (if available) */}
      {reasoning.complexityScore !== undefined && (
        <div style={{ marginBottom: '20px' }}>
          <h4 style={{ fontSize: '14px', fontWeight: '600', marginBottom: '8px', color: '#323130' }}>
            Query Complexity
          </h4>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div
              style={{
                flex: 1,
                height: '8px',
                backgroundColor: '#e0e0e0',
                borderRadius: '4px',
                overflow: 'hidden',
              }}
            >
              <div
                style={{
                  height: '100%',
                  width: `${reasoning.complexityScore}%`,
                  backgroundColor:
                    reasoning.complexityScore >= 75
                      ? '#f44336'
                      : reasoning.complexityScore >= 50
                      ? '#ff9800'
                      : '#4caf50',
                  transition: 'width 0.3s ease',
                }}
              />
            </div>
            <span style={{ fontSize: '14px', fontWeight: '600', minWidth: '50px' }}>
              {reasoning.complexityScore}/100
            </span>
          </div>
        </div>
      )}

      {/* Reasoning Effort (if agentic) */}
      {isAgentic && reasoning.reasoningEffort && (
        <div style={{ marginBottom: '20px' }}>
          <h4 style={{ fontSize: '14px', fontWeight: '600', marginBottom: '8px', color: '#323130' }}>
            Reasoning Effort
          </h4>
          <div
            style={{
              padding: '8px 12px',
              backgroundColor: '#fff3e0',
              border: '1px solid #ffe0b2',
              borderRadius: '6px',
              fontSize: '13px',
              color: '#e65100',
              textTransform: 'capitalize',
            }}
          >
            {reasoning.reasoningEffort}
          </div>
        </div>
      )}

      {/* Autonomous Execution Plan (only for agentic) */}
      {isAgentic && reasoning.activities && reasoning.activities.length > 0 && (
        <div>
          <h4 style={{ fontSize: '14px', fontWeight: '600', marginBottom: '12px', color: '#323130' }}>
            🔄 Autonomous Execution Plan
          </h4>
          <div style={{ fontSize: '12px', color: '#888', marginBottom: '12px', fontStyle: 'italic' }}>
            The system autonomously planned and executed these steps:
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {reasoning.activities.map((activity) => (
              <div
                key={activity.id}
                style={{
                  padding: '12px',
                  backgroundColor: '#fff',
                  border: '1px solid #e0e0e0',
                  borderRadius: '8px',
                  position: 'relative',
                }}
              >
                {/* Step Number */}
                <div
                  style={{
                    position: 'absolute',
                    top: '-10px',
                    left: '12px',
                    backgroundColor: '#2196f3',
                    color: 'white',
                    borderRadius: '50%',
                    width: '24px',
                    height: '24px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: '12px',
                    fontWeight: '600',
                  }}
                >
                  {activity.number}
                </div>

                {/* Activity Type & Source */}
                <div style={{ marginTop: '8px', marginBottom: '8px' }}>
                  <span
                    style={{
                      fontSize: '11px',
                      textTransform: 'uppercase',
                      color: '#888',
                      fontWeight: '600',
                      letterSpacing: '0.5px',
                    }}
                  >
                    {activity.type}
                  </span>
                  {activity.source && (
                    <span
                      style={{
                        marginLeft: '8px',
                        fontSize: '11px',
                        color: '#666',
                        padding: '2px 6px',
                        backgroundColor: '#f5f5f5',
                        borderRadius: '4px',
                      }}
                    >
                      {activity.source}
                    </span>
                  )}
                </div>

                {/* Search Query */}
                {activity.query && (
                  <div
                    style={{
                      fontSize: '13px',
                      color: '#323130',
                      fontStyle: 'italic',
                      padding: '8px 12px',
                      backgroundColor: '#f9f9f9',
                      borderRadius: '6px',
                      borderLeft: '3px solid #2196f3',
                    }}
                  >
                    "{activity.query}"
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Traditional RAG message */}
      {!isAgentic && (
        <div
          style={{
            padding: '16px',
            backgroundColor: '#f5f5f5',
            borderRadius: '8px',
            fontSize: '13px',
            color: '#666',
            lineHeight: '1.6',
          }}
        >
          This response used Traditional RAG with a single-pass retrieval strategy. For complex queries requiring
          multi-step reasoning, the system automatically switches to Agentic RAG.
        </div>
      )}
    </div>
  );
};
