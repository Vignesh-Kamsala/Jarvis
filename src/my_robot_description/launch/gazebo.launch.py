"""
Gazebo Launch File for my_robot
Launches Ignition Gazebo with the robot spawned in an empty world
Includes ROS2 Control and controller spawning
"""

import os
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, 
    IncludeLaunchDescription,
    TimerAction,
    SetEnvironmentVariable
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Package directories
    pkg_share = get_package_share_directory('my_robot_description')
    ros_gz_sim_share = get_package_share_directory('ros_gz_sim')
    
    # Set GZ_SIM_RESOURCE_PATH so Gazebo can find the meshes
    # Point to the parent of the 'my_robot_description' share directory
    gz_resource_path = os.path.dirname(pkg_share)
    
    # URDF file path
    urdf_file = os.path.join(pkg_share, 'urdf', 'my_robot.urdf.xacro')
    
    # Process xacro with use_gazebo=true
    robot_description_content = Command([
        'xacro ', urdf_file,
        ' use_gazebo:=true',
        ' use_rviz_sim:=false'
    ])
    
    robot_description = {'robot_description': ParameterValue(robot_description_content, value_type=str)}
    
    # Set environment variable for Gazebo resource path
    set_gz_resource_path = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=[gz_resource_path, ':', os.environ.get('GZ_SIM_RESOURCE_PATH', '')]
    )
    
    # Launch Ignition Gazebo (empty world)
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_share, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={'gz_args': 'empty.sdf -r'}.items(),
    )
    
    # Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[robot_description],
    )
    
    # Spawn robot in Gazebo (with delay to let Gazebo start)
    spawn_robot = TimerAction(
        period=5.0,
        actions=[
            Node(
                package='ros_gz_sim',
                executable='create',
                arguments=[
                    '-topic', '/robot_description',
                    '-name', 'my_robot',
                    '-z', '0.0'  # Spawn slightly above ground
                ],
                output='screen',
            )
        ],
    )
    
    # Spawn Joint State Broadcaster (with delay - Gazebo's plugin handles controller_manager)
    spawn_jsb = TimerAction(
        period=7.0,
        actions=[
            Node(
                package='controller_manager',
                executable='spawner',
                arguments=['joint_state_broadcaster', '--controller-manager', '/controller_manager'],
                output='screen',
            )
        ],
    )
    
    # Spawn Arm Controller (with delay)
    spawn_controller = TimerAction(
        period=8.0,
        actions=[
            Node(
                package='controller_manager',
                executable='spawner',
                arguments=['my_robot_controller', '--controller-manager', '/controller_manager'],
                output='screen',
            )
        ],
    )
    
    # RViz config file
    rviz_config = os.path.join(pkg_share, 'config', 'display.rviz')
    
    # RViz
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config],
        output='screen',
    )
    
    return LaunchDescription([
        set_gz_resource_path,
        gazebo,
        robot_state_publisher,
        spawn_robot,
        spawn_jsb,
        spawn_controller,
        rviz,
    ])
