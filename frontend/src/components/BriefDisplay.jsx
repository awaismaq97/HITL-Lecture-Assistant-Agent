import './BriefDisplay.css'

function BriefDisplay({ brief }) {
  if (!brief) return null

  // Check if there's an error in the brief
  const hasError = brief.error

  return (
    <div className="brief-display">
      <div className="brief-header">
        <h2>📄 Final Research Brief</h2>
      </div>

      {hasError && (
        <div className="brief-error">
          <p>⚠️ There was an issue generating the brief: {brief.error}</p>
        </div>
      )}

      <div className="brief-content">
        <section className="brief-section">
          <h1 className="brief-title">{brief.title || 'Untitled'}</h1>
        </section>

        <section className="brief-section">
          <h3>Introduction</h3>
          <p className="brief-text">{brief.introduction || 'No introduction available'}</p>
        </section>

        <section className="brief-section">
          <h3>Summary</h3>
          <p className="brief-text">{brief.summary || 'No summary available'}</p>
        </section>

        <section className="brief-section">
          <h3>Key Findings</h3>
          {brief.key_findings && brief.key_findings.length > 0 ? (
            <ul className="brief-list">
              {brief.key_findings.map((finding, index) => (
                <li key={index} className="brief-list-item" dangerouslySetInnerHTML={{
                  __html: formatCitations(finding)
                }} />
              ))}
            </ul>
          ) : (
            <p className="brief-text">No key findings available</p>
          )}
        </section>

        <section className="brief-section">
          <h3>Risks and Unknowns</h3>
          {brief.risks && brief.risks.length > 0 ? (
            <ul className="brief-list">
              {brief.risks.map((risk, index) => (
                <li key={index} className="brief-list-item">{risk}</li>
              ))}
            </ul>
          ) : (
            <p className="brief-text">No risks identified</p>
          )}
        </section>

        <section className="brief-section">
          <h3>Further Reading</h3>
          {brief.further_reading && brief.further_reading.length > 0 ? (
            <ol className="brief-list numbered">
              {brief.further_reading.map((reading, index) => (
                <li key={index} className="brief-list-item" dangerouslySetInnerHTML={{
                  __html: formatCitations(reading)
                }} />
              ))}
            </ol>
          ) : (
            <p className="brief-text">No further reading available</p>
          )}
        </section>
      </div>
    </div>
  )
}

/**
 * Format citations in text to be clickable links
 * Handles formats: [number](url) and [Source: Author]
 */
function formatCitations(text) {
  // Format [number](url) as clickable links
  let formatted = text.replace(/\[(\d+)\]\((https?:\/\/[^\)]+)\)/g, 
    '<a href="$2" target="_blank" rel="noopener noreferrer" class="citation-link">[$1]</a>')
  
  // Format [Source: Author] with styling
  formatted = formatted.replace(/\[Source: ([^\]]+)\]/g, 
    '<span class="citation-source">[Source: $1]</span>')
  
  // Format standalone [number] with styling
  formatted = formatted.replace(/\[(\d+)\]/g, 
    '<span class="citation-number">[$1]</span>')
  
  return formatted
}

export default BriefDisplay
