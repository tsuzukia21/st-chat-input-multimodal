import React from 'react'

interface VoiceButtonProps {
  isRecording: boolean
  isTranscribing: boolean
  onVoiceButtonClick: () => void
  disabled: boolean
  styles: {
    voiceButton: React.CSSProperties
  }
}

export const VoiceButton: React.FC<VoiceButtonProps> = ({
  isRecording,
  isTranscribing,
  onVoiceButtonClick,
  disabled,
  styles
}) => {
  return (
    <button
      onClick={onVoiceButtonClick}
      style={styles.voiceButton}
      title={isRecording ? "Stop recording" : (isTranscribing ? "Transcribing..." : "Voice input")}
      aria-label={isRecording ? "Stop recording" : (isTranscribing ? "Transcribing" : "Voice input")}
      disabled={disabled || isTranscribing}
    >
      {isRecording ? (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <rect x="6" y="6" width="12" height="12" rx="2"/>
        </svg>
      ) : isTranscribing ? (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <circle
            cx="12"
            cy="12"
            r="8"
            stroke="currentColor"
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeDasharray="36 16"
          >
            <animateTransform
              attributeName="transform"
              type="rotate"
              from="0 12 12"
              to="360 12 12"
              dur="0.8s"
              repeatCount="indefinite"
            />
          </circle>
        </svg>
      ) : (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M12 2c-1.1 0-2 .9-2 2v6c0 1.1.9 2 2 2s2-.9 2-2V4c0-1.1-.9-2-2-2zm0 14c-3.31 0-6-2.69-6-6h-2c0 4.42 3.58 8 8 8s8-3.58 8-8h-2c0 3.31-2.69 6-6 6z"/>
        </svg>
      )}
    </button>
  )
}
