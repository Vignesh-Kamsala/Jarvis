"""
Controller Spawner Launch File for my_robot
Spawns joint_state_broadcaster and arm controller
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Package directory
    moveit_config_pkg = 'my_robot_moveit_config'
    pkg_share = get_package_share_directory(moveit_config_pkg)
    
    # Controller Manager namespace
    controller_manager = DeclareLaunchArgument(
        'controller_manager',
        default_value='/controller_manager',
        description='Controller manager namespace'
    )
    
    # Joint State Broadcaster Spawner
    joint_state_broadcaster_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'joint_state_broadcaster',
            '--controller-manager', LaunchConfiguration('controller_manager')
        ],
        output='screen',
    )
    
    # Arm Controller Spawner
    arm_controller_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'my_robot_controller',
            '--controller-manager', LaunchConfiguration('controller_manager')
        ],
        output='screen',
    )
    
    return LaunchDescription([
        controller_manager,
        joint_state_broadcaster_spawner,
        arm_controller_spawner,
    ])
