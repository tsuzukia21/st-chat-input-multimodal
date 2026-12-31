import base64
import binascii
import hashlib
import logging
import os
import time
from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st
import streamlit.components.v1 as components

# Create a _RELEASE constant. We'll set this to False while we're developing
# the component, and True when we're ready to package and distribute it.
# (This is, of course, optional - there are innumerable ways to manage your
# release process.)
_RELEASE = True

_DEFAULT_ACCEPTED_FILE_TYPES = ["jpg", "jpeg", "png", "gif", "webp"]
_DEFAULT_MAX_FILES = 5
_MAX_FILE_SIZE_MB_LIMIT = 20
_MAX_FILES_LIMIT = 10
_MAX_CHARS_LIMIT = 100_000
_MAX_TOTAL_UPLOAD_BYTES = 15 * 1024 * 1024
_MIN_RECORDING_TIME = 1
_MAX_RECORDING_TIME = 300
_AUDIO_BYTES_PER_SECOND_LIMIT = 64 * 1024
_MIN_AUDIO_SIZE_LIMIT_BYTES = 1024 * 1024
_MAX_DATA_URL_HEADER_LENGTH = 256
_MAX_FILE_NAME_LENGTH = 255
_UNSAFE_FILE_NAME_CHARS = set('<>:"|?*')
_TRANSCRIPTION_REQUEST_TYPE = "transcription_request"
_VALID_VOICE_RECOGNITION_METHODS = {"web_speech", "openai_whisper"}
_IMAGE_MIME_TYPE_BY_FILE_TYPE = {
    "jpeg": "image/jpeg",
    "png": "image/png",
    "gif": "image/gif",
    "webp": "image/webp",
}
_AUDIO_FILENAME_BY_MIME_TYPE = {
    "audio/mp4": "recording.m4a",
    "audio/mpeg": "recording.mp3",
    "audio/ogg": "recording.ogg",
    "audio/wav": "recording.wav",
    "audio/webm": "recording.webm",
    "audio/x-m4a": "recording.m4a",
    "audio/x-wav": "recording.wav",
}
_AUDIO_MIME_TYPE_ALIASES = {
    "audio/m4a": "audio/mp4",
    "audio/mp3": "audio/mpeg",
    "audio/wave": "audio/wav",
    "audio/x-m4a": "audio/mp4",
    "audio/x-wav": "audio/wav",
}
_TRANSCRIPTION_NOT_AVAILABLE_MESSAGE = (
    "Voice transcription is not available in this app."
)
_TRANSCRIPTION_INVALID_AUDIO_MESSAGE = (
    "Recorded audio could not be processed. Please try recording again."
)
_TRANSCRIPTION_TEMPORARY_FAILURE_MESSAGE = (
    "Voice transcription is temporarily unavailable. Please try again."
)
_TRANSCRIPTION_FALLBACK_MESSAGE = "Voice transcription failed. Please try again."
_TRANSCRIPTION_RATE_LIMIT_MESSAGE = (
    "Voice transcription is temporarily limited. Please wait and try again."
)
_INVALID_SUBMISSION_MESSAGE = (
    "The message could not be sent. Check the text length and attached files."
)
_TRANSCRIPTION_MIN_INTERVAL_SECONDS = 2.0
_TRANSCRIPTION_MAX_REQUESTS_PER_SESSION = 30
_TRANSCRIPTION_INVALID_AUDIO_STATUS_CODES = {400, 413, 415, 422}
_TRANSCRIPTION_NOT_AVAILABLE_STATUS_CODES = {401, 403, 404}
_TRANSCRIPTION_TEMPORARY_STATUS_CODES = {408, 409, 429}

_LOGGER = logging.getLogger(__name__)

# Declare a Streamlit component. `declare_component` returns a function
# that is used to create instances of the component. We're naming this
# function "_component_func", with an underscore prefix, because we don't want
# to expose it directly to users. Instead, we'll create a custom wrapper
# function, below, that will serve as our component's public API.

# It's worth noting that this call will import `my_component.frontend.build`,
# so you'll need to have the component built first.

if not _RELEASE:
    _component_func = components.declare_component(
        "st_chat_input_multimodal",
        url="http://localhost:3000",
    )
else:
    # When we're distributing a production version of the component, we'll
    # replace the `url` param with `path`, and point it to to the component's
    # build directory:
    parent_dir = os.path.dirname(os.path.abspath(__file__))
    build_dir = os.path.join(parent_dir, "frontend/build")
    _component_func = components.declare_component(
        "st_chat_input_multimodal", path=build_dir
    )


def _build_session_state_key(key: str, suffix: str) -> str:
    return f"_st_chat_input_multimodal_{suffix}_{key}"


def _get_bottom_container() -> Any:
    bottom_container = getattr(st, "bottom", None)
    if bottom_container is not None:
        return bottom_container
    return st._bottom


def _get_transcription_request(value: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(value, dict):
        return None

    if value.get("type") != _TRANSCRIPTION_REQUEST_TYPE:
        return None

    return value


def _get_transcription_request_fingerprint(request: Dict[str, Any]) -> str:
    request_id = str(request.get("request_id", "")).strip()
    if request_id:
        return request_id

    audio_data = request.get("audio_data")
    if not isinstance(audio_data, str) or not audio_data:
        return hashlib.sha256(repr(request).encode("utf-8")).hexdigest()

    return hashlib.sha256(audio_data.encode("utf-8")).hexdigest()


def _get_max_audio_size_bytes(max_recording_time: int) -> int:
    return max(
        _MIN_AUDIO_SIZE_LIMIT_BYTES,
        max_recording_time * _AUDIO_BYTES_PER_SECOND_LIMIT,
    )


def _get_base64_payload(data: str) -> Tuple[str, Optional[str]]:
    if not data.startswith("data:"):
        return data, None

    header, separator, encoded_data = data.partition(",")
    if not separator or not encoded_data or len(header) > _MAX_DATA_URL_HEADER_LENGTH:
        raise ValueError("data URL is invalid")

    metadata = header[5:].split(";")
    if not metadata or "base64" not in {item.lower() for item in metadata[1:]}:
        raise ValueError("data URL is invalid")

    return encoded_data, metadata[0].lower() or None


def _decode_base64_data(data: str, max_size_bytes: int) -> Tuple[bytes, Optional[str]]:
    max_encoded_length = ((max_size_bytes + 2) // 3) * 4
    if len(data) > max_encoded_length + _MAX_DATA_URL_HEADER_LENGTH:
        raise ValueError("encoded data exceeds the size limit")

    encoded_data, mime_type = _get_base64_payload(data)
    if len(encoded_data) > max_encoded_length:
        raise ValueError("encoded data exceeds the size limit")

    try:
        decoded_data = base64.b64decode(encoded_data, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError("encoded data is invalid") from exc

    if len(decoded_data) > max_size_bytes:
        raise ValueError("decoded data exceeds the size limit")

    return decoded_data, mime_type


def _build_data_url(mime_type: str, data: bytes) -> str:
    encoded_data = base64.b64encode(data).decode("ascii")
    return f"data:{mime_type};base64,{encoded_data}"


def _normalize_audio_mime_type(mime_type: Optional[str]) -> Optional[str]:
    if not mime_type:
        return None

    normalized_mime_type = mime_type.split(";", 1)[0].strip().lower()
    canonical_mime_type = _AUDIO_MIME_TYPE_ALIASES.get(
        normalized_mime_type, normalized_mime_type
    )
    if canonical_mime_type in {
        "audio/mp4",
        "audio/mpeg",
        "audio/ogg",
        "audio/wav",
        "audio/webm",
    }:
        return canonical_mime_type
    return None


def _detect_audio_mime_type(data: bytes) -> Optional[str]:
    if data.startswith(b"\x1a\x45\xdf\xa3"):
        return "audio/webm"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "audio/wav"
    if data.startswith(b"OggS"):
        return "audio/ogg"
    if len(data) >= 8 and data[4:8] == b"ftyp":
        return "audio/mp4"
    if data.startswith(b"ID3") or (
        len(data) >= 2 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0
    ):
        return "audio/mpeg"
    return None


def _decode_audio_data(
    audio_data: str,
    max_size_bytes: int = _MAX_RECORDING_TIME * _AUDIO_BYTES_PER_SECOND_LIMIT,
) -> Tuple[bytes, str]:
    if not isinstance(audio_data, str) or not audio_data:
        raise ValueError("audio_data is required for transcription")

    try:
        audio_bytes, mime_type = _decode_base64_data(audio_data, max_size_bytes)
    except ValueError as exc:
        raise ValueError("audio_data is invalid") from exc

    detected_mime_type = _detect_audio_mime_type(audio_bytes)
    declared_mime_type = _normalize_audio_mime_type(mime_type)
    if detected_mime_type is None:
        raise ValueError("audio_data is invalid")
    if mime_type is not None and declared_mime_type != detected_mime_type:
        raise ValueError("audio_data is invalid")

    return audio_bytes, detected_mime_type


def _transcribe_audio(
    audio_data: str,
    language: str,
    openai_api_key: str,
    max_recording_time: int,
) -> str:
    from openai import OpenAI

    audio_bytes, mime_type = _decode_audio_data(
        audio_data,
        max_size_bytes=_get_max_audio_size_bytes(max_recording_time),
    )
    audio_buffer = BytesIO(audio_bytes)
    audio_buffer.name = _AUDIO_FILENAME_BY_MIME_TYPE.get(mime_type, "recording.webm")

    language_code = language.split("-")[0].strip() if language else ""
    client = OpenAI(api_key=openai_api_key)
    response = client.audio.transcriptions.create(
        model="whisper-1",
        file=audio_buffer,
        language=language_code if language_code else None,  # type: ignore[arg-type]
    )

    return response.text.strip()


def _get_transcription_error_message(exc: Exception) -> str:
    if isinstance(exc, ValueError):
        return _TRANSCRIPTION_INVALID_AUDIO_MESSAGE

    if isinstance(exc, (ImportError, ModuleNotFoundError)):
        return _TRANSCRIPTION_NOT_AVAILABLE_MESSAGE

    status_code = getattr(exc, "status_code", None)
    if status_code in _TRANSCRIPTION_INVALID_AUDIO_STATUS_CODES:
        return _TRANSCRIPTION_INVALID_AUDIO_MESSAGE

    if status_code in _TRANSCRIPTION_NOT_AVAILABLE_STATUS_CODES:
        return _TRANSCRIPTION_NOT_AVAILABLE_MESSAGE

    if status_code in _TRANSCRIPTION_TEMPORARY_STATUS_CODES:
        return _TRANSCRIPTION_TEMPORARY_FAILURE_MESSAGE

    if isinstance(status_code, int) and status_code >= 500:
        return _TRANSCRIPTION_TEMPORARY_FAILURE_MESSAGE

    if isinstance(exc, (ConnectionError, TimeoutError, OSError)):
        return _TRANSCRIPTION_TEMPORARY_FAILURE_MESSAGE

    return _TRANSCRIPTION_FALLBACK_MESSAGE


def _is_transcription_rate_limited(
    *,
    now: float,
    last_request_at: Optional[float],
    request_count: int,
) -> bool:
    if request_count >= _TRANSCRIPTION_MAX_REQUESTS_PER_SESSION:
        return True
    if (
        last_request_at is not None
        and now - last_request_at < _TRANSCRIPTION_MIN_INTERVAL_SECONDS
    ):
        return True
    return False


def _set_transcription_feedback(
    *,
    processed_request_key: str,
    request_fingerprint: str,
    transcription_result_key: str,
    transcription_error_key: str,
    transcription_feedback_id_key: str,
    transcription_result: Optional[str] = None,
    transcription_error: Optional[str] = None,
) -> None:
    st.session_state[processed_request_key] = request_fingerprint
    st.session_state[transcription_feedback_id_key] = request_fingerprint

    if transcription_result is None:
        st.session_state.pop(transcription_result_key, None)
    else:
        st.session_state[transcription_result_key] = transcription_result

    if transcription_error is None:
        st.session_state.pop(transcription_error_key, None)
    else:
        st.session_state[transcription_error_key] = transcription_error


def _is_positive_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _validate_component_parameters(
    max_chars: Optional[int],
    max_file_size_mb: int,
    max_files: int,
    max_recording_time: int,
    voice_recognition_method: str,
) -> None:
    if max_chars is not None and (
        not _is_positive_integer(max_chars) or max_chars > _MAX_CHARS_LIMIT
    ):
        raise ValueError("max_chars must be a positive integer up to 100000")

    if (
        not _is_positive_integer(max_file_size_mb)
        or max_file_size_mb > _MAX_FILE_SIZE_MB_LIMIT
    ):
        raise ValueError("max_file_size_mb must be a positive integer up to 20")

    if not _is_positive_integer(max_files) or max_files > _MAX_FILES_LIMIT:
        raise ValueError("max_files must be a positive integer up to 10")

    if (
        not isinstance(max_recording_time, int)
        or isinstance(max_recording_time, bool)
        or not _MIN_RECORDING_TIME <= max_recording_time <= _MAX_RECORDING_TIME
    ):
        raise ValueError("max_recording_time must be between 1 and 300")

    if (
        not isinstance(voice_recognition_method, str)
        or voice_recognition_method not in _VALID_VOICE_RECOGNITION_METHODS
    ):
        raise ValueError(
            "voice_recognition_method must be 'web_speech' or 'openai_whisper'"
        )


def _sanitize_file_name(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not value:
        return None

    basename = value.replace("\\", "/").rsplit("/", 1)[-1]
    sanitized = "".join(
        character
        for character in basename
        if character.isprintable() and character not in _UNSAFE_FILE_NAME_CHARS
    ).strip(" .")
    if not sanitized or len(sanitized) > _MAX_FILE_NAME_LENGTH:
        return None
    return sanitized


def _normalize_image_file_type(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None

    normalized_value = value.strip().lower()
    if normalized_value in {"jpg", "jpeg"}:
        return "jpeg"
    if normalized_value in {"png", "gif", "webp"}:
        return normalized_value
    return None


def _detect_image_file_type(data: bytes) -> Optional[str]:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def _validate_file_data(
    value: Any,
    *,
    accepted_file_types: List[str],
    max_file_size_bytes: int,
) -> Optional[Dict[str, Any]]:
    if not isinstance(value, dict):
        return None

    name = _sanitize_file_name(value.get("name"))
    mime_type = value.get("type")
    declared_size = value.get("size")
    encoded_data = value.get("data")
    if (
        name is None
        or not isinstance(mime_type, str)
        or not isinstance(declared_size, int)
        or isinstance(declared_size, bool)
        or declared_size < 0
        or declared_size > max_file_size_bytes
        or not isinstance(encoded_data, str)
        or not encoded_data.startswith("data:")
    ):
        return None

    file_extension = name.rpartition(".")[2]
    normalized_file_type = _normalize_image_file_type(file_extension)
    normalized_accepted_types = {
        normalized_type
        for file_type in accepted_file_types
        if (normalized_type := _normalize_image_file_type(file_type)) is not None
    }
    if (
        normalized_file_type is None
        or normalized_file_type not in normalized_accepted_types
    ):
        return None

    try:
        decoded_data, _ = _decode_base64_data(encoded_data, max_file_size_bytes)
    except ValueError:
        return None

    if (
        len(decoded_data) != declared_size
        or _detect_image_file_type(decoded_data) != normalized_file_type
    ):
        return None

    verified_mime_type = _IMAGE_MIME_TYPE_BY_FILE_TYPE[normalized_file_type]
    return {
        "name": name,
        "type": verified_mime_type,
        "size": len(decoded_data),
        "data": _build_data_url(verified_mime_type, decoded_data),
    }


def _is_valid_audio_metadata(
    value: Any,
    *,
    enable_voice_input: bool,
    voice_recognition_method: str,
    voice_language: str,
    max_recording_time: int,
) -> bool:
    if value is None:
        return True
    if not enable_voice_input or not isinstance(value, dict):
        return False

    used_voice_input = value.get("used_voice_input")
    transcription_method = value.get("transcription_method")
    recording_duration = value.get("recording_duration")
    language = value.get("language")
    if (
        used_voice_input is not True
        or transcription_method != voice_recognition_method
        or not isinstance(recording_duration, (int, float))
        or isinstance(recording_duration, bool)
        or not 0 <= recording_duration <= max_recording_time
        or language != voice_language
    ):
        return False

    confidence = value.get("confidence")
    return confidence is None or (
        isinstance(confidence, (int, float))
        and not isinstance(confidence, bool)
        and 0 <= confidence <= 1
    )


def _get_utf16_length(value: str) -> int:
    return sum(2 if ord(character) > 0xFFFF else 1 for character in value)


def _validate_component_value(
    value: Any,
    *,
    max_chars: Optional[int],
    disabled: bool,
    accepted_file_types: List[str],
    max_file_size_mb: int,
    max_files: int,
    enable_voice_input: bool,
    voice_recognition_method: str,
    voice_language: str,
    max_recording_time: int,
) -> Optional[Dict[str, Any]]:
    if disabled or not isinstance(value, dict):
        return None

    text = value.get("text")
    files = value.get("files")
    audio_metadata = value.get("audio_metadata")
    effective_max_chars = max_chars if max_chars is not None else _MAX_CHARS_LIMIT
    if (
        not isinstance(text, str)
        or _get_utf16_length(text) > effective_max_chars
        or not isinstance(files, list)
        or len(files) > max_files
        or not _is_valid_audio_metadata(
            audio_metadata,
            enable_voice_input=enable_voice_input,
            voice_recognition_method=voice_recognition_method,
            voice_language=voice_language,
            max_recording_time=max_recording_time,
        )
    ):
        return None

    max_file_size_bytes = max_file_size_mb * 1024 * 1024
    validated_files = []
    for file_data in files:
        validated_file = _validate_file_data(
            file_data,
            accepted_file_types=accepted_file_types,
            max_file_size_bytes=max_file_size_bytes,
        )
        if validated_file is None:
            return None
        validated_files.append(validated_file)

    if (
        sum(file_data["size"] for file_data in validated_files)
        > _MAX_TOTAL_UPLOAD_BYTES
    ):
        return None

    validated_audio_metadata = None
    if audio_metadata is not None:
        validated_audio_metadata = {
            "used_voice_input": audio_metadata["used_voice_input"],
            "transcription_method": audio_metadata["transcription_method"],
            "recording_duration": audio_metadata["recording_duration"],
            "language": audio_metadata["language"],
        }
        if audio_metadata.get("confidence") is not None:
            validated_audio_metadata["confidence"] = audio_metadata["confidence"]

    return {
        "text": text,
        "files": validated_files,
        "audio_metadata": validated_audio_metadata,
    }


def multimodal_chat_input(
    placeholder: str = "Type your message here...",
    max_chars: Optional[int] = None,
    disabled: bool = False,
    accepted_file_types: Optional[List[str]] = None,
    max_file_size_mb: int = 10,
    max_files: int = _DEFAULT_MAX_FILES,
    enable_voice_input: bool = False,
    voice_recognition_method: str = "web_speech",
    openai_api_key: Optional[str] = None,
    voice_language: str = "ja-JP",
    max_recording_time: int = 60,
    key: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Multimodal chat input component

    Provides a chat input UI that supports text input, image file uploads, and voice input.
    Similar to st.chat_input, it returns a value once when submitted, then automatically returns None.
    This component is automatically pinned to the bottom of the page like st.chat_input.

    Parameters
    ----------
    placeholder : str
        Placeholder text for the input field
    max_chars : int, optional
        Maximum character limit. Must be at most 100000. When omitted, submissions
        longer than 100000 characters are discarded.
    disabled : bool
        Flag to disable the component
    accepted_file_types : list of str, optional
        List of acceptable file extensions (e.g., ["jpg", "png", "gif"])
        Defaults to all image file types
    max_file_size_mb : int
        Maximum decoded file size in MB, up to 20. The limit is revalidated on the
        Python side.
    max_files : int
        Maximum number of uploaded files, up to 10
    enable_voice_input : bool
        Whether to enable voice input functionality
    voice_recognition_method : str
        Voice recognition method: "web_speech" or "openai_whisper"
    openai_api_key : str, optional
        OpenAI API key used only on the Python side when openai_whisper is selected.
        If not provided, will attempt to use OPENAI_API_KEY environment variable
    voice_language : str
        Voice recognition language (e.g., "ja-JP", "en-US")
    max_recording_time : int
        Maximum recording time in seconds. For Whisper transcription, the Python-side
        audio size limit is the greater of 1 MiB or 64 KiB per configured second.
    key : str, optional
        Unique key for the component

    Returns
    -------
    dict or None
        Dictionary in the following format when submitted, None when not submitted:
        {
            "text": str,                    # Input text (including voice-to-text conversion results)
            "files": [                      # Uploaded files
                {
                    "name": str,            # Sanitized client-provided file name
                    "type": str,            # MIME type derived from verified content
                    "size": int,            # Verified decoded file size in bytes
                    "data": str             # data:<verified-mime>;base64,... URL
                }
            ],
            "audio_metadata": {             # Voice input metadata
                "used_voice_input": bool,           # Whether voice input was used
                "transcription_method": str,        # Transcription method
                "recording_duration": float,        # Recording duration in seconds
                "confidence": float,                # Recognition accuracy (if available)
                "language": str                     # Voice recognition language used
            }
        }

        The Python wrapper revalidates the result schema, file count, decoded sizes,
        allowed extensions, and image signatures. The entire submission is discarded
        when validation fails. Returned file names are sanitized, but they still
        originate from the client and should not be used as filesystem paths
        without application-specific checks.
    """

    _validate_component_parameters(
        max_chars=max_chars,
        max_file_size_mb=max_file_size_mb,
        max_files=max_files,
        max_recording_time=max_recording_time,
        voice_recognition_method=voice_recognition_method,
    )

    # Check for OpenAI API key from environment variable if not provided
    if openai_api_key is None and voice_recognition_method == "openai_whisper":
        openai_api_key = os.getenv("OPENAI_API_KEY")

    # Default accepted file types
    if accepted_file_types is None:
        accepted_file_types = _DEFAULT_ACCEPTED_FILE_TYPES.copy()

    # Track "previous value" to achieve
    if key is None:
        key = "multimodal_chat_input_default"

    # Key to track previous value
    last_value_key = f"_last_multimodal_value_{key}"
    discarded_value_key = _build_session_state_key(key, "discarded_value")
    transcription_result_key = _build_session_state_key(key, "transcription_result")
    transcription_error_key = _build_session_state_key(key, "transcription_error")
    transcription_feedback_id_key = _build_session_state_key(
        key, "transcription_feedback_id"
    )
    processed_request_key = _build_session_state_key(key, "processed_transcription")
    transcription_count_key = _build_session_state_key(key, "transcription_count")
    transcription_last_request_key = _build_session_state_key(
        key, "transcription_last_request"
    )
    transcription_result = st.session_state.pop(transcription_result_key, None)
    transcription_error = st.session_state.pop(transcription_error_key, None)
    transcription_feedback_id = st.session_state.pop(
        transcription_feedback_id_key, None
    )

    # Pin the input to the bottom of the page, preferring the public API.
    with _get_bottom_container():
        component_value = _component_func(
            placeholder=placeholder,
            max_chars=max_chars,
            disabled=disabled,
            accepted_file_types=accepted_file_types,
            max_file_size_mb=max_file_size_mb,
            max_files=max_files,
            enable_voice_input=enable_voice_input,
            voice_recognition_method=voice_recognition_method,
            voice_language=voice_language,
            max_recording_time=max_recording_time,
            transcription_result=transcription_result,
            transcription_error=transcription_error,
            transcription_feedback_id=transcription_feedback_id,
            key=key,
            default=None,
        )

    transcription_request = _get_transcription_request(component_value)
    if transcription_request is not None:
        request_fingerprint = _get_transcription_request_fingerprint(
            transcription_request
        )
        processed_request = st.session_state.get(processed_request_key)

        if processed_request == request_fingerprint:
            return None

        if (
            disabled
            or not enable_voice_input
            or voice_recognition_method != "openai_whisper"
        ):
            _set_transcription_feedback(
                processed_request_key=processed_request_key,
                request_fingerprint=request_fingerprint,
                transcription_result_key=transcription_result_key,
                transcription_error_key=transcription_error_key,
                transcription_feedback_id_key=transcription_feedback_id_key,
                transcription_error=_TRANSCRIPTION_NOT_AVAILABLE_MESSAGE,
            )
            st.rerun()

        if not openai_api_key:
            _set_transcription_feedback(
                processed_request_key=processed_request_key,
                request_fingerprint=request_fingerprint,
                transcription_result_key=transcription_result_key,
                transcription_error_key=transcription_error_key,
                transcription_feedback_id_key=transcription_feedback_id_key,
                transcription_error=_TRANSCRIPTION_NOT_AVAILABLE_MESSAGE,
            )
            st.rerun()

        request_count = st.session_state.get(transcription_count_key, 0)
        last_request_at = st.session_state.get(transcription_last_request_key)
        if not isinstance(request_count, int) or isinstance(request_count, bool):
            request_count = 0
        if not isinstance(last_request_at, (int, float)) or isinstance(
            last_request_at, bool
        ):
            last_request_at = None

        if _is_transcription_rate_limited(
            now=time.time(),
            last_request_at=last_request_at,
            request_count=request_count,
        ):
            _set_transcription_feedback(
                processed_request_key=processed_request_key,
                request_fingerprint=request_fingerprint,
                transcription_result_key=transcription_result_key,
                transcription_error_key=transcription_error_key,
                transcription_feedback_id_key=transcription_feedback_id_key,
                transcription_error=_TRANSCRIPTION_RATE_LIMIT_MESSAGE,
            )
            st.rerun()

        st.session_state[transcription_count_key] = request_count + 1
        st.session_state[transcription_last_request_key] = time.time()

        try:
            audio_data = transcription_request.get("audio_data")
            if not isinstance(audio_data, str):
                raise ValueError("audio_data is invalid")

            transcription_text = _transcribe_audio(
                audio_data=audio_data,
                language=voice_language,
                openai_api_key=openai_api_key,
                max_recording_time=max_recording_time,
            )
        except Exception as exc:
            _LOGGER.exception("Voice transcription failed")
            _set_transcription_feedback(
                processed_request_key=processed_request_key,
                request_fingerprint=request_fingerprint,
                transcription_result_key=transcription_result_key,
                transcription_error_key=transcription_error_key,
                transcription_feedback_id_key=transcription_feedback_id_key,
                transcription_error=_get_transcription_error_message(exc),
            )
            st.rerun()

        _set_transcription_feedback(
            processed_request_key=processed_request_key,
            request_fingerprint=request_fingerprint,
            transcription_result_key=transcription_result_key,
            transcription_error_key=transcription_error_key,
            transcription_feedback_id_key=transcription_feedback_id_key,
            transcription_result=transcription_text,
        )
        st.rerun()

    # Return the value only once when it changes
    if component_value is not None:
        # Compare with previous value (including timestamp to allow duplicate content)
        last_value = st.session_state.get(last_value_key, None)

        if component_value == last_value:
            return None

        result = _validate_component_value(
            component_value,
            max_chars=max_chars,
            disabled=disabled,
            accepted_file_types=accepted_file_types,
            max_file_size_mb=max_file_size_mb,
            max_files=max_files,
            enable_voice_input=enable_voice_input,
            voice_recognition_method=voice_recognition_method,
            voice_language=voice_language,
            max_recording_time=max_recording_time,
        )
        if result is None:
            _LOGGER.warning("Discarded an invalid multimodal component value")
            if st.session_state.get(discarded_value_key) != component_value:
                st.session_state[discarded_value_key] = component_value
                st.warning(_INVALID_SUBMISSION_MESSAGE)
            return None

        # The timestamp makes legitimate duplicate submissions unique.
        st.session_state[last_value_key] = component_value
        return result

    return None
