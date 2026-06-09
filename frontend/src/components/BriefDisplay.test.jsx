/**
 * Property-based tests for BriefDisplay component
 * Feature: hitl-lecture-assistant, Property 23
 */

import { describe, it, expect } from 'vitest'
import { render } from '@testing-library/react'
import fc from 'fast-check'
import BriefDisplay from './BriefDisplay'

describe('BriefDisplay Component', () => {
  it('Feature: hitl-lecture-assistant, Property 23: Frontend displays final brief', () => {
    // Property: For any completed workflow, when final brief is available, it should be rendered
    fc.assert(
      fc.property(
        fc.record({
          title: fc.string({ minLength: 1, maxLength: 100 }),
          introduction: fc.string({ minLength: 10, maxLength: 200 }),
          summary: fc.string({ minLength: 10, maxLength: 200 }),
          key_findings: fc.array(fc.string({ minLength: 10, maxLength: 100 }), { minLength: 3, maxLength: 6 }),
          risks: fc.array(fc.string({ minLength: 10, maxLength: 100 }), { minLength: 3, maxLength: 3 }),
          further_reading: fc.array(fc.string({ minLength: 10, maxLength: 100 }), { minLength: 5, maxLength: 8 })
        }),
        (brief) => {
          const { container } = render(<BriefDisplay brief={brief} />)
          
          // Property: All sections should be rendered
          expect(container.textContent).toContain(brief.title)
          expect(container.textContent).toContain(brief.introduction)
          expect(container.textContent).toContain(brief.summary)
          
          // Property: Key findings should be displayed
          brief.key_findings.forEach(finding => {
            expect(container.textContent).toContain(finding)
          })
          
          // Property: Risks should be displayed
          brief.risks.forEach(risk => {
            expect(container.textContent).toContain(risk)
          })
          
          // Property: Further reading should be displayed
          brief.further_reading.forEach(reading => {
            expect(container.textContent).toContain(reading)
          })
        }
      ),
      { numRuns: 30 }
    )
  })

  it('returns null when no brief provided', () => {
    const { container } = render(<BriefDisplay brief={null} />)
    expect(container.firstChild).toBeNull()
  })
})
