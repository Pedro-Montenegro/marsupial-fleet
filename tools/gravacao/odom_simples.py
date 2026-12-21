#!/usr/bin/env python3
"""Odometria direta: distancia das rodas (vx de /wheel/odom) + giro do giroscopio (/imu/sem_vies).
Publica /odometry/filtered e TF odom -> base_link no lugar do EKF. NAO rodar junto com o EKF.
--so-cov: so republica /wheel/odom com covariancia realista em /wheel/odom_cov."""
import math, sys, rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data as BE
from sensor_msgs.msg import Imu
from tf2_ros import TransformBroadcaster
so_cov="--so-cov" in sys.argv; rclpy.init(); n=rclpy.create_node("odom_cov" if so_cov else "odom_simples")
seg=lambda h:h.stamp.sec+h.stamp.nanosec*1e-9
if so_cov:
    p=n.create_publisher(Odometry,"/wheel/odom_cov",10)
    def f(m): c=[0.]*36; c[0]=.01; c[7]=.001; c[35]=1.; m.twist.covariance=c; p.publish(m)
    n.create_subscription(Odometry,"/wheel/odom",f,BE)
else:
    p=n.create_publisher(Odometry,"/odometry/filtered",10); br=TransformBroadcaster(n); s=dict(x=0.,y=0.,yaw=0.,w=0.,ti=None,to=None,ya=0.)
    def imu(m):
        t=seg(m.header); w=-m.angular_velocity.y      # eixo y otico aponta para baixo
        if s["ti"] is not None and 0<t-s["ti"]<.5: s["yaw"]+=.5*(w+s["w"])*(t-s["ti"])
        s["ti"],s["w"]=t,w
    def roda(m):
        t=seg(m.header); v=m.twist.twist.linear.x
        if s["to"] is not None and 0<t-s["to"]<.5: a=.5*(s["ya"]+s["yaw"]); s["x"]+=v*(t-s["to"])*math.cos(a); s["y"]+=v*(t-s["to"])*math.sin(a)
        s["to"],s["ya"]=t,s["yaw"]
        o=Odometry(); o.header.stamp=m.header.stamp; o.header.frame_id="odom"; o.child_frame_id="base_link"; q=o.pose.pose; q.position.x,q.position.y=s["x"],s["y"]; q.orientation.z,q.orientation.w=math.sin(s["yaw"]/2),math.cos(s["yaw"]/2)
        o.twist.twist.linear.x=v; o.twist.twist.angular.z=s["w"]; p.publish(o)
        T=TransformStamped(); T.header=o.header; T.child_frame_id="base_link"; T.transform.translation.x,T.transform.translation.y=s["x"],s["y"]; T.transform.rotation=q.orientation; br.sendTransform(T)
    n.create_subscription(Imu,"/imu/sem_vies",imu,BE); n.create_subscription(Odometry,"/wheel/odom",roda,BE)
try: rclpy.spin(n)
except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException): pass
