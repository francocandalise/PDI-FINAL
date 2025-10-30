import io
import time
import base64
import threading
import configparser
from flask import Flask, request, jsonify
import pyautogui
from pynput.keyboard import Controller as KeyController
from pynput.mouse import Controller as MouseController, Button
import cv2
import numpy as np

config = configparser.ConfigParser()
config.read("config.ini")

HOST = config.get("network", "host", fallback="0.0.0.0")
PORT = int(config.get("network", "port", fallback="5000"))
PASSWORD = config.get("security", "password", fallback="cambiala123")
QUALITY = int(config.get("video", "screenshot_quality", fallback="50"))
INTERVAL_MS = int(config.get("video", "screenshot_interval_ms", fallback="120"))

app = Flask(__name__)
keyboard = KeyController()
mouse = MouseController()

last_frame_b64 = ""
lock = threading.Lock()

def capture_loop():
    global last_frame_b64
    while True:
        screenshot = pyautogui.screenshot()
        frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)

        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), QUALITY]
        ok, jpg = cv2.imencode('.jpg', frame, encode_param)
        if not ok:
            continue

        b64 = base64.b64encode(jpg.tobytes()).decode("utf-8")

        with lock:
            last_frame_b64 = b64

        time.sleep(INTERVAL_MS / 1000.0)

@app.route("/frame", methods=["POST"])
def get_frame():
    data = request.json
    if not data or data.get("password") != PASSWORD:
        return jsonify({"error": "auth failed"}), 403

    with lock:
        frame_copy = last_frame_b64

    return jsonify({"frame_b64": frame_copy})

@app.route("/mouse", methods=["POST"])
def mouse_action():
    data = request.json
    if not data or data.get("password") != PASSWORD:
        return jsonify({"error": "auth failed"}), 403

    action = data.get("action")
    x = data.get("x")
    y = data.get("y")

    if action == "move":
        mouse.position = (x, y)
    elif action == "click_left":
        mouse.position = (x, y)
        mouse.click(Button.left, 1)
    elif action == "click_right":
        mouse.position = (x, y)
        mouse.click(Button.right, 1)

    return jsonify({"ok": True})

@app.route("/keyboard", methods=["POST"])
def keyboard_action():
    data = request.json
    if not data or data.get("password") != PASSWORD:
        return jsonify({"error": "auth failed"}), 403

    text = data.get("text", "")
    for ch in text:
        keyboard.press(ch)
        keyboard.release(ch)
    return jsonify({"ok": True})

def main():
    t = threading.Thread(target=capture_loop, daemon=True)
    t.start()

    app.run(host=HOST, port=PORT)

if __name__ == "__main__":
    main()
