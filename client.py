import os
import sys
import cv2
import numpy as np
import requests
import base64
import json
import configparser

def get_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
config_path = os.path.join(BASE_DIR, "config.ini")

print("=======================================")
print("CLIENTE: base dir detectada ->", BASE_DIR)
print("CLIENTE: config.ini path ->", config_path)
print("=======================================")

config = configparser.ConfigParser()
if not os.path.exists(config_path):
    print("[ERROR] No se encontró config.ini en la carpeta del ejecutable.")
    print("Colocalo en:", config_path)
config.read(config_path)

SERVER_IP = config.get("network", "host", fallback="127.0.0.1")
PORT = config.get("network", "port", fallback="5000")
PASSWORD = config.get("security", "password", fallback="cambiala123")

SERVER_BASE = f"http://{SERVER_IP}:{PORT}"
print("[DEBUG] Servidor destino ->", SERVER_BASE)
print("[DEBUG] Password  ->", PASSWORD)


def get_frame():
    try:
        r = requests.post(
            SERVER_BASE + "/frame",
            json={"password": PASSWORD},
            timeout=10
        )
    except Exception as e:
        print("[get_frame] No pude conectar /frame:", e)
        return None

    if r.status_code != 200:
        print("[get_frame] Respuesta no OK:", r.status_code, r.text)
        return None

    try:
        data = r.json()
    except json.JSONDecodeError as e:
        print("[get_frame] JSON inválido:", e)
        print("Respuesta cruda:", r.text[:200], "...")
        return None

    b64 = data.get("frame_b64", "")
    if not b64:
        print("[get_frame] Frame vacío (server aún no generó captura)")
        return None

    try:
        jpg_bytes = base64.b64decode(b64)
        arr = np.frombuffer(jpg_bytes, dtype=np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame is None:
            print("[get_frame] imdecode devolvió None")
            return None
        h, w = frame.shape[:2]
        print(f"[get_frame] Frame OK {w}x{h}")
        return frame
    except Exception as e:
        print("[get_frame] Error decodificando frame:", e)
        return None

def send_mouse(x, y, action):
    payload = {"password": PASSWORD, "action": action, "x": int(x), "y": int(y)}
    try:
        requests.post(SERVER_BASE + "/mouse", json=payload, timeout=5)
    except Exception as e:
        print("[send_mouse] Error:", e)

def send_text(text):
    payload = {"password": PASSWORD, "text": text}
    try:
        requests.post(SERVER_BASE + "/keyboard", json=payload, timeout=5)
    except Exception as e:
        print("[send_text] Error:", e)

def on_mouse(event, mx, my, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        print(f"[CLICK IZQ] ({mx},{my})")
        send_mouse(mx, my, "click_left")
    elif event == cv2.EVENT_RBUTTONDOWN:
        print(f"[CLICK DER] ({mx},{my})")
        send_mouse(mx, my, "click_right")

def main():
    print("Controles: ESC salir | t = enviar texto")
    cv2.namedWindow("REMOTE")
    cv2.setMouseCallback("REMOTE", on_mouse)

    while True:
        frame = get_frame()
        if frame is None:
            placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(placeholder, "Sin imagen / conectando...", (20,40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255,255,255), 2, cv2.LINE_AA)
            cv2.imshow("REMOTE", placeholder)
        else:
            cv2.imshow("REMOTE", frame)

        key = cv2.waitKey(30) & 0xFF
        if key == 27:
            break
        if key == ord('t'):
            try:
                texto = input("Texto a mandar a la otra PC: ")
                if texto.strip():
                    send_text(texto)
            except Exception as e:
                print("[main] Error leyendo texto local:", e)

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
