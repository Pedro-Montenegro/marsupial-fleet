"""Copia o camera_info para junto das imagens descomprimidas no notebook (/viz)."""
import rclpy
from rclpy.qos import qos_profile_sensor_data as BE
from sensor_msgs.msg import CameraInfo
rclpy.init(); n=rclpy.create_node("viz_info")
for o,d in (("/camera/camera/aligned_depth_to_color/camera_info","/viz/depth/camera_info"),("/camera/camera/color/camera_info","/viz/color/camera_info")):
    p=n.create_publisher(CameraInfo,d,10); n.create_subscription(CameraInfo,o,p.publish,BE)
try: rclpy.spin(n)
except KeyboardInterrupt: pass
