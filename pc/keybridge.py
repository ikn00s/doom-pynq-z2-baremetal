#!/usr/bin/env python3
"""
keybridge.py — Teclado del PC -> Doom en la PYNQ-Z2 por la UART (USB-PROG)

Abre una ventanita: mientras tenga el foco, cada pulsación y cada SOLTAR se
envían como paquetes de 3 bytes [0xFA, pressed, doom_keycode]. Así funcionan
correr+disparar+girar a la vez, como en un PC.
Además muestra en la consola todo lo que imprime la placa (log de Doom).

    pip install pygame-ce pyserial   (o pygame, si tu Python lo admite)
    python keybridge.py COMx            (Windows; COMx = el puerto de numero mas alto de la placa)
    python keybridge.py /dev/ttyUSB1    (Linux; la PYNQ-Z2 expone 2 puertos, suele ser el segundo)

Opciones:  --baud 115200   --classic  (desactiva WASD; flechas como el Doom original)
"""
import argparse
import sys
import threading

import pygame
import serial

# --- Códigos de tecla de Doom (doomkeys.h) -----------------------------------
KEY_RIGHTARROW, KEY_LEFTARROW, KEY_UPARROW, KEY_DOWNARROW = 0xAE, 0xAC, 0xAD, 0xAF
KEY_STRAFE_L, KEY_STRAFE_R, KEY_USE, KEY_FIRE = 0xA0, 0xA1, 0xA2, 0xA3
KEY_ESCAPE, KEY_ENTER, KEY_TAB, KEY_BACKSPACE, KEY_PAUSE = 27, 13, 9, 0x7F, 0xFF
KEY_RSHIFT, KEY_RCTRL, KEY_RALT = 0x80 + 0x36, 0x80 + 0x1D, 0x80 + 0x38
KEY_F = {i: 0x80 + c for i, c in zip(range(1, 13),
         [0x3B, 0x3C, 0x3D, 0x3E, 0x3F, 0x40, 0x41, 0x42, 0x43, 0x44, 0x57, 0x58])}

BASE_MAP = {
    pygame.K_UP: KEY_UPARROW, pygame.K_DOWN: KEY_DOWNARROW,
    pygame.K_LEFT: KEY_LEFTARROW, pygame.K_RIGHT: KEY_RIGHTARROW,
    pygame.K_LCTRL: KEY_FIRE, pygame.K_RCTRL: KEY_FIRE,
    pygame.K_SPACE: KEY_USE,
    pygame.K_LSHIFT: KEY_RSHIFT, pygame.K_RSHIFT: KEY_RSHIFT,     # correr
    pygame.K_LALT: KEY_RALT, pygame.K_RALT: KEY_RALT,             # strafe
    pygame.K_COMMA: KEY_STRAFE_L, pygame.K_PERIOD: KEY_STRAFE_R,
    pygame.K_ESCAPE: KEY_ESCAPE, pygame.K_RETURN: KEY_ENTER, pygame.K_KP_ENTER: KEY_ENTER,
    pygame.K_TAB: KEY_TAB, pygame.K_BACKSPACE: KEY_BACKSPACE, pygame.K_PAUSE: KEY_PAUSE,
    pygame.K_MINUS: ord('-'), pygame.K_EQUALS: ord('='),
}
BASE_MAP.update({getattr(pygame, f"K_F{i}"): code for i, code in KEY_F.items()})

WASD_MAP = {
    pygame.K_w: KEY_UPARROW, pygame.K_s: KEY_DOWNARROW,
    pygame.K_a: KEY_STRAFE_L, pygame.K_d: KEY_STRAFE_R,
    pygame.K_e: KEY_USE,
}


def translate(key, classic):
    if not classic and key in WASD_MAP:
        return WASD_MAP[key]
    if key in BASE_MAP:
        return BASE_MAP[key]
    if 32 <= key < 127:                       # letras, números (armas 1-7), y/n...
        return key
    return None


def reader(ser):
    while True:
        try:
            data = ser.read(256)
        except serial.SerialException:
            return
        if data:
            sys.stdout.write(data.decode("latin-1", "replace"))
            sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--classic", action="store_true")
    args = ap.parse_args()

    ser = serial.Serial(args.port, args.baud, timeout=0.05)
    threading.Thread(target=reader, args=(ser,), daemon=True).start()

    pygame.init()
    screen = pygame.display.set_mode((420, 120))
    pygame.display.set_caption("PYNQ-Z2 DOOM - teclado")
    font = pygame.font.Font(None, 24)   # fuente interna: evita escanear las fuentes del sistema
    lines = ["Haz clic aquí y juega mirando el monitor HDMI",
             "Flechas/WASD mover · Ctrl disparar · Espacio/E usar",
             "Shift correr · Alt strafe · 1-7 armas · Esc menú"]
    screen.fill((40, 0, 0))
    for i, t in enumerate(lines):
        screen.blit(font.render(t, True, (255, 200, 120)), (12, 14 + 32 * i))
    pygame.display.flip()

    down = set()
    clock = pygame.time.Clock()
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                for k in down:                       # soltar todo al salir
                    ser.write(bytes([0xFA, 0, k]))
                ser.close()
                return
            if ev.type in (pygame.KEYDOWN, pygame.KEYUP):
                code = translate(ev.key, args.classic)
                if code is None:
                    continue
                pressed = ev.type == pygame.KEYDOWN
                if pressed and code in down:         # ignora autorrepetición
                    continue
                (down.add if pressed else down.discard)(code)
                ser.write(bytes([0xFA, 1 if pressed else 0, code]))
            if ev.type == pygame.WINDOWFOCUSLOST:    # evita teclas "pegadas"
                for k in list(down):
                    ser.write(bytes([0xFA, 0, k]))
                down.clear()
        clock.tick(250)


if __name__ == "__main__":
    main()