"""Navegação no gêmeo digital: Gazebo + EKF + slam_toolbox + Nav2.

Usa o nav2_params.yaml e o mission_orchestrator do robô real. A pose vem
do slam_toolbox (mapeia enquanto navega). Mande metas pelo "2D Goal Pose"
do RViz.

    ros2 launch marsupial_robot_gazebo sim_navigation.launch.py
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    gz_share = get_package_share_directory("marsupial_robot_gazebo")
    nav_share = get_package_share_directory("marsupial_robot_navigation")

    mapping = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gz_share, "launch", "sim_mapping.launch.py")),
        launch_arguments={
            "headless": LaunchConfiguration("headless"),
            "enable_camera": LaunchConfiguration("enable_camera"),
            "use_rviz": LaunchConfiguration("use_rviz"),
        }.items(),
    )

    navigation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav_share, "launch", "navigation.launch.py")),
        launch_arguments={"use_sim_time": "true"}.items(),
    )

    return LaunchDescription([
        DeclareLaunchArgument("headless", default_value="false"),
        DeclareLaunchArgument("enable_camera", default_value="false"),
        DeclareLaunchArgument("use_rviz", default_value="true"),
        mapping,
        # Espera o slam_toolbox publicar map -> odom
        TimerAction(period=10.0, actions=[navigation]),
    ])
