#!/usr/bin/env python3
"""Comprime a cor da D435i em JPEG (roda NO ROBO).
O image_transport do robo publica imagens vazias: o no carrega OpenCV 4.5 e 4.8 juntos.
Publica /cor/image_raw/compressed com o mesmo header (tempo e frame) da imagem original."""
import io, rclpy
from PIL import Image as PI
from rclpy.qos import qos_profile_sensor_data as BE
from sensor_msgs.msg import CompressedImage, Image
rclpy.init(); n=rclpy.create_node("cor_jpeg"); p=n.create_publisher(CompressedImage,"/cor/image_raw/compressed",10)
def cb(m):
    b=io.BytesIO(); PI.frombuffer("RGB",(m.width,m.height),bytes(m.data),"raw","RGB",m.step,1).save(b,"JPEG",quality=85)
    c=CompressedImage(); c.header=m.header; c.format="rgb8; jpeg compressed bgr8"; c.data=b.getvalue(); p.publish(c)
n.create_subscription(Image,"/camera/camera/color/image_raw",cb,BE)
try: rclpy.spin(n)
except KeyboardInterrupt: pass
