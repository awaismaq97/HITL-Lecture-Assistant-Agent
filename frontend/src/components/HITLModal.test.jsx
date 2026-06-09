/**
 * Property-based tests for HITLModal component
 * Feature: hitl-lecture-assistant, Property 22, 24
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import fc from 'fast-check'
import HITLModal from './HITLModal'

describe('HITLModal Component', () => {
  it('Feature: hitl-lecture-assistant, Property 22: Modal displays on HITL checkpoint', () => {
    const mockOnSubmit = vi.fn()
    const mockOnClose = vi.fn()
    
    render(
      <HITLModal
        draftPlan="Test plan"
        claims={['claim1', 'claim2']}
        onSubmit={mockOnSubmit}
        onClose={mockOnClose}
      />
    )
    
    // Property: Modal should be visible
    expect(screen.getByText(/Human Review Required/i)).toBeInTheDocument()
    expect(screen.getByText(/Draft Research Plan/i)).toBeInTheDocument()
  })

  it('Feature: hitl-lecture-assistant, Property 24: Frontend sends feedback to backend', () => {
    // Property: For any user action and feedback, clicking submit should trigger callback
    fc.assert(
      fc.property(
        fc.constantFrom('Approve', 'More Sources', 'Emphasize Examples', 'Emphasize Ethics', 'Rework'),
        fc.string({ maxLength: 200 }),
        (action, feedback) => {
          const mockOnSubmit = vi.fn()
          const mockOnClose = vi.fn()
          
          const { container } = render(
            <HITLModal
              draftPlan="Test plan"
              claims={['claim1']}
              onSubmit={mockOnSubmit}
              onClose={mockOnClose}
            />
          )
          
          // Find and click the action button
          const actionButton = screen.getByText(new RegExp(action, 'i'))
          fireEvent.click(actionButton)
          
          // Find feedback textarea and enter text
          const textarea = container.querySelector('textarea')
          if (textarea) {
            fireEvent.change(textarea, { target: { value: feedback } })
          }
          
          // Click submit
          const submitButton = screen.getByText(/Submit & Continue/i)
          fireEvent.click(submitButton)
          
          // Property: onSubmit should be called with action and feedback
          expect(mockOnSubmit).toHaveBeenCalledWith(action, feedback)
        }
      ),
      { numRuns: 20 }
    )
  })
})
