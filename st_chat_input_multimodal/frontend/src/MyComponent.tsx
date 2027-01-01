import { FrontendRendererArgs } from "@streamlit/component-v2-lib"
import React, { useState, useCallback, KeyboardEvent, ChangeEvent } from "react"

import {
  DEFAULT_ACCEPTED_FILE_TYPES,
  DEFAULT_MAX_FILE_SIZE_MB,
  DEFAULT_MAX_RECORDING_TIME,
  KEYBOARD,
  DEFAULT_PLACEHOLDER,
  SEND_BUTTON_ICON,
  DEFAULT_VOICE_LANGUAGE,
  DEFAULT_VOICE_RECOGNITION_METHOD,
  FRAME_HEIGHT,
} from './constants'
import {
  ComponentArgs,
  ComponentResult,
  ErrorState,
  RawComponentArgs,
  TranscriptionRequest,
} from './types'
import { ErrorMessage } from './components/ErrorMessage'

import { useFileUpload } from './hooks/useFileUpload'
import { useVoiceRecording } from './hooks/useVoiceRecording'
import { useStyles } from './hooks/useStyles'

import { FilePreview } from './components/FilePreview'
import { FileUploadButton } from './components/FileUploadButton'
import { VoiceButton } from './components/VoiceButton'
import { TextInput } from './components/TextInput'

export type MyComponentStateShape = {
  submitted: ComponentResult
  transcription_request: TranscriptionRequest
}

export type MyComponentDataShape = RawComponentArgs

type MyComponentProps = {
  data: MyComponentDataShape
  setTriggerValue: FrontendRendererArgs<
    MyComponentStateShape,
    MyComponentDataShape
  >["setTriggerValue"]
}

const normalizeComponentArgs = (rawArgs: RawComponentArgs): ComponentArgs & {
  disabled: boolean
} => ({
  placeholder: rawArgs.placeholder,
  maxChars: rawArgs.max_chars ?? undefined,
  disabled: Boolean(rawArgs.disabled),
  acceptedFileTypes: rawArgs.accepted_file_types,
  maxFileSizeMb: rawArgs.max_file_size_mb,
  maxFiles: rawArgs.max_files,
  enableVoiceInput: rawArgs.enable_voice_input,
  voiceRecognitionMethod: rawArgs.voice_recognition_method,
  voiceLanguage: rawArgs.voice_language,
  maxRecordingTime: rawArgs.max_recording_time,
  transcriptionResult: rawArgs.transcription_result ?? undefined,
  transcriptionError: rawArgs.transcription_error ?? undefined,
  transcriptionFeedbackId: rawArgs.transcription_feedback_id ?? undefined,
})

/**
 * Multimodal Chat Input Component
 *
 * Provides text input, image upload, and voice input functionality
 * Adopts design aligned with Streamlit's standard theme
 */
function MultimodalChatInput({
  data,
  setTriggerValue,
}: MyComponentProps): React.ReactElement {
  const normalizedArgs = normalizeComponentArgs(data ?? {})
  const {
    placeholder = DEFAULT_PLACEHOLDER,
    maxChars,
    disabled,
    acceptedFileTypes = [...DEFAULT_ACCEPTED_FILE_TYPES],
    maxFileSizeMb = DEFAULT_MAX_FILE_SIZE_MB,
    maxFiles,
    enableVoiceInput = false,
    voiceRecognitionMethod = DEFAULT_VOICE_RECOGNITION_METHOD,
    voiceLanguage = DEFAULT_VOICE_LANGUAGE,
    maxRecordingTime = DEFAULT_MAX_RECORDING_TIME,
    transcriptionResult,
    transcriptionError,
    transcriptionFeedbackId,
  } = normalizedArgs

  const [inputText, setInputText] = useState<string>("")
  const [isFocused, setIsFocused] = useState<boolean>(false)
  const [error, setError] = useState<ErrorState | null>(null)
  const [textAreaHeight, setTextAreaHeight] = useState<number>(FRAME_HEIGHT.minTextArea)

  const clearError = useCallback(() => {
    setError(null)
  }, [])

  const handleError = useCallback((nextError: ErrorState) => {
    setError(nextError)
  }, [])

  const handleVoiceTextUpdate = useCallback((text: string) => {
    clearError()
    setInputText(prev => {
      const nextText = prev + text
      if (maxChars && nextText.length > maxChars) {
        return nextText.slice(0, maxChars)
      }
      return nextText
    })
  }, [clearError, maxChars])

  const handleTranscriptionRequest = useCallback((request: TranscriptionRequest) => {
    setTriggerValue("transcription_request", request)
  }, [setTriggerValue])

  const {
    uploadedFiles,
    isDragOver,
    fileInputRef,
    handleFileButtonClick,
    handleFileChange,
    handleDragOver,
    handleDragLeave,
    handleDrop,
    handlePaste,
    handleRemoveFile,
    clearFiles
  } = useFileUpload({
    acceptedFileTypes,
    maxFileSizeMb,
    maxFiles,
    onError: handleError,
    onClearError: clearError,
  })

  const voiceHook = useVoiceRecording({
    voiceRecognitionMethod,
    voiceLanguage,
    maxRecordingTime,
    transcriptionResult,
    transcriptionError,
    transcriptionFeedbackId,
    onTextUpdate: handleVoiceTextUpdate,
    onError: handleError,
    onClearError: clearError,
    onTranscriptionRequest: handleTranscriptionRequest,
  })
  const hasContent = inputText.trim().length > 0 || uploadedFiles.length > 0
  const isSubmitDisabled =
    !hasContent || disabled || voiceHook.isRecording || voiceHook.isTranscribing

  const getStyles = useStyles({
    isFocused,
    isDragOver,
    isRecording: voiceHook.isRecording,
    isTranscribing: voiceHook.isTranscribing,
    hasContent,
    disabled,
    uploadedFilesLength: uploadedFiles.length
  })

  const styles = getStyles() || {}

  const handleTextAreaHeightChange = useCallback((height: number) => {
    setTextAreaHeight(height)
  }, [])

  const handleInputChange = useCallback((e: ChangeEvent<HTMLTextAreaElement>) => {
    const value = e.target.value

    if (maxChars && value.length > maxChars) {
      return
    }

    clearError()
    setInputText(value)
  }, [clearError, maxChars])

  const handleSubmit = useCallback(() => {
    if (isSubmitDisabled) return

    const result: ComponentResult = {
      text: inputText.trim(),
      files: uploadedFiles,
      audio_metadata: voiceHook.audioMetadata,
      _timestamp: Date.now(),
    }

    setTriggerValue("submitted", result)

    setInputText("")
    clearFiles()
    clearError()
    voiceHook.clearAudioMetadata()
    setTextAreaHeight(FRAME_HEIGHT.minTextArea)
  }, [
    inputText,
    uploadedFiles,
    voiceHook.audioMetadata,
    isSubmitDisabled,
    clearError,
    clearFiles,
    voiceHook.clearAudioMetadata,
    setTriggerValue,
  ])

  const handleKeyDown = useCallback((e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.nativeEvent.isComposing || e.keyCode === KEYBOARD.compositionEventKeyCode) {
      return
    }
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }, [handleSubmit])

  const handleFocus = useCallback(() => setIsFocused(true), [])
  const handleBlur = useCallback(() => setIsFocused(false), [])

  const getPlaceholder = (): string => {
    if (voiceHook.isRecording) return "Recording..."
    if (voiceHook.isTranscribing) return "Transcribing..."
    return placeholder
  }

  return (
    <div style={styles.outerContainer}>
      <ErrorMessage error={error} onDismiss={clearError} />

      <FilePreview
        files={uploadedFiles}
        onRemoveFile={handleRemoveFile}
        styles={{
          filePreviewContainer: styles.filePreviewContainer,
          filePreview: styles.filePreview,
          fileThumbnail: styles.fileThumbnail,
          fileInfo: styles.fileInfo,
          fileName: styles.fileName,
          fileSize: styles.fileSize,
          removeButton: styles.removeButton
        }}
      />

      <div
        style={{
          ...styles.container,
          minHeight: Math.max(
            FRAME_HEIGHT.base,
            Math.min(textAreaHeight, FRAME_HEIGHT.maxTextArea)
          ),
        }}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept={acceptedFileTypes.map((type: string) => `.${type}`).join(',')}
          onChange={handleFileChange}
          style={styles.hiddenFileInput}
        />

        <FileUploadButton
          onFileButtonClick={handleFileButtonClick}
          disabled={disabled}
          style={styles.addButton}
        />

        {enableVoiceInput && (
          <VoiceButton
            isRecording={voiceHook.isRecording}
            isTranscribing={voiceHook.isTranscribing}
            onVoiceButtonClick={voiceHook.handleVoiceButtonClick}
            disabled={disabled}
            styles={{
              voiceButton: styles.voiceButton
            }}
          />
        )}

        {enableVoiceInput && voiceHook.isRecording && (
          <span style={styles.recordingStatus} aria-live="polite">
            {voiceHook.formatRecordingTime()}
          </span>
        )}

        <TextInput
          value={inputText}
          onChange={handleInputChange}
          onKeyDown={handleKeyDown}
          onFocus={handleFocus}
          onBlur={handleBlur}
          onPaste={handlePaste}
          placeholder={getPlaceholder()}
          disabled={disabled || voiceHook.isRecording || voiceHook.isTranscribing}
          maxChars={maxChars}
          style={styles.textArea}
          wrapperStyle={styles.textAreaWrapper}
          counterStyle={styles.charCounter}
          onHeightChange={handleTextAreaHeightChange}
        />

        <button
          onClick={handleSubmit}
          disabled={isSubmitDisabled}
          style={styles.sendButton}
          title="Send (Enter)"
        >
          <svg
            width={SEND_BUTTON_ICON.size}
            height={SEND_BUTTON_ICON.size}
            viewBox={SEND_BUTTON_ICON.viewBox}
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <path
              d="M2 2L14 8L2 14V9.5L10 8L2 6.5V2Z"
              fill="currentColor"
            />
          </svg>
        </button>

        <div style={styles.dragOverlay}>
          📎 Drop files here
        </div>
      </div>
    </div>
  )
}

export default MultimodalChatInput
