#!/usr/bin/env python3
"""
keybridge_joystick.py — Gamepad (e.g. VR-PARK over Bluetooth) + PC keyboard -> Doom on the PYNQ-Z2

Same as keybridge.py, but it also reads a gamepad/joystick connected to the PC.
The board receives exactly the same as before: [0xFA, pressed, doom_key] packets over the UART.

    py -m pip install pygame-ce pyserial
    py keybridge_joystick.py --test          (shows the number sent by each button; no board needed)
    py keybridge_joystick.py COMx            (play; COMx = the board's higher-numbered port)

Options:
    --strafe      the stick's horizontal axis strafes instead of turning
    --classic     disables WASD on the keyboard (as in keybridge.py)
    --deadzone X  stick dead zone (0..1, default 0.5)
    --invert-x    inverts the stick's left/right (gamepad held in another orientation)
    --invert-y    inverts the stick's up/down

VR-PARK: put it in GAMEPAD mode (on many models, hold @ + B while switching it on;
depending on the model it may be @ + A or @ + C; check the leaflet). In mouse or music
mode Windows does not see it as a gamepad.
Every gamepad numbers its buttons differently: use --test and adjust BUTTON_MAP below.
"""
import argparse
import os
import sys
import threading

# Receive gamepad events even when the window does not have focus
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")

import pygame
import serial

from keybridge import (translate, KEY_UPARROW, KEY_DOWNARROW, KEY_LEFTARROW, KEY_RIGHTARROW,
                       KEY_STRAFE_L, KEY_STRAFE_R, KEY_USE, KEY_FIRE, KEY_ESCAPE, KEY_ENTER,
                       KEY_TAB, KEY_RSHIFT)

# --- Gamepad button mapping (adjust it with --test) --------------------------
# Button number -> Doom key
#BUTTON_MAP = {
#    0: KEY_FIRE,       # B / main trigger       -> fire
#    1: KEY_USE,        # A                      -> use / open doors
#    2: KEY_RSHIFT,     # C / X                  -> run
#    3: KEY_ENTER,      # D / Y                  -> accept (menus)
#    4: KEY_FIRE,       # trigger / L1           -> fire
#    5: KEY_USE,        # trigger / R1           -> use
#    6: KEY_ESCAPE,     # Select / Back          -> menu
#    7: KEY_ESCAPE,     # Start                  -> menu
#    8: KEY_TAB,        # extra button           -> map
#    9: KEY_TAB,
#}

# VR-PARK gamepad held vertically
BUTTON_MAP = {
    0: KEY_FIRE,       # B / main trigger       -> fire
    3: KEY_USE,        # A                      -> use / open doors
    4: KEY_RSHIFT,     # C / X                  -> run
    1: KEY_ENTER,      # D / Y                  -> accept (menus)
    11: KEY_ESCAPE,    # Select / Back          -> menu
}

# Stick axes (gamepad held horizontally)
#AXIS_X = 0
#AXIS_Y = 1
# Invert an axis (True/False). Also with --invert-x / --invert-y
#INVERT_X = False
#INVERT_Y = False

# Stick axes (gamepad held vertically)
AXIS_X = 1
AXIS_Y = 0
# Invert an axis (True/False). Also with --invert-x / --invert-y. INVERT_X = True when held vertically.
INVERT_X = True
INVERT_Y = False
# ------------------------------------------------------------------------------


class Sender:
    """Counts presses per key: several sources (keyboard, stick, D-pad) may
    press the same Doom key; only the first 'press' and the last 'release'
    are sent."""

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
    """Turns an analogue/D-pad value into press/release events for two keys."""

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
    # Hysteresis: releasing requires going back below dz*0.7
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
    return (f"{j.get_name()}  [axes: {j.get_numaxes()}, buttons: {j.get_numbuttons()}, "
            f"hats: {j.get_numhats()}]")


def run_test():
    pygame.init()
    pygame.joystick.init()
    pygame.display.set_mode((420, 80))
    pygame.display.set_caption("Gamepad test - close the window to exit")
    joys = open_joysticks()
    if not joys:
        print("No gamepad detected. Is it paired and in GAMEPAD mode?")
    for j in joys.values():
        print("Gamepad:", describe(j))
    print("Press buttons and move the stick...\n")
    last_axis = {}
    clock = pygame.time.Clock()
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return
            if ev.type == pygame.JOYDEVICEADDED:
                j = pygame.joystick.Joystick(ev.device_index); j.init()
                joys[j.get_instance_id()] = j
                print("Gamepad connected:", describe(j))
            elif ev.type == pygame.JOYBUTTONDOWN:
                print(f"Button {ev.button} pressed   -> {BUTTON_MAP.get(ev.button, 'unassigned')!r}")
            elif ev.type == pygame.JOYAXISMOTION:
                v = round(ev.value, 1)
                if last_axis.get(ev.axis) != v:
                    last_axis[ev.axis] = v
                    print(f"Axis {ev.axis} = {v:+.1f}")
            elif ev.type == pygame.JOYHATMOTION:
                print(f"Hat {ev.hat} = {ev.value}")
        clock.tick(120)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port", nargs="?")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--strafe", action="store_true")
    ap.add_argument("--classic", action="store_true")
    ap.add_argument("--deadzone", type=float, default=0.5)
    ap.add_argument("--invert-x", action="store_true", help="invert the stick's left/right")
    ap.add_argument("--invert-y", action="store_true", help="invert the stick's up/down")
    args = ap.parse_args()

    if args.test:
        run_test()
        return
    if not args.port:
        ap.error("give the port, e.g.: py keybridge_joystick.py COM5   (use the board's higher-numbered port, or --test)")

    ser = serial.Serial(args.port, args.baud, timeout=0.05)
    threading.Thread(target=reader, args=(ser,), daemon=True).start()
    snd = Sender(ser)

    pygame.init()
    pygame.joystick.init()
    screen = pygame.display.set_mode((460, 130))
    pygame.display.set_caption("PYNQ-Z2 DOOM - gamepad + keyboard")
    font = pygame.font.Font(None, 24)
    joys = open_joysticks()

    def draw():
        screen.fill((40, 0, 0))
        name = ", ".join(j.get_name() for j in joys.values()) or "none (GAMEPAD mode?)"
        lines = [f"Gamepad: {name}",
                 "Stick/D-pad move · buttons: see BUTTON_MAP",
                 "The keyboard works while this window has focus"]
        for i, t in enumerate(lines):
            screen.blit(font.render(t, True, (255, 200, 120)), (12, 16 + 34 * i))
        pygame.display.flip()

    draw()
    for j in joys.values():
        print("Gamepad:", describe(j))

    x_neg, x_pos = (KEY_STRAFE_L, KEY_STRAFE_R) if args.strafe else (KEY_LEFTARROW, KEY_RIGHTARROW)
    stick_x = Direction(snd, x_neg, x_pos)
    stick_y = Direction(snd, KEY_UPARROW, KEY_DOWNARROW)      # stick up = negative value
    hat_x = Direction(snd, KEY_LEFTARROW, KEY_RIGHTARROW)
    hat_y = Direction(snd, KEY_DOWNARROW, KEY_UPARROW)        # D-pad up = +1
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

            # --- Gamepad ---
            if ev.type == pygame.JOYDEVICEADDED:
                j = pygame.joystick.Joystick(ev.device_index); j.init()
                joys[j.get_instance_id()] = j
                print("Gamepad connected:", describe(j)); draw()
            elif ev.type == pygame.JOYDEVICEREMOVED:
                joys.pop(ev.instance_id, None)
                snd.release_all()
                for d in (stick_x, stick_y, hat_x, hat_y): d.state = 0
                print("Gamepad disconnected"); draw()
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

            # --- Keyboard (window in the foreground) ---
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
                # release only keyboard keys (the gamepad keeps working)
                for k in list(keys_down):
                    c = translate(k, args.classic)
                    if c is not None:
                        snd.release(c)
                keys_down.clear()

        clock.tick(250)


if __name__ == "__main__":
    main()