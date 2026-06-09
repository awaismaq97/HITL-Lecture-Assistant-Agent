import { useEffect, useRef } from 'react'
import './NodeTrace.css'

function NodeTrace({ logs, status }) {
  const traceEndRef = useRef(null)

  // Auto-scroll to bottom when new logs arrive
  useEffect(() => {
    traceEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  const getStatusBadge = () => {
    const badges = {
      idle: { text: 'Idle', color: '#64748b' },
      running: { text: 'Running', color: '#3b82f6' },
      waiting_for_input: { text: 'Waiting for Review', color: '#f59e0b' },
      completed: { text: 'Completed', color: '#10b981' }
    }
    const badge = badges[status] || badges.idle
    return (
      <span className="status-badge" style={{ backgroundColor: badge.color }}>
        {badge.text}
      </span>
    )
  }

  return (
    <div className="node-trace">
      <div className="trace-header">
        <h3>📊 Live Node Trace</h3>
        {getStatusBadge()}
      </div>
      
      <div className="trace-console">
        {logs.length === 0 ? (
          <div className="trace-empty">
            <p>No activity yet. Start a research workflow to see live updates.</p>
          </div>
        ) : (
          <div className="trace-logs">
            {logs.map((log, index) => (
              <div key={index} className="trace-log-entry">
                {log}
              </div>
            ))}
            <div ref={traceEndRef} />
          </div>
        )}
      </div>
    </div>
  )
}

export default NodeTrace
