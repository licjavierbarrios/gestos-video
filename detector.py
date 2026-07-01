"""Detección de gestos: swipes direccionales y puño cerrado.

Recibe por frame el centro de la palma (normalizado 0-1) y el nombre del
gesto enlatado de MediaPipe ("Open_Palm", "Closed_Fist", etc.) y decide
si se produjo un gesto de control.
"""
import time
from collections import deque

SWIPE_DOWN = "swipe_abajo"
SWIPE_UP = "swipe_arriba"
SWIPE_RIGHT = "swipe_derecha"
SWIPE_LEFT = "swipe_izquierda"
PAUSE = "pausa"
VOL_UP = "volumen_mas"
VOL_DOWN = "volumen_menos"


class GestureDetector:
    def __init__(self, cfg):
        swipe = cfg["swipe"]
        self.min_disp_hands = swipe["min_displacement_hands"]
        self.max_duration = swipe["max_duration_s"]
        self.cooldown = swipe["cooldown_s"]
        self.require_palm = swipe["require_open_palm"]
        self.dominance = swipe["dominance_ratio"]

        fist = cfg["fist"]
        self.fist_frames_needed = fist["confirm_frames"]
        self.fist_cooldown = fist["cooldown_s"]

        vol = cfg["volume"]
        self.vol_frames_needed = vol["confirm_frames"]
        self.vol_repeat = vol["repeat_interval_s"]
        self.vol_name = None
        self.vol_count = 0
        self.vol_next_t = 0.0

        self.history = deque()  # (t, x, y, es_palma, ancho_mano)
        self.fist_count = 0
        self.blocked_until = 0.0

    def update(self, hand_center, gesture_name, hand_size=0.0, now=None):
        """Procesa un frame. Devuelve un gesto de control o None.

        hand_size es el ancho de la palma en coordenadas normalizadas: el
        umbral de swipe se mide en anchos de mano, así el gesto funciona
        igual cerca o lejos de la cámara.
        """
        if now is None:
            now = time.monotonic()

        if hand_center is None:
            self.history.clear()
            self.fist_count = 0
            return None

        if now < self.blocked_until:
            # En cooldown: no acumular movimiento viejo para el próximo ciclo
            self.history.clear()
            self.fist_count = 0
            return None

        # --- Pulgar arriba/abajo = volumen (repite mientras se sostiene) ---
        if gesture_name in ("Thumb_Up", "Thumb_Down"):
            if gesture_name == self.vol_name:
                self.vol_count += 1
            else:
                self.vol_name = gesture_name
                self.vol_count = 1
            self.fist_count = 0
            if self.vol_count >= self.vol_frames_needed and now >= self.vol_next_t:
                self.vol_next_t = now + self.vol_repeat
                return VOL_UP if gesture_name == "Thumb_Up" else VOL_DOWN
            return None
        self.vol_name = None
        self.vol_count = 0

        # --- Puño cerrado = pausa (requiere N frames consecutivos) ---
        if gesture_name == "Closed_Fist":
            self.fist_count += 1
            if self.fist_count >= self.fist_frames_needed:
                self._block(now, self.fist_cooldown)
                return PAUSE
        else:
            self.fist_count = 0

        # --- Swipes ---
        x, y = hand_center
        es_palma = gesture_name == "Open_Palm"
        self.history.append((now, x, y, es_palma, hand_size))
        while self.history and now - self.history[0][0] > self.max_duration:
            self.history.popleft()

        # Umbral adaptativo: N anchos de mano (invariante a la distancia)
        ancho_medio = sum(h[4] for h in self.history) / len(self.history)
        if ancho_medio <= 0:
            return None
        min_disp = self.min_disp_hands * ancho_medio

        _, x0, y0, _, _ = self.history[0]
        dx, dy = x - x0, y - y0
        adx, ady = abs(dx), abs(dy)
        if max(adx, ady) < min_disp:
            return None

        # Filtro anti-falsos-positivos: el swipe vale solo con palma abierta
        # (comiendo, la mano está en otra postura y no dispara nada)
        if self.require_palm:
            frames_palma = sum(1 for _, _, _, p, _ in self.history if p)
            if frames_palma < len(self.history) * 0.6:
                return None

        # El movimiento debe ser claramente horizontal o vertical
        if adx > ady * self.dominance:
            gesto = SWIPE_RIGHT if dx > 0 else SWIPE_LEFT
        elif ady > adx * self.dominance:
            gesto = SWIPE_DOWN if dy > 0 else SWIPE_UP
        else:
            return None

        self._block(now, self.cooldown)
        return gesto

    def _block(self, now, seconds):
        self.blocked_until = now + seconds
        self.history.clear()
        self.fist_count = 0
