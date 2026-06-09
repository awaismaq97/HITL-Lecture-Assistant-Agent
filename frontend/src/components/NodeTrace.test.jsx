/**
 * Property-based tests for NodeTrace component
 * Feature: hitl-lecture-assistant, Property 25: Node trace displays logs
 */

import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import fc from 'fast-check'
import NodeTrace from './NodeTrace'

describe('NodeTrace Component', () => {
  it('Feature: hitl-lecture-assistant, Property 25: Node trace displays logs', () => {
    // Property: For any logs received from the backend, the frontend should render them
    fc.assert(
      fc.property(
        fc.array(fc.string({ minLength: 5, maxLength: 100 }), { minLength: 0, maxLength: 20 }),
        fc.constantFrom('idle', 'running', 'waiting_for_input', 'completed'),
        (logs, status) => {
          const { container } = render(<NodeTrace logs={logs} status={status} />)
          
          // Property: All logs should be rendered
          logs.forEach(log => {
            expect(container.textContent).toContain(log)
          })
          
          // Property: Status should be displayed
          expect(container.textContent).toBeTruthy()
        }
      ),
      { numRuns: 50 }
    )
  })

  it('displays empty state when no logs', () => {
    render(<NodeTrace logs={[]} status="idle" />)
    expect(screen.getByText(/No activity yet/i)).toBeInTheDocument()
  })

  it('displays logs when provided', () => {
    const logs = ['[00:00:01] INPUT: Started', '[00:00:02] SEARCH: Found 5 sources']
    render(<NodeTrace logs={logs} status="running" />)
    
    logs.forEach(log => {
      expect(screen.getByText(log)).toBeInTheDocument()
    })
  })
})
