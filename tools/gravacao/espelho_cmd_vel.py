#!/usr/bin/env python3
"""Espelha /cmd_vel do robo real no gemeo digital, em MAO UNICA.

Dois processos: um so ASSINA no dominio de origem, o outro so PUBLICA no dominio
da simulacao (77, restrito a esta maquina). Entre eles ha um pipe de um sentido,
entao nada da simulacao chega ao robo.
Sem comando por 0,5 s (mesmo cmd_timeout da base real), manda zero ao gemeo.

  ao vivo:  python3 espelho_cmd_vel.py --origem 111
  bag:      python3 espelho_cmd_vel.py --origem 78 --origem-local
            ROS_DOMAIN_ID=78 ROS_LOCALHOST_ONLY=1 ros2 bag play BAG --topics /cmd_vel
"""
import argparse, multiprocessing as mp, os, time


def receptor(tx, dominio, local):
    os.environ["ROS_DOMAIN_ID"] = str(dominio)
    os.environ["ROS_LOCALHOST_ONLY"] = "1" if local else "0"
    import rclpy
    from geometry_msgs.msg import Twist
    from rclpy.qos import QoSProfile, ReliabilityPolicy
    rclpy.init()
    n = rclpy.create_node("espelho_receptor")
    qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
    n.create_subscription(Twist, "/cmd_vel", lambda m: tx.send((m.linear.x, m.angular.z)), qos)
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass


def emissor(rx, dominio, limite):
    os.environ["ROS_DOMAIN_ID"] = str(dominio)
    os.environ["ROS_LOCALHOST_ONLY"] = "1"
    import rclpy
    from geometry_msgs.msg import Twist
    rclpy.init()
    n = rclpy.create_node("espelho_emissor")
    pub = n.create_publisher(Twist, "/cmd_vel", 10)
    ultimo, parado, total, aviso = 0.0, True, 0, time.monotonic()
    try:
        while rclpy.ok():
            if rx.poll(0.05):
                v, w = rx.recv()
                m = Twist(); m.linear.x = v; m.angular.z = w
                pub.publish(m)
                ultimo, parado, total = time.monotonic(), False, total + 1
            elif not parado and time.monotonic() - ultimo > limite:
                pub.publish(Twist()); parado = True
                print("sem comando da origem: gemeo parado", flush=True)
            if time.monotonic() - aviso > 5:
                print(f"comandos espelhados: {total}", flush=True); aviso = time.monotonic()
    except (KeyboardInterrupt, EOFError):
        pass


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--origem", type=int, default=111)
    a.add_argument("--origem-local", action="store_true")
    a.add_argument("--destino", type=int, default=77)
    a.add_argument("--limite", type=float, default=0.5)
    o = a.parse_args()
    if o.origem == o.destino:
        a.error("origem e destino precisam ser dominios diferentes")
    mp.set_start_method("spawn")
    rx, tx = mp.Pipe(duplex=False)
    p = mp.Process(target=receptor, args=(tx, o.origem, o.origem_local), daemon=True)
    p.start(); tx.close()
    emissor(rx, o.destino, o.limite)
    p.terminate()
