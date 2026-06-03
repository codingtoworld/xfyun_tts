# -*- coding: utf-8 -*-

import base64
import json
import time
import hashlib
import requests
import os.path
from sys import argv
import codecs
import subprocess


def read_input_text(args):
    """Read text from CLI argument (file path or raw text) or prompt the user."""
    if len(args) == 1:
        return input("Please input the text：")

    text_source = args[1]
    if os.path.isfile(text_source):
        with codecs.open(text_source, "r", encoding="utf-8") as f:
            return f.read()
    return text_source


def split_text(text, chunk_size=300):
    """Split text into chunks of at most `chunk_size` characters."""
    return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]


class xfyun_tts:
    api_url = "http://api.xfyun.cn/v1/service/v1/tts"  # api url
    API_KEY = "fbebb5e5550912b63b03e16491546484"  # APP KEY
    APP_ID = "5c78da89"  # APP ID
    OUTPUT_PATH = "./"  # out put path of voice file

    def __init__(self):
        """
        Params can find in https://doc.xfyun.cn/rest_api/%E8%AF%AD%E9%9F%B3%E5%90%88%E6%88%90.html
        """
        self.Param = {
            "auf": "audio/L16;rate=16000",  # voice rate
            "aue": "lame",  # voice encoding. raw(wav) or lame(mp3)
            "voice_name": "xiaoyan",  # xiaoyan x_xiaofeng
            "speed": "50",  # voice speed [0,100]
            "volume": "80",  # voice volume [0,100]
            "pitch": "50",  # voice pitch [0,100]
            "engine_type": "aisound",  # aisound | intp65 | intp65_en
        }

    def _build_auth_headers(self, param_b64str):
        """Build the authentication headers required by the XFyun API."""
        time_now = str(int(time.time()))
        checksum = (self.API_KEY + time_now + param_b64str).encode("utf8")
        checksum_md5 = hashlib.md5(checksum).hexdigest()
        return {
            "X-Appid": self.APP_ID,
            "X-CurTime": time_now,
            "X-Param": param_b64str,
            "X-CheckSum": checksum_md5,
        }

    def _encode_params(self):
        """Encode self.Param to a Base64 string for the API header."""
        param_utf8 = json.dumps(self.Param).encode("utf8")
        return base64.b64encode(param_utf8).decode("utf8")

    def _save_audio(self, data, file_id):
        """Write raw audio bytes to an mp3 file and return the path."""
        save_file = os.path.join(self.OUTPUT_PATH, file_id + ".mp3")
        with open(save_file, "wb") as out_file:
            out_file.write(data)
        print("Out Put File: " + save_file)
        return save_file

    def text_to_mp3(self, _text, _id):
        param_b64str = self._encode_params()
        header = self._build_auth_headers(param_b64str)
        body = {"text": _text}

        response = requests.post(self.api_url, data=body, headers=header)

        if response.headers["Content-Type"] == "audio/mpeg":
            self._save_audio(response.content, _id)
        else:
            print(response.content.decode("utf8"))

    def synthesize(self, text, output_file="output.mp3"):
        """Synthesize text to speech, chunking and merging when necessary."""
        chunks = split_text(text)

        if len(chunks) == 1:
            self.text_to_mp3(chunks[0], "0")
            return

        part_files = []
        for i, chunk in enumerate(chunks):
            self.text_to_mp3(chunk, str(i))
            part_files.append(str(i) + ".mp3")

        args = 'ffmpeg -i "concat:%s" -acodec copy %s' % (
            "|".join(part_files),
            output_file,
        )
        subprocess.call(args, shell=True)


if __name__ == "__main__":
    xftts = xfyun_tts()
    text = read_input_text(argv)
    xftts.synthesize(text)
