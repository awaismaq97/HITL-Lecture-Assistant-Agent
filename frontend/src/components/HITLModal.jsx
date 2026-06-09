import { useState } from 'react'
import './HITLModal.css'

function HITLModal({ draftPlan, claims, onSubmit, onClose }) {
  const [selectedAction, setSelectedAction] = useState('Approve')
  const [feedback, setFeedback] = useState('')

  const actions = [
    { value: 'Approve', label: '✅ Approve', color: '#10b981' },
    { value: 'More Sources', label: '📚 More Sources', color: '#3b82f6' },
    { value: 'Emphasize Examples', label: '💡 Emphasize Examples', color: '#8b5cf6' },
    { value: 'Emphasize Ethics', label: '⚖️ Emphasize Ethics', color: '#f59e0b' },
    { value: 'Rework', label: '🔄 Rework', color: '#ef4444' }
  ]

  const handleSubmit = () => {
    onSubmit(selectedAction, feedback)
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>🔍 Human Review Required</h2>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>

        <div className="modal-body">
          <section className="modal-section">
            <h3>Draft Research Plan</h3>
            <div className="draft-plan-box">
              {draftPlan || 'No plan available'}
            </div>
          </section>

          <section className="modal-section">
            <h3>Extracted Claims ({claims.length})</h3>
            <ul className="claims-list">
              {claims.length > 0 ? (
                claims.map((claim, index) => (
                  <li key={index} className="claim-item">
                    {claim}
                  </li>
                ))
              ) : (
                <li className="claim-item">No claims extracted</li>
              )}
            </ul>
          </section>

          <section className="modal-section">
            <h3>Your Feedback</h3>
            <div className="action-buttons">
              {actions.map((action) => (
                <button
                  key={action.value}
                  className={`action-button ${selectedAction === action.value ? 'active' : ''}`}
                  style={{
                    borderColor: selectedAction === action.value ? action.color : 'transparent',
                    backgroundColor: selectedAction === action.value ? `${action.color}20` : 'transparent'
                  }}
                  onClick={() => setSelectedAction(action.value)}
                >
                  {action.label}
                </button>
              ))}
            </div>

            <textarea
              className="feedback-input"
              placeholder="Add custom clarification notes (optional)..."
              value={feedback}
              onChange={(e) => setFeedback(e.target.value)}
              rows={4}
            />
          </section>
        </div>

        <div className="modal-footer">
          <button className="cancel-button" onClick={onClose}>
            Cancel
          </button>
          <button className="submit-button" onClick={handleSubmit}>
            Submit & Continue
          </button>
        </div>
      </div>
    </div>
  )
}

export default HITLModal
