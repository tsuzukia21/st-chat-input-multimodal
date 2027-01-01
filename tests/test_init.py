import base64
import hashlib

import pytest

from st_chat_input_multimodal import (
    _build_session_state_key,
    _decode_audio_data,
    _get_max_audio_size_bytes,
    _get_transcription_error_message,
    _get_transcription_request,
    _get_bottom_container,
    _get_component_trigger,
    _get_transcription_request_fingerprint,
    _is_transcription_rate_limited,
    _is_positive_integer,
    _validate_component_value,
    _validate_file_data,
    _validate_component_parameters,
    _TRANSCRIPTION_FALLBACK_MESSAGE,
    _TRANSCRIPTION_INVALID_AUDIO_MESSAGE,
    _TRANSCRIPTION_NOT_AVAILABLE_MESSAGE,
    _TRANSCRIPTION_REQUEST_TYPE,
    _TRANSCRIPTION_TEMPORARY_FAILURE_MESSAGE,
)

# --- _is_positive_integer ---


def test_is_positive_integer_with_positive():
    assert _is_positive_integer(1) is True
    assert _is_positive_integer(100) is True


def test_is_positive_integer_with_zero():
    assert _is_positive_integer(0) is False


def test_is_positive_integer_with_negative():
    assert _is_positive_integer(-1) is False


def test_is_positive_integer_with_bool():
    assert _is_positive_integer(True) is False
    assert _is_positive_integer(False) is False


def test_is_positive_integer_with_float():
    assert _is_positive_integer(1.0) is False
    assert _is_positive_integer(3.5) is False


def test_is_positive_integer_with_string():
    assert _is_positive_integer("1") is False
    assert _is_positive_integer("abc") is False


# --- _validate_component_parameters ---


def _valid_params(**overrides):
    defaults = dict(
        max_chars=None,
        max_file_size_mb=10,
        max_files=5,
        max_recording_time=60,
        voice_recognition_method="web_speech",
    )
    defaults.update(overrides)
    return defaults


def test_validate_valid_params():
    _validate_component_parameters(**_valid_params())
    _validate_component_parameters(**_valid_params(max_chars=100))


def test_validate_invalid_max_chars():
    with pytest.raises(ValueError, match="max_chars"):
        _validate_component_parameters(**_valid_params(max_chars=0))
    with pytest.raises(ValueError, match="max_chars"):
        _validate_component_parameters(**_valid_params(max_chars=-1))
    with pytest.raises(ValueError, match="max_chars"):
        _validate_component_parameters(**_valid_params(max_chars=True))
    with pytest.raises(ValueError, match="max_chars"):
        _validate_component_parameters(**_valid_params(max_chars=100_001))


def test_validate_invalid_max_file_size_mb():
    with pytest.raises(ValueError, match="max_file_size_mb"):
        _validate_component_parameters(**_valid_params(max_file_size_mb=0))
    with pytest.raises(ValueError, match="max_file_size_mb"):
        _validate_component_parameters(**_valid_params(max_file_size_mb=-1))
    with pytest.raises(ValueError, match="max_file_size_mb"):
        _validate_component_parameters(**_valid_params(max_file_size_mb=21))


def test_validate_invalid_max_files():
    with pytest.raises(ValueError, match="max_files"):
        _validate_component_parameters(**_valid_params(max_files=0))
    with pytest.raises(ValueError, match="max_files"):
        _validate_component_parameters(**_valid_params(max_files=-5))
    with pytest.raises(ValueError, match="max_files"):
        _validate_component_parameters(**_valid_params(max_files=11))


def test_validate_invalid_max_recording_time():
    with pytest.raises(ValueError, match="max_recording_time"):
        _validate_component_parameters(**_valid_params(max_recording_time=0))
    with pytest.raises(ValueError, match="max_recording_time"):
        _validate_component_parameters(**_valid_params(max_recording_time=301))
    with pytest.raises(ValueError, match="max_recording_time"):
        _validate_component_parameters(**_valid_params(max_recording_time=True))


def test_validate_invalid_voice_recognition_method():
    with pytest.raises(ValueError, match="voice_recognition_method"):
        _validate_component_parameters(
            **_valid_params(voice_recognition_method="invalid")
        )
    with pytest.raises(ValueError, match="voice_recognition_method"):
        _validate_component_parameters(**_valid_params(voice_recognition_method=""))


# --- _decode_audio_data ---


_WEBM_BYTES = b"\x1a\x45\xdf\xa3" + b"webm audio"
_MP4_BYTES = b"\x00\x00\x00\x18ftypM4A " + b"audio"


def test_decode_audio_data_empty_string():
    with pytest.raises(ValueError, match="audio_data is required"):
        _decode_audio_data("")


def test_decode_audio_data_valid_base64_with_data_uri():
    encoded = base64.b64encode(_MP4_BYTES).decode()
    data_uri = f"data:audio/mp4;base64,{encoded}"
    audio_bytes, mime_type = _decode_audio_data(data_uri)
    assert audio_bytes == _MP4_BYTES
    assert mime_type == "audio/mp4"


def test_decode_audio_data_valid_base64_without_data_uri():
    encoded = base64.b64encode(_WEBM_BYTES).decode()
    audio_bytes, mime_type = _decode_audio_data(encoded)
    assert audio_bytes == _WEBM_BYTES
    assert mime_type == "audio/webm"


def test_decode_audio_data_rejects_mismatched_or_unknown_audio():
    encoded_text = base64.b64encode(b"hello audio").decode()
    with pytest.raises(ValueError, match="audio_data is invalid"):
        _decode_audio_data(f"data:audio/mp4;base64,{encoded_text}")

    encoded_webm = base64.b64encode(_WEBM_BYTES).decode()
    with pytest.raises(ValueError, match="audio_data is invalid"):
        _decode_audio_data(f"data:audio/mp4;base64,{encoded_webm}")

    with pytest.raises(ValueError, match="audio_data is invalid"):
        _decode_audio_data(f"data:text/plain;base64,{encoded_webm}")


def test_decode_audio_data_invalid_base64():
    with pytest.raises(ValueError, match="audio_data is invalid"):
        _decode_audio_data("not-valid-base64!!!")


def test_decode_audio_data_malformed_data_uri():
    with pytest.raises(ValueError, match="audio_data is invalid"):
        _decode_audio_data("data:audio/mp4;base64")


def test_decode_audio_data_rejects_non_base64_data_uri():
    with pytest.raises(ValueError, match="audio_data is invalid"):
        _decode_audio_data("data:audio/mp4,abcd")


def test_decode_audio_data_uses_strict_base64_validation():
    with pytest.raises(ValueError, match="audio_data is invalid"):
        _decode_audio_data("aGVsbG8=!!!")


def test_decode_audio_data_enforces_decoded_size_limit():
    encoded = base64.b64encode(_WEBM_BYTES).decode()

    assert (
        _decode_audio_data(encoded, max_size_bytes=len(_WEBM_BYTES))[0] == _WEBM_BYTES
    )
    with pytest.raises(ValueError, match="audio_data is invalid"):
        _decode_audio_data(encoded, max_size_bytes=len(_WEBM_BYTES) - 1)


def test_transcription_rate_limit_enforces_interval_and_session_cap():
    assert (
        _is_transcription_rate_limited(now=10.0, last_request_at=None, request_count=0)
        is False
    )
    assert (
        _is_transcription_rate_limited(now=10.0, last_request_at=9.0, request_count=1)
        is True
    )
    assert (
        _is_transcription_rate_limited(now=12.0, last_request_at=9.0, request_count=1)
        is False
    )
    assert (
        _is_transcription_rate_limited(now=100.0, last_request_at=1.0, request_count=30)
        is True
    )


def test_get_max_audio_size_bytes_uses_minimum_and_recording_time():
    assert _get_max_audio_size_bytes(1) == 1024 * 1024
    assert _get_max_audio_size_bytes(60) == 60 * 64 * 1024


# --- _get_transcription_error_message ---


def test_error_message_value_error():
    assert (
        _get_transcription_error_message(ValueError("bad"))
        == _TRANSCRIPTION_INVALID_AUDIO_MESSAGE
    )


def test_error_message_import_error():
    assert (
        _get_transcription_error_message(ImportError("no module"))
        == _TRANSCRIPTION_NOT_AVAILABLE_MESSAGE
    )


def test_error_message_status_400():
    exc = Exception("bad request")
    exc.status_code = 400  # type: ignore[attr-defined]
    assert _get_transcription_error_message(exc) == _TRANSCRIPTION_INVALID_AUDIO_MESSAGE


def test_error_message_status_401():
    exc = Exception("unauthorized")
    exc.status_code = 401  # type: ignore[attr-defined]
    assert _get_transcription_error_message(exc) == _TRANSCRIPTION_NOT_AVAILABLE_MESSAGE


def test_error_message_status_408():
    exc = Exception("timeout")
    exc.status_code = 408  # type: ignore[attr-defined]
    assert (
        _get_transcription_error_message(exc)
        == _TRANSCRIPTION_TEMPORARY_FAILURE_MESSAGE
    )


def test_error_message_status_500_plus():
    exc = Exception("server error")
    exc.status_code = 500  # type: ignore[attr-defined]
    assert (
        _get_transcription_error_message(exc)
        == _TRANSCRIPTION_TEMPORARY_FAILURE_MESSAGE
    )

    exc2 = Exception("server error")
    exc2.status_code = 503  # type: ignore[attr-defined]
    assert (
        _get_transcription_error_message(exc2)
        == _TRANSCRIPTION_TEMPORARY_FAILURE_MESSAGE
    )


def test_error_message_connection_error():
    assert (
        _get_transcription_error_message(ConnectionError())
        == _TRANSCRIPTION_TEMPORARY_FAILURE_MESSAGE
    )


def test_error_message_timeout_error():
    assert (
        _get_transcription_error_message(TimeoutError())
        == _TRANSCRIPTION_TEMPORARY_FAILURE_MESSAGE
    )


def test_error_message_generic_exception():
    assert (
        _get_transcription_error_message(Exception("unknown"))
        == _TRANSCRIPTION_FALLBACK_MESSAGE
    )


# --- _get_transcription_request ---


def test_get_transcription_request_non_dict():
    assert _get_transcription_request("string") is None
    assert _get_transcription_request(42) is None
    assert _get_transcription_request(None) is None


def test_get_transcription_request_dict_without_type():
    assert _get_transcription_request({"audio_data": "abc"}) is None


def test_get_transcription_request_dict_wrong_type():
    assert _get_transcription_request({"type": "wrong"}) is None


def test_get_transcription_request_dict_correct_type():
    req = {"type": _TRANSCRIPTION_REQUEST_TYPE, "audio_data": "abc"}
    assert _get_transcription_request(req) is req


# --- _get_transcription_request_fingerprint ---


def test_fingerprint_with_request_id():
    result = _get_transcription_request_fingerprint({"request_id": "abc123"})
    assert result == "abc123"


def test_fingerprint_without_request_id_with_audio_data():
    audio = "some_audio_data"
    expected = hashlib.sha256(audio.encode("utf-8")).hexdigest()
    result = _get_transcription_request_fingerprint({"audio_data": audio})
    assert result == expected


def test_fingerprint_without_request_id_or_audio_data():
    req = {"foo": "bar"}
    expected = hashlib.sha256(repr(req).encode("utf-8")).hexdigest()
    result = _get_transcription_request_fingerprint(req)
    assert result == expected


def test_get_component_trigger_reads_mapping_and_attributes():
    payload = {"text": "hello"}
    assert _get_component_trigger({"submitted": payload}, "submitted") == payload
    assert _get_component_trigger(None, "submitted") is None

    class Result:
        submitted = payload

    assert _get_component_trigger(Result(), "submitted") == payload


# --- _build_session_state_key ---


def test_build_session_state_key():
    result = _build_session_state_key("my_key", "suffix")
    assert result == "_st_chat_input_multimodal_suffix_my_key"


def test_get_bottom_container_prefers_public_api(monkeypatch):
    public_bottom = object()
    legacy_bottom = object()
    monkeypatch.setattr(
        "st_chat_input_multimodal.st.bottom", public_bottom, raising=False
    )
    monkeypatch.setattr(
        "st_chat_input_multimodal.st._bottom", legacy_bottom, raising=False
    )

    assert _get_bottom_container() is public_bottom


def test_get_bottom_container_falls_back_to_legacy_api(monkeypatch):
    legacy_bottom = object()
    monkeypatch.delattr("st_chat_input_multimodal.st.bottom", raising=False)
    monkeypatch.setattr(
        "st_chat_input_multimodal.st._bottom", legacy_bottom, raising=False
    )

    assert _get_bottom_container() is legacy_bottom


# --- defensive component value validation ---


_PNG_BYTES = b"\x89PNG\r\n\x1a\nimage data"


def _file_data(**overrides):
    defaults = {
        "name": "image.png",
        "type": "image/png",
        "size": len(_PNG_BYTES),
        "data": "data:image/png;base64," + base64.b64encode(_PNG_BYTES).decode("ascii"),
    }
    defaults.update(overrides)
    return defaults


def _component_value(**overrides):
    defaults = {
        "text": "hello",
        "files": [_file_data()],
        "audio_metadata": None,
        "_timestamp": 123,
    }
    defaults.update(overrides)
    return defaults


def _component_validation_params(**overrides):
    defaults = {
        "max_chars": 100,
        "disabled": False,
        "accepted_file_types": ["jpg", "jpeg", "png", "gif", "webp"],
        "max_file_size_mb": 1,
        "max_files": 5,
        "enable_voice_input": False,
        "voice_recognition_method": "web_speech",
        "voice_language": "ja-JP",
        "max_recording_time": 60,
    }
    defaults.update(overrides)
    return defaults


def test_validate_component_value_returns_only_validated_public_fields():
    value = _component_value(extra="not returned")
    result = _validate_component_value(value, **_component_validation_params())

    assert result == {
        "text": "hello",
        "files": [_file_data()],
        "audio_metadata": None,
    }


@pytest.mark.parametrize("value", [None, "invalid", [], 1])
def test_validate_component_value_rejects_non_dict(value):
    assert _validate_component_value(value, **_component_validation_params()) is None


def test_validate_component_value_rejects_when_disabled():
    assert (
        _validate_component_value(
            _component_value(), **_component_validation_params(disabled=True)
        )
        is None
    )


def test_validate_component_value_rejects_invalid_or_oversized_text():
    params = _component_validation_params(max_chars=2)

    assert _validate_component_value(_component_value(text=1), **params) is None
    assert _validate_component_value(_component_value(text="abc"), **params) is None
    assert _validate_component_value(_component_value(text="😀"), **params) is not None
    assert _validate_component_value(_component_value(text="😀a"), **params) is None
    assert (
        _validate_component_value(
            _component_value(text="a" * 100_001),
            **_component_validation_params(max_chars=None),
        )
        is None
    )


def _png_file_of_size(size: int, name: str = "image.png"):
    payload = b"\x89PNG\r\n\x1a\n" + b"a" * (size - 8)
    return _file_data(
        name=name,
        size=len(payload),
        data="data:image/png;base64," + base64.b64encode(payload).decode("ascii"),
    )


def test_validate_component_value_rejects_excessive_total_upload_size():
    first_file = _png_file_of_size(8 * 1024 * 1024, "one.png")
    second_file = _png_file_of_size(8 * 1024 * 1024, "two.png")

    assert (
        _validate_component_value(
            _component_value(files=[first_file, second_file]),
            **_component_validation_params(max_file_size_mb=10),
        )
        is None
    )


def test_validate_component_value_rejects_invalid_or_excess_files():
    params = _component_validation_params(max_files=1)

    assert (
        _validate_component_value(_component_value(files="invalid"), **params) is None
    )
    assert (
        _validate_component_value(
            _component_value(files=[_file_data(), _file_data()]), **params
        )
        is None
    )


@pytest.mark.parametrize(
    "file_data",
    [
        None,
        {},
        _file_data(name=1),
        _file_data(name=""),
        _file_data(name=".."),
        _file_data(name="a" * 256 + ".png"),
        _file_data(type=1),
        _file_data(size=True),
        _file_data(size=len(_PNG_BYTES) + 1),
        _file_data(data="not-a-data-url"),
        _file_data(data="data:image/png;base64,invalid!!!"),
        _file_data(name="image.jpg"),
    ],
)
def test_validate_component_value_rejects_invalid_file_data(file_data):
    assert (
        _validate_component_value(
            _component_value(files=[file_data]), **_component_validation_params()
        )
        is None
    )


def test_validate_component_value_enforces_accepted_file_types():
    assert (
        _validate_component_value(
            _component_value(),
            **_component_validation_params(accepted_file_types=["jpg"]),
        )
        is None
    )


def test_validate_file_data_sanitizes_returned_file_name():
    result = _validate_file_data(
        _file_data(name="../folder/photo.png"),
        accepted_file_types=["png"],
        max_file_size_bytes=1024,
    )

    assert result is not None
    assert result["name"] == "photo.png"


def test_validate_file_data_rewrites_data_url_with_verified_mime_type():
    mismatched_file = _file_data(
        type="text/html",
        data="data:text/html;base64," + base64.b64encode(_PNG_BYTES).decode("ascii"),
    )

    result = _validate_file_data(
        mismatched_file,
        accepted_file_types=["png"],
        max_file_size_bytes=1024,
    )

    assert result is not None
    assert result["type"] == "image/png"
    assert result["data"] == (
        "data:image/png;base64," + base64.b64encode(_PNG_BYTES).decode("ascii")
    )


def test_validate_file_data_enforces_actual_decoded_size_limit():
    assert (
        _validate_file_data(
            _file_data(),
            accepted_file_types=["png"],
            max_file_size_bytes=len(_PNG_BYTES),
        )
        is not None
    )
    assert (
        _validate_file_data(
            _file_data(),
            accepted_file_types=["png"],
            max_file_size_bytes=len(_PNG_BYTES) - 1,
        )
        is None
    )


def test_validate_component_value_validates_audio_metadata():
    metadata = {
        "used_voice_input": True,
        "transcription_method": "openai_whisper",
        "recording_duration": 10,
        "confidence": 0.9,
        "language": "ja-JP",
    }
    params = _component_validation_params(
        enable_voice_input=True,
        voice_recognition_method="openai_whisper",
    )

    assert (
        _validate_component_value(_component_value(audio_metadata=metadata), **params)
        is not None
    )
    assert (
        _validate_component_value(
            _component_value(audio_metadata={**metadata, "recording_duration": 61}),
            **params,
        )
        is None
    )
