"""HUD del preview: paneles semitransparentes con texto TrueType (Pillow).

Todo el estilo visual (colores, fuentes, tamaños, radios, transparencias,
animaciones e iconos) vive en theme.json — este módulo solo renderiza.
"""
import json
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_DIRS = [Path(__file__).parent / "fonts", Path("C:/Windows/Fonts")]


def _buscar_fuente(nombres):
    """Devuelve la ruta del primer archivo de fuente disponible de la lista."""
    for nombre in nombres:
        for carpeta in FONT_DIRS:
            ruta = carpeta / nombre
            if ruta.exists():
                return str(ruta)
    return None


def _suavizar(p):
    """Smoothstep: interpolación con aceleración/desaceleración suave."""
    return p * p * (3 - 2 * p)


class HUD:
    def __init__(self, base_dir):
        with open(Path(base_dir) / "theme.json", encoding="utf-8") as f:
            self.theme = json.load(f)
        self._font_paths = {rol: _buscar_fuente(lista)
                            for rol, lista in self.theme["fonts"].items()}
        self._fonts = {}
        self.accion = None
        self.accion_t = 0.0

    # ------------------------------------------------------------------ fuentes

    def _font(self, rol, size):
        clave = (rol, int(size))
        if clave not in self._fonts:
            ruta = self._font_paths.get(rol)
            try:
                self._fonts[clave] = ImageFont.truetype(ruta, int(size))
            except (OSError, TypeError):
                self._fonts[clave] = ImageFont.load_default()
        return self._fonts[clave]

    # ------------------------------------------------------------------ eventos

    def notify(self, gesto):
        """Registra una acción detectada para mostrarla animada."""
        now = time.monotonic()
        anim = self.theme["animation"]
        if gesto == self.accion:
            t_ms = (now - self.accion_t) * 1000
            if t_ms < anim["pop_ms"] + anim["hold_ms"]:
                # Acción repetida (ej. volumen sostenido): extender la
                # visibilidad sin reiniciar el pop para que no titile
                self.accion_t = max(self.accion_t, now - anim["pop_ms"] / 1000)
                return
        self.accion = gesto
        self.accion_t = now

    # ------------------------------------------------------------------ render

    def draw(self, frame_bgr, activo, mano):
        """Dibuja el HUD sobre un frame BGR de OpenCV y lo devuelve."""
        img = Image.fromarray(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)).convert("RGBA")
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))

        self._panel_estado(capa, activo, mano)
        self._panel_accion(capa)

        img = Image.alpha_composite(img, capa)
        return cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2BGR)

    def _panel_estado(self, capa, activo, mano):
        t = self.theme["status_panel"]
        d = ImageDraw.Draw(capa)
        f_titulo = self._font("bold", t["title_size"])
        f_sub = self._font("text", t["subtitle_size"])

        titulo = t["active_text"] if activo else t["paused_text"]
        subtitulo = f"mano: {mano}"
        color_dot = tuple(t["active_rgb"] if activo else t["paused_rgb"])

        ancho_titulo = d.textlength(titulo, font=f_titulo)
        ancho_sub = d.textlength(subtitulo, font=f_sub)
        alto_titulo = t["title_size"]
        alto_sub = t["subtitle_size"]
        dot_d = t["dot_radius"] * 2

        ancho_int = max(dot_d + t["dot_gap"] + ancho_titulo, ancho_sub)
        alto_int = alto_titulo + t["line_spacing"] + alto_sub

        x0, y0 = t["margin_x"], t["margin_y"]
        x1 = x0 + t["padding_x"] * 2 + ancho_int
        y1 = y0 + t["padding_y"] * 2 + alto_int
        d.rounded_rectangle([x0, y0, x1, y1], radius=t["corner_radius"],
                            fill=tuple(t["bg_rgba"]))

        # Fila 1: punto de estado + título
        tx = x0 + t["padding_x"]
        ty = y0 + t["padding_y"]
        cy = ty + alto_titulo / 2 + 1
        d.ellipse([tx, cy - t["dot_radius"], tx + dot_d, cy + t["dot_radius"]],
                  fill=color_dot)
        d.text((tx + dot_d + t["dot_gap"], ty), titulo,
               font=f_titulo, fill=tuple(t["title_rgb"]))
        # Fila 2: gesto actual de la mano
        d.text((tx, ty + alto_titulo + t["line_spacing"]), subtitulo,
               font=f_sub, fill=tuple(t["subtitle_rgb"]))

    def _estado_animacion(self):
        """Devuelve (escala, alpha) de la acción actual, o None si no hay nada."""
        if self.accion is None:
            return None
        anim = self.theme["animation"]
        t = (time.monotonic() - self.accion_t) * 1000
        pop, hold, fade = anim["pop_ms"], anim["hold_ms"], anim["fade_out_ms"]

        if t < pop:
            p = t / pop
            if p < 0.6:  # crece: start → peak
                escala = anim["pop_start_scale"] + \
                    (anim["pop_peak_scale"] - anim["pop_start_scale"]) * _suavizar(p / 0.6)
            else:        # se asienta: peak → 1.0
                escala = anim["pop_peak_scale"] + \
                    (1.0 - anim["pop_peak_scale"]) * _suavizar((p - 0.6) / 0.4)
            alpha = min(1.0, t / anim["fade_in_ms"])
            return escala, alpha
        if t < pop + hold:
            return 1.0, 1.0
        if t < pop + hold + fade:
            return 1.0, 1.0 - _suavizar((t - pop - hold) / fade)
        self.accion = None
        return None

    def _panel_accion(self, capa):
        estado = self._estado_animacion()
        if estado is None:
            return
        escala, alpha = estado
        info = self.theme["actions"].get(self.accion)
        if info is None:
            return
        t = self.theme["action_panel"]

        icon_size = max(8, int(t["icon_size"] * escala))
        label_size = max(6, int(t["label_size"] * escala))
        f_icono = self._font("icon", icon_size)
        f_label = self._font("bold", label_size)

        # Capa propia para poder aplicar el alpha global (fade in/out)
        tmp = Image.new("RGBA", capa.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(tmp)

        bb_icono = d.textbbox((0, 0), info["icon"], font=f_icono, embedded_color=True)
        w_icono, h_icono = bb_icono[2] - bb_icono[0], bb_icono[3] - bb_icono[1]
        w_label = d.textlength(info["label"], font=f_label)
        gap = int(t["gap"] * escala)
        pad_x = int(t["padding_x"] * escala)
        pad_y = int(t["padding_y"] * escala)

        w_int = max(w_icono, w_label)
        h_int = h_icono + gap + label_size
        cx = capa.width / 2
        cy = capa.height * t["center_y_ratio"]
        x0, y0 = cx - w_int / 2 - pad_x, cy - h_int / 2 - pad_y
        x1, y1 = cx + w_int / 2 + pad_x, cy + h_int / 2 + pad_y
        d.rounded_rectangle([x0, y0, x1, y1],
                            radius=int(t["corner_radius"] * escala),
                            fill=tuple(t["bg_rgba"]))

        iy = cy - h_int / 2
        try:
            d.text((cx - w_icono / 2 - bb_icono[0], iy - bb_icono[1]), info["icon"],
                   font=f_icono, embedded_color=True, fill=tuple(t["label_rgb"]))
        except (OSError, ValueError):
            d.text((cx - w_icono / 2 - bb_icono[0], iy - bb_icono[1]), info["icon"],
                   font=f_icono, fill=tuple(t["label_rgb"]))
        d.text((cx - w_label / 2, iy + h_icono + gap), info["label"],
               font=f_label, fill=tuple(t["label_rgb"]))

        if alpha < 1.0:
            tmp.putalpha(tmp.getchannel("A").point(lambda v: int(v * alpha)))
        capa.alpha_composite(tmp)
