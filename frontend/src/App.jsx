import { useState } from 'react'
import './App.css'
import InputPanel from './components/InputPanel'
import NodeTrace from './components/NodeTrace'
import HITLModal from './components/HITLModal'
import BriefDisplay from './components/BriefDisplay'
import { startResearch, resumeResearch } from './api'

function App() {
  // State management
  const [researchQuery, setResearchQuery] = useState('')
  const [threadId, setThreadId] = useState(null)
  const [status, setStatus] = useState('idle') // idle, running, waiting_for_input, completed
  const [draftPlan, setDraftPlan] = useState(null)
  const [claims, setClaims] = useState([])
  const [finalBrief, setFinalBrief] = useState(null)
  const [logs, setLogs] = useState([])
  const [showModal, setShowModal] = useState(false)
  const [error, setError] = useState(null)
  const [isLoading, setIsLoading] = useState(false)

  /**
   * Handle starting a new research workflow
   */
  const handleStartResearch = async () => {
    if (!researchQuery.trim()) {
      setError('Please enter a research question')
      return
    }

    setError(null)
    setIsLoading(true)
    setStatus('running')
    setLogs([])
    setFinalBrief(null)

    try {
      const response = await startResearch(researchQuery)
      
      setThreadId(response.thread_id)
      setStatus(response.status)
      setDraftPlan(response.draft_plan)
      setClaims(response.claims || [])
      setLogs(response.logs || [])
      
      // Show modal if waiting for input
      if (response.status === 'waiting_for_input') {
        setShowModal(true)
      }
    } catch (err) {
      setError(`Failed to start research: ${err.message}`)
      setStatus('idle')
    } finally {
      setIsLoading(false)
    }
  }

  /**
   * Handle resuming workflow with user feedback
   */
  const handleResumeResearch = async (action, feedback) => {
    setError(null)
    setIsLoading(true)
    setStatus('running')
    setShowModal(false)

    try {
      const response = await resumeResearch(threadId, action, feedback)
      
      console.log('Resume response:', response)
      console.log('Status:', response.status)
      console.log('Final brief:', response.final_brief)
      
      setStatus(response.status)
      setLogs(prevLogs => [...prevLogs, ...(response.logs || [])])
      
      // Check if we need another review (for More Sources or Rework)
      if (response.status === 'waiting_for_input') {
        // Show modal again for another review
        setDraftPlan(response.draft_plan || draftPlan)
        setClaims(response.claims || claims)
        setShowModal(true)
      } else {
        // Workflow completed, show final brief
        setFinalBrief(response.final_brief)
      }
    } catch (err) {
      setError(`Failed to resume research: ${err.message}`)
      setStatus('waiting_for_input')
      setShowModal(true)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="app">
      <div className="app-header">
        <h1>🎓 HITL Lecture Assistant</h1>
        <p>AI-powered research with human oversight</p>
      </div>

      {error && (
        <div className="error-message">
          {error}
        </div>
      )}

      <div className="app-container">
        <div className="main-panel">
          <InputPanel
            query={researchQuery}
            onQueryChange={setResearchQuery}
            onStart={handleStartResearch}
            isLoading={isLoading}
            disabled={status === 'running' || status === 'waiting_for_input'}
          />

          {status === 'completed' && !finalBrief && (
            <div style={{ padding: '20px', color: '#fca5a5' }}>
              Workflow completed but no brief was generated. Check console for details.
            </div>
          )}

          {finalBrief && (
            <BriefDisplay brief={finalBrief} />
          )}
        </div>

        <div className="side-panel">
          <NodeTrace logs={logs} status={status} />
        </div>
      </div>

      {showModal && (
        <HITLModal
          draftPlan={draftPlan}
          claims={claims}
          onSubmit={handleResumeResearch}
          onClose={() => setShowModal(false)}
        />
      )}
    </div>
  )
}

export default App
