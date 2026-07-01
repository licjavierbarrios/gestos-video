# Gestos-Video

Controlá YouTube Shorts y Facebook Reels con gestos de la mano frente a la cámara — pensado para pasar videos mientras comés, sin tocar nada.

## Gestos

| Gesto (con la palma abierta) | Acción | Tecla enviada |
|---|---|---|
| Mano de arriba → abajo | Siguiente video (YouTube Shorts) | `↓` |
| Mano de abajo → arriba | Video anterior (YouTube Shorts) | `↑` |
| Mano de izquierda → derecha | Siguiente video (Facebook) | `→` |
| Mano de derecha → izquierda | Video anterior (Facebook) | `←` |
| Puño cerrado (sostener ~medio segundo) | Pausa / Play | `Espacio` |
| Pulgar arriba 👍 (sostener) | Sube el volumen de Windows mientras lo sostengas | `Vol +` |
| Pulgar abajo 👎 (sostener) | Baja el volumen de Windows mientras lo sostengas | `Vol -` |

Los swipes solo cuentan si son **rápidos, amplios y con la palma abierta** — así los movimientos normales de comer no disparan nada.

**Importante:** la ventana del navegador con el video debe tener el foco (estar en primer plano), porque la app simula teclas.

## Requisitos

- Windows con Python 3.9+ (probado con 3.13)
- Una cámara que te vea las manos. Si no tenés webcam, usá el celular:
  - **Windows 11 nativo**: Configuración → Bluetooth y dispositivos → Dispositivos móviles → activar "Usar como cámara conectada"
  - O instalá **Iriun Webcam** / **DroidCam** (app en el celu + cliente en la PC)

## Instalación (ya hecha)

```
python -m venv venv
venv\Scripts\pip install -r requirements.txt
```

El modelo de MediaPipe ya está en `models\gesture_recognizer.task`.

## Uso

1. Conectá la cámara (o el celular como webcam).
2. Buscá el índice de la cámara:
   ```
   venv\Scripts\python camera_test.py
   ```
   Poné el índice que funcione en `config.json` → `camera_index`.
3. Ejecutá `run.bat` (o `venv\Scripts\python main.py`).
4. Abrí YouTube Shorts o Facebook Reels y hacé los gestos.

- **Ctrl+Alt+G**: activa/desactiva la detección sin cerrar la app.
- **ESC o Q** en la ventana de preview: cierra la app.

## Calibración (`config.json`)

| Clave | Qué hace | Si hay falsos positivos | Si no detecta tus swipes |
|---|---|---|---|
| `swipe.min_displacement_hands` | Anchos de mano que debe recorrer el swipe (funciona igual cerca o lejos de la cámara) | Subir (ej. 3.5) | Bajar (ej. 1.8) |
| `swipe.max_duration_s` | Qué tan rápido debe ser el swipe | Bajar | Subir |
| `swipe.cooldown_s` | Pausa entre gestos | Subir | — |
| `swipe.require_open_palm` | Exigir palma abierta durante el swipe | `true` (recomendado) | `false` si molesta |
| `fist.confirm_frames` | Frames seguidos de puño para pausar | Subir | Bajar |
| `volume.confirm_frames` | Frames seguidos de pulgar para empezar a cambiar volumen | Subir | Bajar |
| `volume.repeat_interval_s` | Cada cuánto repite el cambio de volumen sosteniendo el pulgar | — | Bajar para que suba/baje más rápido |
| `camera_index` / `camera_backend` | Qué cámara usar (`dshow`, `msmf`, `any`) | — | — |
| `show_preview` | Ventana con la imagen y el esqueleto de la mano | Útil para calibrar; poné `false` para uso diario | — |

## Licencia

MIT — ver [LICENSE](LICENSE). El modelo `gesture_recognizer.task` es de Google (MediaPipe), licencia Apache 2.0.

## Nota sobre Facebook

Los swipes horizontales mandan `←`/`→`. Si Facebook Reels en tu navegador no responde a las flechas, avisame y agregamos un perfil que detecte la ventana activa y haga clic en el botón "siguiente".
