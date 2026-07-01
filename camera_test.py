"""Utilidad para encontrar la cámara.

  python camera_test.py          → lista los índices de cámara disponibles
  python camera_test.py 1        → muestra preview del índice 1 (ESC para salir)
"""
import sys

import cv2


def listar():
    print("Buscando cámaras en los índices 0-5...")
    encontradas = []
    for i in range(6):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if cap.isOpened():
            ok, frame = cap.read()
            if ok:
                h, w = frame.shape[:2]
                print(f"  Índice {i}: OK ({w}x{h})")
                encontradas.append(i)
            else:
                print(f"  Índice {i}: abre pero no entrega imagen")
        cap.release()
    if not encontradas:
        print("No se encontró ninguna cámara.")
        print("Si vas a usar el celular como webcam, conectalo primero")
        print("(Windows 11: Configuración > Dispositivos móviles, o Iriun/DroidCam).")
    else:
        print(f"\nUsá uno de estos índices en config.json: {encontradas}")


def preview(indice):
    cap = cv2.VideoCapture(indice, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print(f"No se pudo abrir la cámara {indice}.")
        return
    print("Mostrando preview. ESC para salir.")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        cv2.imshow(f"Camara {indice}", cv2.flip(frame, 1))
        if cv2.waitKey(1) & 0xFF == 27:
            break
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        preview(int(sys.argv[1]))
    else:
        listar()
