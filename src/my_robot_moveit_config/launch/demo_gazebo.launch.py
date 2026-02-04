"""
Demo Gazebo Launch File for my_robot with MoveIt2
Full simulation: Ignition Gazebo + ROS2 Control + MoveIt2 + RViz
This is the all-in-one solution following Jaka ZU5 pattern
"""

import os
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
    RegisterEventHandler,
    SetEnvironmentVariable,
)
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory
import yaml


def load_yaml(package_name, file_path):
    """Load a yaml file from package share directory"""
    package_path = get_package_share_directory(package_name)
    absolute_file_path = os.path.join(package_path, file_path)
    with open(absolute_file_path, 'r') as file:
        return yaml.safe_load(file)


def generate_launch_description():
    # Package directories
    moveit_config_pkg = 'my_robot_moveit_config'
    pkg_share = get_package_share_directory(moveit_config_pkg)
    description_pkg_share = get_package_share_directory('my_robot_description')
    ros_gz_sim_share = get_package_share_directory('ros_gz_sim')
    
    # Ensure Gazebo can find meshes
    # GZ_SIM_RESOURCE_PATH should point to the parent directory of my_robot_description
    gz_resource_path = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=os.path.join(os.path.dirname(description_pkg_share))
    )
    
    # Fallback for Ignition Gazebo (older versions)
    ign_resource_path = SetEnvironmentVariable(
        name='IGN_GAZEBO_RESOURCE_PATH',
        value=os.path.join(os.path.dirname(description_pkg_share))
    )

    # URDF file path (using MoveIt config wrapper)
    urdf_file = os.path.join(pkg_share, 'config', 'my_robot.urdf.xacro')

    # Process xacro with use_gazebo=true for Ignition Gazebo
    robot_description_content = Command([
        'xacro ', urdf_file,
        ' use_gazebo:=true',
        ' use_rviz_sim:=false'
    ])
    
    robot_description = {'robot_description': ParameterValue(robot_description_content, value_type=str)}
    
    # Load SRDF
    srdf_file = os.path.join(pkg_share, 'config', 'my_robot.srdf')
    with open(srdf_file, 'r') as file:
        robot_description_semantic = {'robot_description_semantic': file.read()}
    
    # Load kinematics config
    kinematics_yaml = load_yaml(moveit_config_pkg, 'config/kinematics.yaml')
    
    # Load joint limits config
    joint_limits_yaml = load_yaml(moveit_config_pkg, 'config/joint_limits.yaml')
    joint_limits = {'robot_description_planning': joint_limits_yaml}
    
    # Load controller config
    moveit_controllers = load_yaml(moveit_config_pkg, 'config/moveit_controllers.yaml')
    
    # MoveIt configuration
    ompl_planning_yaml = {
        'move_group': {
            'planning_plugin': 'ompl_interface/OMPLPlanner',
            'request_adapters': 'default_planner_request_adapters/AddTimeOptimalParameterization '
                               'default_planner_request_adapters/ResolveConstraintFrames '
                               'default_planner_request_adapters/FixWorkspaceBounds '
                               'default_planner_request_adapters/FixStartStateBounds '
                               'default_planner_request_adapters/FixStartStateCollision '
                               'default_planner_request_adapters/FixStartStatePathConstraints',
            'start_state_max_bounds_error': 0.1,
        }
    }
    
    # ========================================
    # 1. LAUNCH IGNITION GAZEBO
    # ========================================
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_share, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={'gz_args': 'empty.sdf -r'}.items(),
    )
    
    # ========================================
    # 2. ROBOT STATE PUBLISHER
    # ========================================
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[robot_description],
    )
    
    # ========================================
    # 3. SPAWN ROBOT IN GAZEBO (with delay)
    # ========================================
    spawn_robot = TimerAction(
        period=5.0,
        actions=[
            Node(
                package='ros_gz_sim',
                executable='create',
                arguments=[
                    '-topic', '/robot_description',
                    '-name', 'my_robot',
                    '-z', '0.1'  # Spawn slightly above ground
                ],
                output='screen',
            )
        ],
    )
    
    # ========================================
    # 4. ROS2 CONTROL NODE - REMOVED
    # (Not needed for Gazebo Sim, the plugin acts as the controller manager)
    # ========================================
    
    # ========================================
    # 5. SPAWN CONTROLLERS (with delay)
    # ========================================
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
    
    # ========================================
    # 6. MOVEIT MOVE GROUP
    # ========================================
    move_group = TimerAction(
        period=10.0,
        actions=[
            Node(
                package='moveit_ros_move_group',
                executable='move_group',
                output='screen',
                parameters=[
                    robot_description,
                    robot_description_semantic,
                    kinematics_yaml,
                    joint_limits,
                    ompl_planning_yaml,
                    moveit_controllers,
                    {'use_sim_time': True},
                ],
            )
        ],
    )
    
    # ========================================
    # 7. RVIZ WITH MOVEIT
    # ========================================
    rviz_config_file = os.path.join(pkg_share, 'config', 'moveit.rviz')
    rviz = TimerAction(
        period=10.0,
        actions=[
            Node(
                package='rviz2',
                executable='rviz2',
                name='rviz2',
                output='screen',
                arguments=['-d', rviz_config_file] if os.path.exists(rviz_config_file) else [],
                parameters=[
                    robot_description,
                    robot_description_semantic,
                    kinematics_yaml,
                    {'use_sim_time': True},
                ],
            )
        ],
    )
    
    return LaunchDescription([
        gz_resource_path,
        ign_resource_path,
        gazebo,
        robot_state_publisher,
        spawn_robot,
        spawn_jsb,
        spawn_controller,
        move_group,
        rviz,
    ])
