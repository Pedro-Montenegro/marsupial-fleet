"""Controle remoto do robô real, emulado pelo teclado.

keyboard_gamepad (janela Tk) --/joy--> gamepad_teleop --/cmd_vel--> Gazebo

O gamepad_teleop e o gamepad_teleop.yaml são os mesmos do robô físico
(marsupial_robot_base), então o comportamento é o mesmo: segure LB (Espaço)
para andar, RB (Shift) para turbo.

    # terminal 1
    ros2 launch marsupial_robot_gazebo sim_mapping.launch.py
    # terminal 2
    ros2 launch marsupial_robot_gazebo sim_gamepad.launch.py
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    gamepad_config = os.path.join(
        get_package_share_directory("marsupial_robot_base"),
        "config", "gamepad_teleop.yaml")

    return LaunchDescription([
        Node(
            package="marsupial_robot_gazebo",
            executable="keyboard_gamepad.py",
            name="keyboard_gamepad",
            output="screen",
        ),
        Node(
            package="marsupial_robot_base",
            executable="gamepad_teleop",
            name="gamepad_teleop",
            output="screen",
            parameters=[gamepad_config],
        ),
    ])
