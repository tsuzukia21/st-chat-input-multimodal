import { useCallback } from 'react'
import { FRAME_HEIGHT, UI_LAYOUT, UI_STYLE } from '../constants'

interface StyleOptions {
  isFocused: boolean
  isDragOver: boolean
  isRecording: boolean
  isTranscribing: boolean
  hasContent: boolean
  disabled: boolean
  uploadedFilesLength: number
}

const PRIMARY_COLOR = 'var(--st-primary-color)'
const BACKGROUND_COLOR = 'var(--st-background-color)'
const SECONDARY_BACKGROUND_COLOR = 'var(--st-secondary-background-color)'
const TEXT_COLOR = 'var(--st-text-color)'
const BORDER_COLOR = 'var(--st-border-color, rgba(49, 51, 63, 0.2))'
const FONT_FAMILY = 'var(--st-font, sans-serif)'

export const useStyles = (options: StyleOptions) => {
  return useCallback((): Record<string, React.CSSProperties> => {
    const {
      isFocused,
      isDragOver,
      isRecording,
      isTranscribing,
      hasContent,
      disabled,
      uploadedFilesLength
    } = options

    return {
      outerContainer: {
        width: UI_LAYOUT.fullWidth,
        backgroundColor: BACKGROUND_COLOR,
        padding: UI_LAYOUT.outerContainerPadding,
        display: 'flex',
        flexDirection: 'column',
        gap: UI_LAYOUT.outerContainerGap,
        minHeight: UI_LAYOUT.outerContainerMinHeight,
      } as React.CSSProperties,

      filePreviewContainer: {
        marginBottom: uploadedFilesLength > 0 ? UI_LAYOUT.filePreviewGap : UI_LAYOUT.zeroSpacing,
        display: 'flex',
        flexWrap: 'wrap' as const,
        gap: UI_LAYOUT.filePreviewGap,
      } as React.CSSProperties,

      filePreview: {
        display: 'flex',
        alignItems: 'center',
        backgroundColor: SECONDARY_BACKGROUND_COLOR,
        border: `1px solid ${BORDER_COLOR}`,
        borderRadius: UI_LAYOUT.filePreviewBorderRadius,
        padding: UI_LAYOUT.filePreviewPadding,
        fontSize: UI_LAYOUT.filePreviewFontSize,
        color: TEXT_COLOR,
        gap: UI_LAYOUT.filePreviewGap,
        minHeight: '56px',
      } as React.CSSProperties,

      fileThumbnail: {
        width: UI_LAYOUT.fileThumbnailSize,
        height: UI_LAYOUT.fileThumbnailSize,
        objectFit: 'cover' as const,
        borderRadius: UI_LAYOUT.fileThumbnailRadius,
        flexShrink: 0,
        backgroundColor: BACKGROUND_COLOR,
      } as React.CSSProperties,

      fileInfo: {
        display: 'flex',
        flexDirection: 'column' as const,
        gap: UI_LAYOUT.fileInfoGap,
      } as React.CSSProperties,

      fileName: {
        fontWeight: UI_STYLE.mediumFontWeight,
        maxWidth: UI_LAYOUT.fileNameMaxWidth,
        overflow: 'hidden',
        textOverflow: 'ellipsis',
        whiteSpace: 'nowrap' as const,
      } as React.CSSProperties,

      fileSize: {
        color: 'var(--st-gray-text-color, #9ca3af)',
        fontSize: UI_LAYOUT.fileSizeFontSize,
      } as React.CSSProperties,

      removeButton: {
        background: 'none',
        border: 'none',
        color: 'var(--st-red-color, #ef4444)',
        cursor: 'pointer',
        fontSize: UI_LAYOUT.controlFontSize,
        lineHeight: UI_STYLE.removeButtonLineHeight,
        padding: UI_LAYOUT.removeButtonPadding,
        borderRadius: UI_LAYOUT.circleBorderRadius,
        width: UI_LAYOUT.removeButtonSize,
        height: UI_LAYOUT.removeButtonSize,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        flexShrink: 0,
        transition: UI_STYLE.backgroundTransition,
      } as React.CSSProperties,

      container: {
        display: 'flex',
        alignItems: 'flex-start',
        gap: UI_LAYOUT.zeroSpacing,
        padding: UI_LAYOUT.zeroSpacing,
        backgroundColor: isDragOver
          ? 'color-mix(in srgb, var(--st-primary-color) 12%, transparent)'
          : SECONDARY_BACKGROUND_COLOR,
        borderRadius: UI_LAYOUT.controlBorderRadius,
        border: `2px solid ${isDragOver || isFocused ? PRIMARY_COLOR : BORDER_COLOR}`,
        transition: UI_STYLE.transition,
        fontFamily: FONT_FAMILY,
        minHeight: UI_LAYOUT.outerContainerMinHeight,
        position: 'relative',
        width: UI_LAYOUT.fullWidth,
      } as React.CSSProperties,

      addButton: {
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        width: `${FRAME_HEIGHT.base}px`,
        height: `${FRAME_HEIGHT.base}px`,
        backgroundColor: 'transparent',
        color: TEXT_COLOR,
        border: 'none',
        borderRadius: UI_LAYOUT.circleBorderRadius,
        cursor: 'pointer',
        transition: UI_STYLE.transition,
        marginLeft: UI_LAYOUT.controlMargin,
        marginTop: UI_LAYOUT.controlMargin,
        fontSize: UI_LAYOUT.controlFontSize,
        outline: 'none',
        alignSelf: 'flex-start',
        flexShrink: 0,
      } as React.CSSProperties,

      voiceButton: {
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        width: `${FRAME_HEIGHT.base}px`,
        height: `${FRAME_HEIGHT.base}px`,
        backgroundColor: isRecording ? 'var(--st-red-color, #ef4444)' : 'transparent',
        color: isRecording
          ? '#ffffff'
          : (isTranscribing ? 'var(--st-orange-color, #f59e0b)' : TEXT_COLOR),
        border: 'none',
        borderRadius: UI_LAYOUT.circleBorderRadius,
        cursor: disabled || isTranscribing ? 'not-allowed' : 'pointer',
        transition: UI_STYLE.transition,
        fontSize: UI_LAYOUT.controlFontSize,
        outline: 'none',
        marginTop: UI_LAYOUT.controlMargin,
        alignSelf: 'flex-start',
        flexShrink: 0,
      } as React.CSSProperties,

      recordingStatus: {
        display: 'flex',
        alignItems: 'center',
        height: `${FRAME_HEIGHT.base}px`,
        marginTop: UI_LAYOUT.controlMargin,
        padding: UI_LAYOUT.recordingStatusPadding,
        fontSize: UI_LAYOUT.recordingStatusFontSize,
        fontVariantNumeric: 'tabular-nums',
        color: 'var(--st-red-color, #ef4444)',
        whiteSpace: 'nowrap' as const,
        flexShrink: 0,
        alignSelf: 'flex-start',
      } as React.CSSProperties,

      textAreaWrapper: {
        position: 'relative',
        flex: 1,
        minWidth: 0,
        display: 'flex',
      } as React.CSSProperties,

      textArea: {
        flex: 1,
        width: UI_LAYOUT.fullWidth,
        minHeight: `${FRAME_HEIGHT.minTextArea}px`,
        maxHeight: `${FRAME_HEIGHT.maxTextArea}px`,
        padding: UI_LAYOUT.textAreaPadding,
        border: 'none',
        outline: 'none',
        resize: 'none' as const,
        fontSize: UI_LAYOUT.textAreaFontSize,
        lineHeight: UI_LAYOUT.textAreaLineHeight,
        backgroundColor: 'transparent',
        color: TEXT_COLOR,
        fontFamily: 'inherit',
        borderRadius: UI_LAYOUT.controlBorderRadius,
        opacity: isRecording || isTranscribing ? UI_STYLE.busyOpacity : 1,
        wordWrap: 'break-word',
        overflowWrap: 'break-word',
        whiteSpace: 'pre-wrap',
        boxSizing: 'border-box',
      } as React.CSSProperties,

      sendButton: {
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        width: `${FRAME_HEIGHT.base}px`,
        height: `${FRAME_HEIGHT.base}px`,
        backgroundColor: 'transparent',
        color: hasContent && !isRecording && !isTranscribing
          ? PRIMARY_COLOR
          : 'color-mix(in srgb, var(--st-text-color) 40%, transparent)',
        border: 'none',
        borderRadius: UI_LAYOUT.circleBorderRadius,
        cursor: hasContent && !disabled && !isRecording && !isTranscribing ? 'pointer' : 'not-allowed',
        transition: UI_STYLE.transition,
        marginRight: UI_LAYOUT.controlMargin,
        marginTop: UI_LAYOUT.controlMargin,
        fontSize: UI_LAYOUT.controlFontSize,
        alignSelf: 'flex-start',
        flexShrink: 0,
      } as React.CSSProperties,

      charCounter: {
        position: 'absolute',
        right: UI_LAYOUT.charCounterRight,
        bottom: UI_LAYOUT.charCounterBottom,
        fontSize: UI_LAYOUT.filePreviewFontSize,
        color: 'var(--st-gray-text-color, #9ca3af)',
        lineHeight: 1,
        pointerEvents: 'none',
      } as React.CSSProperties,

      hiddenFileInput: {
        display: 'none',
      } as React.CSSProperties,

      dragOverlay: {
        position: 'absolute',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: 'color-mix(in srgb, var(--st-primary-color) 6%, transparent)',
        borderRadius: UI_LAYOUT.controlBorderRadius,
        display: isDragOver ? 'flex' : 'none',
        alignItems: 'center',
        justifyContent: 'center',
        fontSize: UI_LAYOUT.dragOverlayFontSize,
        color: PRIMARY_COLOR,
        fontWeight: UI_STYLE.mediumFontWeight,
        pointerEvents: 'none',
      } as React.CSSProperties,
    }
  }, [options])
}
