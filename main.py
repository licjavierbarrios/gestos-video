"""Control de videos por gestos de mano.

Swipe vertical (palma abierta)   → ↑/↓  (YouTube Shorts)
Swipe horizontal (palma abierta) → ←/→ (Facebook Reels)
Puño cerrado sostenido           → Espacio (pausa/play)
Pulgar arriba/abajo sostenido    → Volumen del sistema +/- (repite mientras dure)

Ctrl+Alt+G activa/desactiva la detección. ESC o Q en la ventana de preview cierra.
"""
import json
import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from pynput import keyboard

import actions
from detector import GestureDetector
from hud import HUD

BASE = Path(__file__).parent
MODELO = BASE / "models" / "gesture_recognizer.task"

BACKENDS = {"dshow": cv2.CAP_DSHOW, "msmf": cv2.CAP_MSMF, "any": cv2.CAP_ANY}

# Conexiones entre los 21 landmarks de la mano (mp.solutions ya no existe en 0.10.35)
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),          # pulgar
    (0, 5), (5, 6), (6, 7), (7, 8),          # índice
    (5, 9), (9, 10), (10, 11), (11, 12),     # medio
    (9, 13), (13, 14), (14, 15), (15, 16),   # anular
    (13, 17), (17, 18), (18, 19), (19, 20),  # meñique
    (0, 17),                                 # palma
]


def cargar_config():
    with open(BASE / "config.json", encoding="utf-8") as f:
        return json.load(f)


def abrir_camara(cfg):
    backend = BACKENDS.get(cfg.get("camera_backend", "any"), cv2.CAP_ANY)
    cap = cv2.VideoCapture(cfg["camera_index"], backend)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg["frame_width"])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg["frame_height"])
    return cap


def dibujar_mano(frame, landmarks):
    h, w = frame.shape[:2]
    puntos = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]
    for a, b in HAND_CONNECTIONS:
        cv2.line(frame, puntos[a], puntos[b], (0, 200, 0), 2)
    for p in puntos:
        cv2.circle(frame, p, 3, (0, 120, 255), -1)


def main():
    cfg = cargar_config()

    estado = {"activo": True}

    def alternar():
        estado["activo"] = not estado["activo"]
        print("Detección:", "ACTIVADA" if estado["activo"] else "PAUSADA")

    hotkeys = keyboard.GlobalHotKeys({cfg["hotkey_toggle"]: alternar})
    hotkeys.start()

    opciones = vision.GestureRecognizerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(MODELO)),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        # Confianzas bajas para detectar la mano a ~3 m (queda chica en el frame)
        min_hand_detection_confidence=0.3,
        min_hand_presence_confidence=0.3,
        min_tracking_confidence=0.3,
    )
    recognizer = vision.GestureRecognizer.create_from_options(opciones)
    det = GestureDetector(cfg)
    hud = HUD(BASE)

    cap = abrir_camara(cfg)
    if not cap.isOpened():
        print(f"ERROR: no se pudo abrir la cámara {cfg['camera_index']}.")
        print("Ejecutá 'python camera_test.py' para ver los índices disponibles")
        print("y ajustá camera_index en config.json.")
        sys.exit(1)

    print("Control por gestos iniciado.")
    print(f"  Hotkey activar/desactivar: {cfg['hotkey_toggle']}")
    print("  ESC o Q en la ventana de preview para salir.")

    t_inicio = time.monotonic()

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("La cámara dejó de entregar imagen. Cerrando.")
                break
            if cfg["mirror"]:
                frame = cv2.flip(frame, 1)

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            ts_ms = int((time.monotonic() - t_inicio) * 1000)
            res = recognizer.recognize_for_video(mp_img, ts_ms)

            centro = None
            nombre = "None"
            landmarks = None
            ancho_mano = 0.0
            if res.hand_landmarks:
                landmarks = res.hand_landmarks[0]
                # Coordenadas corregidas por aspecto para que las distancias
                # horizontales y verticales sean comparables físicamente
                aspecto = frame.shape[1] / frame.shape[0]
                # Landmark 9: base del dedo medio ≈ centro de la palma
                centro = (landmarks[9].x * aspecto, landmarks[9].y)
                # Ancho de palma: base del índice (5) a base del meñique (17)
                dx = (landmarks[5].x - landmarks[17].x) * aspecto
                dy = landmarks[5].y - landmarks[17].y
                ancho_mano = (dx * dx + dy * dy) ** 0.5
                if res.gestures and res.gestures[0]:
                    nombre = res.gestures[0][0].category_name

            if estado["activo"]:
                gesto = det.update(centro, nombre, ancho_mano)
                if gesto:
                    actions.ejecutar(gesto)
                    hud.notify(gesto)
                    print("Gesto:", gesto)

            if cfg["show_preview"]:
                if landmarks:
                    dibujar_mano(frame, landmarks)
                frame = hud.draw(frame, estado["activo"], nombre)
                cv2.imshow("Gestos - video", frame)
                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q")):
                    break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        recognizer.close()
        hotkeys.stop()


if __name__ == "__main__":
    main()
