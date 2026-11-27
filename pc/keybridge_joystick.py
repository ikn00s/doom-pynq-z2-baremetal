#!/usr/bin/env python3
"""
keybridge_joystick.py — Mando (p. ej. VR-PARK por Bluetooth) + teclado del PC -> Doom en la PYNQ-Z2

Igual que keybridge.py, pero además lee un mando/joystick conectado al PC.
La placa recibe lo mismo de siempre: paquetes [0xFA, pressed, tecla_doom] por la UART.

    py -m pip install pygame-ce pyserial
    py keybridge_joystick.py --test          (ver qué número envía cada botón; no necesita la placa)
    py keybridge_joystick.py COMx            (jugar; COMx = puerto de numero mas alto de la placa)

Opciones:
    --strafe      el eje horizontal del stick se desplaza de lado en vez de girar
    --classic     desactiva WASD en el teclado (como keybridge.py)
    --deadzone X  zona muerta del stick (0..1, por defecto 0.5)
    --invert-x    invierte izquierda/derecha del stick (mando sujeto en otra orientación)
    --invert-y    invierte arriba/abajo del stick

VR-PARK: ponlo en modo GAMEPAD (en muchos modelos se hace manteniendo @ + B al encenderlo;
según el modelo puede ser @ + A o @ + C; mira el folleto). En modo ratón o música
Windows no lo ve como mando.
Cada mando numera los botones de una forma: usa --test y ajusta BUTTON_MAP aquí abajo.
"""
import argparse
import os
import sys
import threading

# Recibir los eventos del mando aunque la ventana no tenga el foco
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")

import pygame
import serial

from keybridge import (translate, KEY_UPARROW, KEY_DOWNARROW, KEY_LEFTARROW, KEY_RIGHTARROW,
                       KEY_STRAFE_L, KEY_STRAFE_R, KEY_USE, KEY_FIRE, KEY_ESCAPE, KEY_ENTER,
                       KEY_TAB, KEY_RSHIFT)

# --- Asignación de botones del mando (ajústala con --test) ------------------
# Número de botón -> tecla de Doom
#BUTTON_MAP = {
#    0: KEY_FIRE,       # B / gatillo principal  -> disparar
#    1: KEY_USE,        # A                      -> usar / abrir puertas
#    2: KEY_RSHIFT,     # C / X                  -> correr
#    3: KEY_ENTER,      # D / Y                  -> aceptar (menús)
#    4: KEY_FIRE,       # gatillo / L1           -> disparar
#    5: KEY_USE,        # gatillo / R1           -> usar
#    6: KEY_ESCAPE,     # Select / Back          -> menú
#    7: KEY_ESCAPE,     # Start                  -> menú
#    8: KEY_TAB,        # botón extra            -> mapa
#    9: KEY_TAB,
#}

# Joystic VR-PARK en vertical
BUTTON_MAP = {
    0: KEY_FIRE,       # B / gatillo principal  -> disparar
    3: KEY_USE,        # A                      -> usar / abrir puertas
    4: KEY_RSHIFT,     # C / X                  -> correr
    1: KEY_ENTER,      # D / Y                  -> aceptar (menús)
    11: KEY_ESCAPE,     # Select / Back          -> menú
}

# Ejes del stick (si sujetas el mando en horizontal
#AXIS_X = 0
#AXIS_Y = 1
# Invertir el sentido de un eje (True/False). También con --invert-x / --invert-y
#INVERT_X = False
#INVERT_Y = False

# Ejes del stick (si sujetas el mando en vertical
AXIS_X = 1
AXIS_Y = 0
# Invertir el sentido de un eje (True/False). También con --invert-x / --invert-y. INVERT_X = TRUE para vertical.
INVERT_X = True
INVERT_Y = False
# ------------------------------------------------------------------------------


class Sender:
    """Cuenta pulsaciones por tecla: varias fuentes (teclado, stick, cruceta)
    pueden pulsar la misma tecla de Doom; solo se envía el primer 'pulsar'
    y el último 'soltar'."""

    def __init__(self, ser):
        self.ser = ser
        self.count = {}

    def _send(self, pressed, code):
        if self.ser:
            self.ser.write(bytes([0xFA, 1 if pressed else 0, code]))

    def press(self, code):
        n = self.count.get(code, 0)
        self.count[code] = n + 1
        if n == 0:
            self._send(True, code)

    def release(self, code):
        n = self.count.get(code, 0)
        if n <= 0:
            return
        self.count[code] = n - 1
        if n == 1:
            self._send(False, code)

    def release_all(self):
        for code, n in list(self.count.items()):
            if n > 0:
                self._send(False, code)
        self.count.clear()


class Direction:
    """Convierte un valor analógico/cruceta en pulsar/soltar de dos teclas."""

    def __init__(self, sender, neg_key, pos_key):
        self.s, self.neg, self.pos = sender, neg_key, pos_key
        self.state = 0                       # -1, 0, +1

    def set(self, value):
        if value == self.state:
            return
        if self.state == -1: self.s.release(self.neg)
        if self.state == +1: self.s.release(self.pos)
        if value == -1: self.s.press(self.neg)
        if value == +1: self.s.press(self.pos)
        self.state = value


def axis_to_dir(v, dz, current):
    # Histéresis: para soltar hace falta volver por debajo de dz*0.7
    if current != 0 and abs(v) > dz * 0.7 and (v > 0) == (current > 0):
        return current
    if v <= -dz: return -1
    if v >= dz:  return +1
    return 0


def reader(ser):
    while True:
        try:
            data = ser.read(256)
        except serial.SerialException:
            return
        if data:
            sys.stdout.write(data.decode("latin-1", "replace"))
            sys.stdout.flush()


def open_joysticks():
    joys = {}
    for i in range(pygame.joystick.get_count()):
        j = pygame.joystick.Joystick(i)
        j.init()
        joys[j.get_instance_id()] = j
    return joys


def describe(j):
    return (f"{j.get_name()}  [ejes: {j.get_numaxes()}, botones: {j.get_numbuttons()}, "
            f"crucetas: {j.get_numhats()}]")


def run_test():
    pygame.init()
    pygame.joystick.init()
    pygame.display.set_mode((420, 80))
    pygame.display.set_caption("Prueba del mando - cierra la ventana para salir")
    joys = open_joysticks()
    if not joys:
        print("No se detecta ningún mando. ¿Está emparejado y en modo GAMEPAD?")
    for j in joys.values():
        print("Mando:", describe(j))
    print("Pulsa botones y mueve el stick...\n")
    last_axis = {}
    clock = pygame.time.Clock()
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return
            if ev.type == pygame.JOYDEVICEADDED:
                j = pygame.joystick.Joystick(ev.device_index); j.init()
                joys[j.get_instance_id()] = j
                print("Mando conectado:", describe(j))
            elif ev.type == pygame.JOYBUTTONDOWN:
                print(f"Botón {ev.button} pulsado   -> {BUTTON_MAP.get(ev.button, 'sin asignar')!r}")
            elif ev.type == pygame.JOYAXISMOTION:
                v = round(ev.value, 1)
                if last_axis.get(ev.axis) != v:
                    last_axis[ev.axis] = v
                    print(f"Eje {ev.axis} = {v:+.1f}")
            elif ev.type == pygame.JOYHATMOTION:
                print(f"Cruceta {ev.hat} = {ev.value}")
        clock.tick(120)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port", nargs="?")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--strafe", action="store_true")
    ap.add_argument("--classic", action="store_true")
    ap.add_argument("--deadzone", type=float, default=0.5)
    ap.add_argument("--invert-x", action="store_true", help="invierte izquierda/derecha del stick")
    ap.add_argument("--invert-y", action="store_true", help="invierte arriba/abajo del stick")
    args = ap.parse_args()

    if args.test:
        run_test()
        return
    if not args.port:
        ap.error("indica el puerto, p. ej.: py keybridge_joystick.py COM5   (usa el puerto de numero mas alto de la placa, o --test)")

    ser = serial.Serial(args.port, args.baud, timeout=0.05)
    threading.Thread(target=reader, args=(ser,), daemon=True).start()
    snd = Sender(ser)

    pygame.init()
    pygame.joystick.init()
    screen = pygame.display.set_mode((460, 130))
    pygame.display.set_caption("PYNQ-Z2 DOOM - mando + teclado")
    font = pygame.font.Font(None, 24)
    joys = open_joysticks()

    def draw():
        screen.fill((40, 0, 0))
        name = ", ".join(j.get_name() for j in joys.values()) or "ninguno (¿modo GAMEPAD?)"
        lines = [f"Mando: {name}",
                 "Stick/cruceta mover · botones: ver BUTTON_MAP",
                 "El teclado funciona si esta ventana tiene el foco"]
        for i, t in enumerate(lines):
            screen.blit(font.render(t, True, (255, 200, 120)), (12, 16 + 34 * i))
        pygame.display.flip()

    draw()
    for j in joys.values():
        print("Mando:", describe(j))

    x_neg, x_pos = (KEY_STRAFE_L, KEY_STRAFE_R) if args.strafe else (KEY_LEFTARROW, KEY_RIGHTARROW)
    stick_x = Direction(snd, x_neg, x_pos)
    stick_y = Direction(snd, KEY_UPARROW, KEY_DOWNARROW)      # stick arriba = valor negativo
    hat_x = Direction(snd, KEY_LEFTARROW, KEY_RIGHTARROW)
    hat_y = Direction(snd, KEY_DOWNARROW, KEY_UPARROW)        # cruceta arriba = +1
    keys_down = set()
    sign_x = -1.0 if (INVERT_X ^ args.invert_x) else 1.0
    sign_y = -1.0 if (INVERT_Y ^ args.invert_y) else 1.0

    clock = pygame.time.Clock()
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                snd.release_all()
                ser.close()
                return

            # --- Mando ---
            if ev.type == pygame.JOYDEVICEADDED:
                j = pygame.joystick.Joystick(ev.device_index); j.init()
                joys[j.get_instance_id()] = j
                print("Mando conectado:", describe(j)); draw()
            elif ev.type == pygame.JOYDEVICEREMOVED:
                joys.pop(ev.instance_id, None)
                snd.release_all()
                for d in (stick_x, stick_y, hat_x, hat_y): d.state = 0
                print("Mando desconectado"); draw()
            elif ev.type in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP):
                code = BUTTON_MAP.get(ev.button)
                if code is not None:
                    (snd.press if ev.type == pygame.JOYBUTTONDOWN else snd.release)(code)
            elif ev.type == pygame.JOYAXISMOTION:
                if ev.axis == AXIS_X:
                    stick_x.set(axis_to_dir(sign_x * ev.value, args.deadzone, stick_x.state))
                elif ev.axis == AXIS_Y:
                    stick_y.set(axis_to_dir(sign_y * ev.value, args.deadzone, stick_y.state))
            elif ev.type == pygame.JOYHATMOTION:
                hx, hy = ev.value
                hat_x.set(hx)
                hat_y.set(hy)

            # --- Teclado (con la ventana en primer plano) ---
            elif ev.type in (pygame.KEYDOWN, pygame.KEYUP):
                code = translate(ev.key, args.classic)
                if code is None:
                    continue
                if ev.type == pygame.KEYDOWN:
                    if ev.key in keys_down:
                        continue
                    keys_down.add(ev.key)
                    snd.press(code)
                else:
                    if ev.key in keys_down:
                        keys_down.discard(ev.key)
                        snd.release(code)
            elif ev.type == pygame.WINDOWFOCUSLOST:
                # soltar solo las teclas del teclado (el mando sigue funcionando)
                for k in list(keys_down):
                    c = translate(k, args.classic)
                    if c is not None:
                        snd.release(c)
                keys_down.clear()

        clock.tick(250)


if __name__ == "__main__":
    main()