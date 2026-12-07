#!/usr/bin/env python3
"""Gamepad virtual: teclado -> sensor_msgs/Joy (layout Xbox do joy_node).

Feito para alimentar o MESMO gamepad_teleop do robô real
(marsupial_robot_base/config/gamepad_teleop.yaml), então valem as mesmas
regras: homem-morto (LB), turbo (RB), rampa de aceleração e timeout.

Teclas (a janela precisa estar em foco):
    W / S  ou  ↑ / ↓   analógico esquerdo vertical   (axes[1])
    A / D  ou  ← / →   analógico esquerdo horizontal (axes[0])
    Espaço (segurar)   LB = homem-morto              (buttons[4])
    Shift  (segurar)   RB = turbo                    (buttons[5])
    Enter              trava/destrava o LB (conveniência; não existe no real)
    Esc                solta tudo

Perdeu o foco ou fechou a janela: tudo solto e /joy para, e o
gamepad_teleop zera o /cmd_vel pelo joy_timeout.
"""
import tkinter as tk

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from sensor_msgs.msg import Joy

N_AXES = 8      # Xbox no joy_node: LX, LY, LT, RX, RY, RT, DX, DY
N_BUTTONS = 11  # A B X Y LB RB Back Start Guide LS RS
AXIS_ANG, AXIS_LIN = 0, 1
BTN_LB, BTN_RB = 4, 5
RELEASE_DEBOUNCE_MS = 40  # filtra o auto-repeat do X (release+press falsos)

KEYS_UP = {"w", "up"}
KEYS_DOWN = {"s", "down"}
KEYS_LEFT = {"a", "left"}
KEYS_RIGHT = {"d", "right"}
KEYS_LB = {"space"}
KEYS_RB = {"shift_l", "shift_r"}


class KeyboardGamepad(Node):
    def __init__(self):
        super().__init__("keyboard_gamepad")
        self.declare_parameter("joy_topic", "/joy")
        self.declare_parameter("cmd_vel_topic", "/cmd_vel")
        self.declare_parameter("rate_hz", 50.0)
        self.rate_ms = int(1000.0 / float(self.get_parameter("rate_hz").value))
        self.pub = self.create_publisher(
            Joy, self.get_parameter("joy_topic").value, 10)
        self.create_subscription(
            Twist, self.get_parameter("cmd_vel_topic").value, self._on_cmd, 10)
        self.cmd = Twist()

        self.pressed = set()
        self.pending_release = {}
        self.lb_latched = False

        self._build_ui()

    # ---------- UI ----------
    def _build_ui(self):
        self.root = tk.Tk()
        self.root.title("Marsupial - gamepad virtual")
        self.root.geometry("420x330")
        self.root.configure(bg="#1e1e1e")
        self.canvas = tk.Canvas(self.root, width=420, height=330,
                                bg="#1e1e1e", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.root.bind("<KeyPress>", self._on_press)
        self.root.bind("<KeyRelease>", self._on_release)
        self.root.bind("<FocusOut>", lambda _e: self._release_all())
        self.root.protocol("WM_DELETE_WINDOW", self._quit)
        self.root.after(self.rate_ms, self._tick)

    def _draw(self, lx, ly, lb, rb, focused):
        c = self.canvas
        c.delete("all")
        fg, dim = "#e0e0e0", "#666"
        # analógico
        cx, cy, r = 110, 130, 70
        c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=dim, width=2)
        px, py = cx - lx * r * 0.8, cy - ly * r * 0.8
        c.create_oval(px - 16, py - 16, px + 16, py + 16,
                      fill="#4aa3ff" if (lx or ly) else "#444", outline="")
        c.create_text(cx, cy + r + 18, text="analógico esq. (WASD / setas)",
                      fill=dim, font=("Sans", 9))
        # botões
        for i, (name, on, color, hint) in enumerate([
            ("LB  homem-morto", lb, "#3ecf6a",
             "Espaço" + ("  [TRAVADO]" if self.lb_latched else "")),
            ("RB  turbo", rb, "#ffb020", "Shift"),
        ]):
            y = 60 + i * 70
            c.create_rectangle(230, y, 400, y + 44,
                               fill=color if on else "#333", outline="")
            c.create_text(315, y + 15, text=name,
                          fill="#111" if on else fg, font=("Sans", 11, "bold"))
            c.create_text(315, y + 32, text=hint,
                          fill="#111" if on else dim, font=("Sans", 9))
        # saída do gamepad_teleop
        c.create_text(210, 255, fill=fg, font=("Mono", 11),
                      text=f"/cmd_vel  v = {self.cmd.linear.x:+.2f} m/s   "
                           f"w = {self.cmd.angular.z:+.2f} rad/s")
        status = ("Enter: trava LB   Esc: solta tudo" if focused
                  else "SEM FOCO - clique aqui para controlar")
        c.create_text(210, 290, text=status,
                      fill=dim if focused else "#ff5555", font=("Sans", 10))

    # ---------- teclado ----------
    @staticmethod
    def _key(event):
        return event.keysym.lower()

    def _on_press(self, event):
        k = self._key(event)
        job = self.pending_release.pop(k, None)
        if job is not None:
            self.root.after_cancel(job)  # era auto-repeat: ignora
            return
        if k == "escape":
            self._release_all()
            return
        if k == "return":
            self.lb_latched = not self.lb_latched
            return
        self.pressed.add(k)

    def _on_release(self, event):
        k = self._key(event)
        if k in self.pending_release:
            return
        self.pending_release[k] = self.root.after(
            RELEASE_DEBOUNCE_MS, self._do_release, k)

    def _do_release(self, k):
        self.pending_release.pop(k, None)
        self.pressed.discard(k)

    def _release_all(self):
        for job in self.pending_release.values():
            self.root.after_cancel(job)
        self.pending_release.clear()
        self.pressed.clear()
        self.lb_latched = False

    def _any(self, keys):
        return bool(self.pressed & keys)

    # ---------- ROS ----------
    def _on_cmd(self, msg):
        self.cmd = msg

    def _tick(self):
        rclpy.spin_once(self, timeout_sec=0.0)
        focused = self.root.focus_get() is not None
        ly = float(self._any(KEYS_UP)) - float(self._any(KEYS_DOWN))
        lx = float(self._any(KEYS_LEFT)) - float(self._any(KEYS_RIGHT))
        lb = self._any(KEYS_LB) or self.lb_latched
        rb = self._any(KEYS_RB)

        msg = Joy()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.axes = [0.0] * N_AXES
        msg.axes[2] = msg.axes[5] = 1.0  # gatilhos em repouso
        msg.axes[AXIS_ANG] = lx  # esquerda = +1 (convenção do joy_node)
        msg.axes[AXIS_LIN] = ly  # frente = +1
        msg.buttons = [0] * N_BUTTONS
        msg.buttons[BTN_LB] = int(lb)
        msg.buttons[BTN_RB] = int(rb)
        if focused:
            self.pub.publish(msg)

        self._draw(lx, ly, lb, rb, focused)
        self.root.after(self.rate_ms, self._tick)

    def _quit(self):
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main():
    rclpy.init()
    node = KeyboardGamepad()
    try:
        node.run()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
