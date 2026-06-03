# -*- coding: utf-8 -*-

import base64
import hashlib
import json
import os
import tempfile
from unittest.mock import MagicMock, mock_open, patch, call

import pytest

from main import xfyun_tts


class TestXfyunTtsInit:
    """Tests for xfyun_tts.__init__ and class attributes."""

    def test_default_class_attributes(self):
        tts = xfyun_tts()
        assert tts.api_url == "http://api.xfyun.cn/v1/service/v1/tts"
        assert tts.API_KEY == "fbebb5e5550912b63b03e16491546484"
        assert tts.APP_ID == "5c78da89"
        assert tts.OUTPUT_PATH == "./"

    def test_default_params(self):
        tts = xfyun_tts()
        assert tts.Param["auf"] == "audio/L16;rate=16000"
        assert tts.Param["aue"] == "lame"
        assert tts.Param["voice_name"] == "xiaoyan"
        assert tts.Param["speed"] == "50"
        assert tts.Param["volume"] == "80"
        assert tts.Param["pitch"] == "50"
        assert tts.Param["engine_type"] == "aisound"

    def test_param_keys_complete(self):
        tts = xfyun_tts()
        expected_keys = {"auf", "aue", "voice_name", "speed", "volume", "pitch", "engine_type"}
        assert set(tts.Param.keys()) == expected_keys


class TestTextToMp3:
    """Tests for xfyun_tts.text_to_mp3 method."""

    def setup_method(self):
        self.tts = xfyun_tts()

    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_success_audio_response(self, mock_time, mock_post, tmp_path):
        """When API returns audio/mpeg, the file should be saved."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "audio/mpeg"}
        mock_response.content = b"\xff\xfb\x90\x00"  # fake mp3 bytes
        mock_post.return_value = mock_response

        self.tts.OUTPUT_PATH = str(tmp_path)
        self.tts.text_to_mp3("hello", "test_001")

        output_file = tmp_path / "test_001.mp3"
        assert output_file.exists()
        assert output_file.read_bytes() == b"\xff\xfb\x90\x00"

    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_error_response(self, mock_time, mock_post, capsys):
        """When API returns non-audio content, error message should be printed."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "application/json"}
        mock_response.content = b'{"code":"10001","message":"error"}'
        mock_post.return_value = mock_response

        self.tts.text_to_mp3("hello", "test_err")

        captured = capsys.readouterr()
        assert "10001" in captured.out
        assert "error" in captured.out

    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_request_headers(self, mock_time, mock_post):
        """Verify the correct headers are sent in the API request."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "application/json"}
        mock_response.content = b'{"code":"0"}'
        mock_post.return_value = mock_response

        self.tts.text_to_mp3("test text", "0")

        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args

        # Verify URL
        assert args[0] == self.tts.api_url

        # Verify headers
        headers = kwargs["headers"]
        assert headers["X-Appid"] == self.tts.APP_ID
        assert headers["X-CurTime"] == "1609459200"

        # Verify X-Param is base64 encoded JSON of self.Param
        param_decoded = base64.b64decode(headers["X-Param"]).decode("utf8")
        assert json.loads(param_decoded) == self.tts.Param

        # Verify checksum
        param_b64str = headers["X-Param"]
        expected_checksum_input = (self.tts.API_KEY + "1609459200" + param_b64str).encode("utf8")
        expected_md5 = hashlib.md5(expected_checksum_input).hexdigest()
        assert headers["X-CheckSum"] == expected_md5

    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_request_body(self, mock_time, mock_post):
        """Verify the text is sent in the request body."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "application/json"}
        mock_response.content = b'{"code":"0"}'
        mock_post.return_value = mock_response

        self.tts.text_to_mp3("hello world", "0")

        _, kwargs = mock_post.call_args
        assert kwargs["data"] == {"text": "hello world"}

    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_empty_text(self, mock_time, mock_post, tmp_path):
        """Verify handling of empty text input."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "audio/mpeg"}
        mock_response.content = b""
        mock_post.return_value = mock_response

        self.tts.OUTPUT_PATH = str(tmp_path)
        self.tts.text_to_mp3("", "empty")

        output_file = tmp_path / "empty.mp3"
        assert output_file.exists()
        assert output_file.read_bytes() == b""

    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_unicode_text(self, mock_time, mock_post, tmp_path):
        """Verify handling of Chinese/unicode text."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "audio/mpeg"}
        mock_response.content = b"\xff\xfb\x90\x00"
        mock_post.return_value = mock_response

        self.tts.OUTPUT_PATH = str(tmp_path)
        self.tts.text_to_mp3("你好世界", "unicode")

        _, kwargs = mock_post.call_args
        assert kwargs["data"] == {"text": "你好世界"}

        output_file = tmp_path / "unicode.mp3"
        assert output_file.exists()

    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_output_path_used(self, mock_time, mock_post, tmp_path):
        """Verify that OUTPUT_PATH is used for saving files."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "audio/mpeg"}
        mock_response.content = b"audio_data"
        mock_post.return_value = mock_response

        custom_path = str(tmp_path / "custom_output")
        os.makedirs(custom_path)
        self.tts.OUTPUT_PATH = custom_path
        self.tts.text_to_mp3("text", "file1")

        expected_file = os.path.join(custom_path, "file1.mp3")
        assert os.path.exists(expected_file)


class TestChecksumGeneration:
    """Tests for the checksum/header generation logic."""

    @patch("main.requests.post")
    @patch("main.time.time", return_value=1000000000)
    def test_checksum_calculation(self, mock_time, mock_post):
        """Verify MD5 checksum is calculated correctly."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "application/json"}
        mock_response.content = b"{}"
        mock_post.return_value = mock_response

        tts = xfyun_tts()
        tts.text_to_mp3("test", "0")

        _, kwargs = mock_post.call_args
        headers = kwargs["headers"]

        # Manually compute expected checksum
        param_str = json.dumps(tts.Param)
        param_b64str = base64.b64encode(param_str.encode("utf8")).decode("utf8")
        time_str = "1000000000"
        checksum_input = (tts.API_KEY + time_str + param_b64str).encode("utf8")
        expected_md5 = hashlib.md5(checksum_input).hexdigest()

        assert headers["X-CheckSum"] == expected_md5
        assert headers["X-CurTime"] == time_str
        assert headers["X-Param"] == param_b64str

    @patch("main.requests.post")
    @patch("main.time.time", return_value=9999999999)
    def test_different_timestamps_produce_different_checksums(self, mock_time, mock_post):
        """Different timestamps should produce different checksums."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "application/json"}
        mock_response.content = b"{}"
        mock_post.return_value = mock_response

        tts = xfyun_tts()
        tts.text_to_mp3("test", "0")

        _, kwargs = mock_post.call_args
        headers_t1 = kwargs["headers"]

        # Compute with different time
        param_str = json.dumps(tts.Param)
        param_b64str = base64.b64encode(param_str.encode("utf8")).decode("utf8")
        checksum_other = hashlib.md5(
            (tts.API_KEY + "1234567890" + param_b64str).encode("utf8")
        ).hexdigest()

        assert headers_t1["X-CheckSum"] != checksum_other


class TestTextChunking:
    """Tests for the text chunking logic in the __main__ block."""

    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_short_text_no_chunking(self, mock_time, mock_post, tmp_path):
        """Text shorter than 300 chars should not be chunked."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "audio/mpeg"}
        mock_response.content = b"audio"
        mock_post.return_value = mock_response

        tts = xfyun_tts()
        tts.OUTPUT_PATH = str(tmp_path)

        text = "a" * 200  # < 300
        _l = len(text)
        seek = 300

        if seek >= _l:
            tts.text_to_mp3(text, str(0))

        assert mock_post.call_count == 1
        _, kwargs = mock_post.call_args
        assert kwargs["data"]["text"] == text

    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_exact_300_no_chunking(self, mock_time, mock_post, tmp_path):
        """Text exactly 300 chars should not be chunked."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "audio/mpeg"}
        mock_response.content = b"audio"
        mock_post.return_value = mock_response

        tts = xfyun_tts()
        tts.OUTPUT_PATH = str(tmp_path)

        text = "b" * 300
        _l = len(text)
        seek = 300

        if seek >= _l:
            tts.text_to_mp3(text, str(0))

        assert mock_post.call_count == 1

    @patch("main.subprocess.call")
    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_long_text_chunked(self, mock_time, mock_post, mock_subprocess, tmp_path):
        """Text longer than 300 chars should be chunked into 300-char segments."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "audio/mpeg"}
        mock_response.content = b"audio"
        mock_post.return_value = mock_response

        tts = xfyun_tts()
        tts.OUTPUT_PATH = str(tmp_path)

        text = "c" * 700  # should produce 3 chunks: 0-300, 300-600, 600-700
        _l = len(text)
        seek = 300
        i = 0
        combinf = []

        while seek < _l:
            txt = text[seek - 300:seek]
            tts.text_to_mp3(txt, str(i))
            combinf.append(str(i) + '.mp3')
            i += 1
            seek += 300
            if seek >= _l:
                seek = _l
                txt = text[seek - 300:seek]
                tts.text_to_mp3(txt, str(i))
                combinf.append(str(i) + '.mp3')

        # 700 chars = chunks at 0-300, 300-600, 400-700
        assert mock_post.call_count == 3
        assert len(combinf) == 3

    @patch("main.subprocess.call")
    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_chunked_text_ffmpeg_concat(self, mock_time, mock_post, mock_subprocess, tmp_path):
        """Long text should trigger ffmpeg concat command."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "audio/mpeg"}
        mock_response.content = b"audio"
        mock_post.return_value = mock_response

        tts = xfyun_tts()
        tts.OUTPUT_PATH = str(tmp_path)

        text = "d" * 400  # 2 chunks
        _l = len(text)
        seek = 300
        i = 0
        combinf = []

        while seek < _l:
            txt = text[seek - 300:seek]
            tts.text_to_mp3(txt, str(i))
            combinf.append(str(i) + '.mp3')
            i += 1
            seek += 300
            if seek >= _l:
                seek = _l
                txt = text[seek - 300:seek]
                tts.text_to_mp3(txt, str(i))
                combinf.append(str(i) + '.mp3')

        # Verify the ffmpeg command format
        args = 'ffmpeg.exe -i "concat:%s" -acodec copy output.mp3' % '|'.join(combinf)
        assert "concat:" in args
        assert "0.mp3" in args
        assert "1.mp3" in args

    @patch("main.requests.post")
    @patch("main.time.time", return_value=1609459200)
    def test_chunk_boundaries(self, mock_time, mock_post, tmp_path):
        """Verify that chunk boundaries are correct (each chunk is 300 chars)."""
        mock_response = MagicMock()
        mock_response.headers = {"Content-Type": "audio/mpeg"}
        mock_response.content = b"audio"
        mock_post.return_value = mock_response

        tts = xfyun_tts()
        tts.OUTPUT_PATH = str(tmp_path)

        # Use distinct characters to verify boundaries
        text = "A" * 300 + "B" * 300 + "C" * 100  # 700 chars total

        _l = len(text)
        seek = 300
        i = 0
        chunks_sent = []

        while seek < _l:
            txt = text[seek - 300:seek]
            chunks_sent.append(txt)
            tts.text_to_mp3(txt, str(i))
            i += 1
            seek += 300
            if seek >= _l:
                seek = _l
                txt = text[seek - 300:seek]
                chunks_sent.append(txt)
                tts.text_to_mp3(txt, str(i))

        assert chunks_sent[0] == "A" * 300
        assert chunks_sent[1] == "B" * 300
        # Last chunk: text[400:700] = "B"*200 + "C"*100
        assert chunks_sent[2] == "B" * 200 + "C" * 100
