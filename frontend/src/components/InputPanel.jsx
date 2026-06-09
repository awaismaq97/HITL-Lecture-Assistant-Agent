import './InputPanel.css'

function InputPanel({ query, onQueryChange, onStart, isLoading, disabled }) {
  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && e.ctrlKey) {
      onStart()
    }
  }

  return (
    <div className="input-panel">
      <h2>Research Question</h2>
      <textarea
        className="research-input"
        placeholder="Enter your research topic or question...&#10;&#10;Example: I am planning a lecture on Model Context Protocol and need to understand its key concepts, use cases, and implementation details."
        value={query}
        onChange={(e) => onQueryChange(e.target.value)}
        onKeyPress={handleKeyPress}
        disabled={disabled}
        rows={6}
      />
      <div className="input-actions">
        <button
          className="start-button"
          onClick={onStart}
          disabled={disabled || isLoading || !query.trim()}
        >
          {isLoading ? (
            <>
              <span className="loading-spinner"></span>
              Processing...
            </>
          ) : (
            '🚀 Run LangGraph + HITL'
          )}
        </button>
        {disabled && !isLoading && (
          <p className="hint-text">Workflow in progress. Please wait for human review checkpoint.</p>
        )}
        {!disabled && (
          <p className="hint-text">Tip: Press Ctrl+Enter to start</p>
        )}
      </div>
    </div>
  )
}

export default InputPanel
