#!/bin/bash --norc
source /opt/ros/humble/setup.bash; source ~/marsupial_fleet_ws/install/setup.bash
export ROS_DOMAIN_ID=111
L=~/logs_teste_20261221; mkdir -p $L; : > $L/pids
run() { n=$1; shift; setsid "$@" > $L/$n.log 2>&1 < /dev/null & echo "$n $!" | tee -a $L/pids; }
run camera ros2 launch realsense2_camera rs_launch.py camera_name:=camera camera_namespace:=camera enable_color:=true enable_depth:=true enable_infra1:=false enable_infra2:=false enable_gyro:=true enable_accel:=true unite_imu_method:=1 align_depth.enable:=true publish_tf:=true rgb_camera.color_profile:=640x480x15 depth_module.depth_profile:=640x480x15
run lidar ros2 launch marsupial_robot_sensors sensors.launch.py enable_realsense:=false
run controle ros2 launch marsupial_robot_base gamepad_teleop_4wd.launch.py include_base:=false
sleep 12
P=$(ps -eo pid,args | grep static_transform_publisher | grep "__node:=laser_tf " | grep -v grep | awk '{print $1}'); [ -n "$P" ] && kill -INT $P; sleep 1
run laser_tf ros2 run tf2_ros static_transform_publisher --x 0.31 --y 0 --z 0.585 --yaw -1.46957 --frame-id base_link --child-frame-id laser_link --ros-args -r __node:=laser_tf_sessao
run cor_jpeg python3 -u $L/cor_jpeg.py
run imu_vies python3 -u ~/marsupial_fleet_ws/src/tools/imu_sem_vies.py
sleep 7
for t in /scan /imu/sem_vies /cor/image_raw/compressed /camera/camera/aligned_depth_to_color/image_raw/compressedDepth /cmd_vel; do (echo "$t $(timeout 6 ros2 topic hz $t 2>&1 | grep average | tail -1)") & done; wait %?topic 2>/dev/null; sleep 7
ps -eo args | grep static_transform_publisher | grep laser_link | grep -v grep | grep -v bin/ros2 | cut -c1-150
grep -iE "hardware" $L/camera.log | tail -2 | cut -c60-170; cat $L/imu_vies.log
