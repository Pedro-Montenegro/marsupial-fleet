"""Mapeamento no gêmeo digital: Gazebo + EKF + slam_toolbox.

Reaproveita o mapping.launch.py do robô real, sem base e sem sensores
(o Gazebo faz o papel deles).

    ros2 launch marsupial_robot_gazebo sim_mapping.launch.py
    ros2 run teleop_twist_keyboard teleop_twist_keyboard
    ros2 run nav2_map_server map_saver_cli -f ~/maps/sim_lab
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    gz_share = get_package_share_directory("marsupial_robot_gazebo")
    nav_share = get_package_share_directory("marsupial_robot_navigation")

    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gz_share, "launch", "sim.launch.py")),
        launch_arguments={
            "headless": LaunchConfiguration("headless"),
            "enable_camera": LaunchConfiguration("enable_camera"),
            "use_rviz": LaunchConfiguration("use_rviz"),
            "rviz_fixed_frame": "map",
        }.items(),
    )

    mapping = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav_share, "launch", "mapping.launch.py")),
        launch_arguments={
            "use_sim_time": "true",
            "include_base": "false",
            "include_sensors": "false",
            "include_teleop": "false",
        }.items(),
    )

    return LaunchDescription([
        DeclareLaunchArgument("headless", default_value="false"),
        DeclareLaunchArgument("enable_camera", default_value="false"),
        DeclareLaunchArgument("use_rviz", default_value="true"),
        sim,
        mapping,
    ])
