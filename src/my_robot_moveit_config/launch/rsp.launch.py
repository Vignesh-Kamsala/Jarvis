"""
Robot State Publisher Launch File for my_robot
Publishes robot description and TF transforms
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Package directory
    moveit_config_pkg = 'my_robot_moveit_config'
    pkg_share = get_package_share_directory(moveit_config_pkg)
    
    # Declare arguments
    use_gazebo = DeclareLaunchArgument(
        'use_gazebo',
        default_value='false',
        description='Use Gazebo simulation'
    )
    
    use_rviz_sim = DeclareLaunchArgument(
        'use_rviz_sim',
        default_value='true',
        description='Use RViz mock simulation'
    )
    
    # URDF file path
    urdf_file = os.path.join(pkg_share, 'config', 'my_robot.urdf.xacro')
    
    # Process xacro
    robot_description_content = Command([
        'xacro ', urdf_file,
        ' use_gazebo:=', LaunchConfiguration('use_gazebo'),
        ' use_rviz_sim:=', LaunchConfiguration('use_rviz_sim')
    ])
    
    robot_description = {'robot_description': robot_description_content}
    
    # Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[robot_description],
    )
    
    return LaunchDescription([
        use_gazebo,
        use_rviz_sim,
        robot_state_publisher,
    ])
