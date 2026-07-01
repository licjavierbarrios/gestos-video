"""Mapeo gesto → tecla simulada a nivel sistema (funciona sobre cualquier app)."""
from pynput.keyboard import Controller, Key

import detector

_teclado = Controller()

# Swipe vertical = YouTube Shorts (↑/↓) · Swipe horizontal = Facebook (←/→)
# Puño = Espacio (pausa/play)
_MAPA = {
    detector.SWIPE_DOWN: Key.down,
    detector.SWIPE_UP: Key.up,
    detector.SWIPE_RIGHT: Key.right,
    detector.SWIPE_LEFT: Key.left,
    detector.PAUSE: Key.space,
    # Volumen del sistema (Windows): funciona aunque el navegador no tenga foco
    detector.VOL_UP: Key.media_volume_up,
    detector.VOL_DOWN: Key.media_volume_down,
}


def ejecutar(gesto):
    tecla = _MAPA.get(gesto)
    if tecla is not None:
        _teclado.press(tecla)
        _teclado.release(tecla)
