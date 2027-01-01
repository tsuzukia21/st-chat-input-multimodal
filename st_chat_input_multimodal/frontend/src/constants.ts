import type { VoiceRecognitionMethod } from './types'

export const DEFAULT_PLACEHOLDER = 'Type a message... (Ctrl+V to paste images)'
export const DEFAULT_ACCEPTED_FILE_TYPES = ['jpg', 'jpeg', 'png', 'gif', 'webp'] as const
export const DEFAULT_MAX_FILE_SIZE_MB = 10
export const DEFAULT_MAX_RECORDING_TIME = 60
export const DEFAULT_VOICE_LANGUAGE = 'ja-JP'
export const DEFAULT_VOICE_RECOGNITION_METHOD: VoiceRecognitionMethod = 'web_speech'

export const FRAME_HEIGHT = {
  base: 40,
  minTextArea: 46,
  maxTextArea: 320,
  filePreviewItem: 45,
  filePreviewOffset: 10,
  maxFrame: 400,
  updateThreshold: 5,
  debounceMs: 100,
  resetDelayMs: 150,
} as const

export const KEYBOARD = {
  compositionEventKeyCode: 229,
} as const

export const SEND_BUTTON_ICON = {
  size: 25,
  viewBox: '0 0 16 16',
} as const

export const UI_LAYOUT = {
  outerContainerPadding: '12px 16px',
  outerContainerGap: '8px',
  outerContainerMinHeight: '48px',
  filePreviewGap: '8px',
  filePreviewBorderRadius: '8px',
  filePreviewPadding: '8px',
  filePreviewFontSize: '12px',
  fileInfoGap: '2px',
  fileNameMaxWidth: '200px',
  fileSizeFontSize: '11px',
  fileThumbnailSize: '40px',
  fileThumbnailRadius: '6px',
  zeroSpacing: '0px',
  controlBorderRadius: '24px',
  controlMargin: '4px',
  controlFontSize: '16px',
  circleBorderRadius: '50%',
  removeButtonSize: '28px',
  removeButtonPadding: '4px',
  recordingStatusFontSize: '12px',
  recordingStatusPadding: '0 8px 0 2px',
  textAreaPadding: '12px 16px',
  textAreaPaddingWithCounter: '12px 16px 22px',
  textAreaFontSize: '16px',
  textAreaLineHeight: '1.5',
  charCounterRight: '12px',
  charCounterBottom: '6px',
  dragOverlayFontSize: '14px',
  fullWidth: '100%',
} as const

export const UI_STYLE = {
  transition: 'all 0.2s ease',
  backgroundTransition: 'background-color 0.2s ease',
  removeButtonLineHeight: '1',
  mediumFontWeight: 500,
  busyOpacity: 0.6,
} as const

export const RECORDING_TIMER_INTERVAL_MS = 1000
export const TRANSCRIPTION_TIMEOUT_MS = 60_000
