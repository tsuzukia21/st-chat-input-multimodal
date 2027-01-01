import React from 'react'
import type { ErrorState } from '../types'

interface ErrorMessageProps {
  error: ErrorState | null
  onDismiss?: () => void
}

export const ErrorMessage: React.FC<ErrorMessageProps> = ({
  error,
  onDismiss,
}) => {
  if (!error?.message) {
    return null
  }

  const isWarning = error.type === 'warning'
  const accentColor = isWarning
    ? 'var(--st-orange-color, #f59e0b)'
    : 'var(--st-red-color, #ef4444)'

  return (
    <div
      role="alert"
      style={{
        display: 'flex',
        alignItems: 'flex-start',
        justifyContent: 'space-between',
        gap: '12px',
        padding: '10px 12px',
        borderRadius: '8px',
        border: `1px solid ${accentColor}`,
        backgroundColor: `color-mix(in srgb, ${accentColor} 14%, var(--st-background-color, #ffffff))`,
        color: 'var(--st-text-color, inherit)',
        fontSize: '14px',
      }}
    >
      <span>{error.message}</span>
      {onDismiss ? (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss error"
          style={{
            border: 'none',
            background: 'transparent',
            color: 'inherit',
            cursor: 'pointer',
            fontSize: '18px',
            lineHeight: 1,
            padding: '2px 4px',
            minWidth: '28px',
            minHeight: '28px',
          }}
        >
          ×
        </button>
      ) : null}
    </div>
  )
}
