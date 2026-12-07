"""Gêmeo digital do Marsupial: Gazebo Fortress + ponte ROS 2.

Substitui o hardware (odom_node_4wd, sllidar_node, realsense2_camera) e
publica os mesmos tópicos e frames do robô real, com use_sim_time.
O TF odom -> base_link continua vindo do EKF (sim_mapping.launch.py).

    ros2 launch marsupial_robot_gazebo sim.launch.py
    ros2 launch marsupial_robot_gazebo sim.launch.py headless:=true enable_camera:=true
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    SetEnvironmentVariable,
)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import (
    Command,
    LaunchConfiguration,
    PythonExpression,
)
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    desc_share = get_package_share_directory("marsupial_robot_description")
    gz_share = get_package_share_directory("marsupial_robot_gazebo")
    ros_gz_sim_share = get_package_share_directory("ros_gz_sim")

    world = LaunchConfiguration("world")
    headless = LaunchConfiguration("headless")
    enable_camera = LaunchConfiguration("enable_camera")
    use_meshes = LaunchConfiguration("use_meshes")
    use_rviz = LaunchConfiguration("use_rviz")

    robot_description = ParameterValue(
        Command([
            "xacro ", os.path.join(desc_share, "urdf", "marsupial.urdf.xacro"),
            " sim:=true",
            " enable_camera:=", enable_camera,
            " use_meshes:=", use_meshes,
        ]),
        value_type=str,
    )

    # package://marsupial_robot_description/... é resolvido a partir daqui
    resource_path = SetEnvironmentVariable(
        "IGN_GAZEBO_RESOURCE_PATH",
        os.pathsep.join(filter(None, [
            os.path.dirname(desc_share),
            os.environ.get("IGN_GAZEBO_RESOURCE_PATH", ""),
        ])),
    )

    gz_args = PythonExpression([
        "'-r ' + ('-s ' if '", headless, "' == 'true' else '') + '", world, "'",
    ])
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_share, "launch", "gz_sim.launch.py")
        ),
        launch_arguments={"gz_args": gz_args}.items(),
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{
            "robot_description": robot_description,
            "use_sim_time": True,
        }],
        output="screen",
    )

    spawn = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=[
            "-topic", "robot_description",
            "-name", "marsupial",
            "-x", LaunchConfiguration("x"),
            "-y", LaunchConfiguration("y"),
            "-z", "0.02",
            "-Y", LaunchConfiguration("yaw"),
        ],
        output="screen",
    )

    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="gz_bridge",
        parameters=[{
            "config_file": os.path.join(gz_share, "config", "bridge.yaml"),
            "use_sim_time": True,
        }],
        output="screen",
    )

    camera_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="gz_camera_bridge",
        condition=IfCondition(enable_camera),
        parameters=[{
            "config_file": os.path.join(gz_share, "config", "bridge_camera.yaml"),
            "use_sim_time": True,
        }],
        output="screen",
    )

    rviz = Node(
        package="rviz2",
        executable="rviz2",
        condition=IfCondition(use_rviz),
        arguments=[
            "-d", os.path.join(desc_share, "rviz", "marsupial.rviz"),
            "-f", LaunchConfiguration("rviz_fixed_frame"),
        ],
        parameters=[{"use_sim_time": True}],
        output="screen",
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            "world", default_value=os.path.join(gz_share, "worlds", "lab.sdf")),
        DeclareLaunchArgument(
            "headless", default_value="false",
            description="true: roda o Gazebo sem interface gráfica"),
        DeclareLaunchArgument(
            "enable_camera", default_value="false",
            description="Simula a imagem RGB-D da D435i (pesado sem GPU)"),
        DeclareLaunchArgument(
            "use_meshes", default_value="true",
            description="Usa as malhas do CAD (false = caixas e cilindros)"),
        DeclareLaunchArgument("use_rviz", default_value="true"),
        DeclareLaunchArgument("rviz_fixed_frame", default_value="odom"),
        DeclareLaunchArgument("x", default_value="0.0"),
        DeclareLaunchArgument("y", default_value="0.0"),
        DeclareLaunchArgument("yaw", default_value="0.0"),
        SetEnvironmentVariable("GZ_VERSION", "fortress"),
        resource_path,
        gazebo,
        robot_state_publisher,
        spawn,
        bridge,
        camera_bridge,
        rviz,
    ])
