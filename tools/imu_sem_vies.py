#!/usr/bin/env python3
"""Remove o vies do giroscopio da D435i.
Mede a media do giro nos primeiros 5 s (robo parado) e, depois, reajusta (EMA lenta)
sempre que cmd_vel ficar zerado por >2 s. Publica /imu/sem_vies (mesmo frame)."""
import time, rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data as BE
from sensor_msgs.msg import Imu
from geometry_msgs.msg import Twist
class N(Node):
    def __init__(self):
        super().__init__("imu_sem_vies")
        self.b = [0.0, 0.0, 0.0]; self.acc = []; self.t0 = time.time(); self.parado_desde = time.time()
        self.pub = self.create_publisher(Imu, "/imu/sem_vies", BE)
        self.create_subscription(Imu, "/camera/camera/imu", self.cb, BE)
        self.create_subscription(Twist, "/cmd_vel", self.cmd, 10)
        self.create_timer(10.0, lambda: self.get_logger().info(f"vies (deg/s) x={self.b[0]*57.3:+.3f} y={self.b[1]*57.3:+.3f} z={self.b[2]*57.3:+.3f}"))
    def cmd(self, m):
        if abs(m.linear.x) > 1e-3 or abs(m.angular.z) > 1e-3: self.parado_desde = time.time()
    def cb(self, m):
        w = (m.angular_velocity.x, m.angular_velocity.y, m.angular_velocity.z)
        now = time.time()
        if now - self.t0 < 5.0:
            self.acc.append(w); return
        if self.acc:
            n = len(self.acc); self.b = [sum(a[i] for a in self.acc)/n for i in range(3)]; self.acc = []
            self.get_logger().info(f"vies inicial medido com {n} amostras")
        if now - self.parado_desde > 2.0:
            a = 0.002; self.b = [(1-a)*self.b[i] + a*w[i] for i in range(3)]
        m.angular_velocity.x -= self.b[0]; m.angular_velocity.y -= self.b[1]; m.angular_velocity.z -= self.b[2]
        self.pub.publish(m)
rclpy.init(); rclpy.spin(N())
