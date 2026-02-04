"""
Demo Launch File for my_robot with MoveIt2
Launches robot with mock controllers in RViz for motion planning
(No Gazebo physics simulation)
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch_ros.parameter_descriptions import ParameterValue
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
    
    # URDF file path (using MoveIt config wrapper)
    urdf_file = os.path.join(pkg_share, 'config', 'my_robot.urdf.xacro')
    
    # Process xacro with use_rviz_sim=true for mock controllers
    robot_description_content = Command([
        'xacro ', urdf_file,
        ' use_gazebo:=false',
        ' use_rviz_sim:=true'
    ])
    
    robot_description = {'robot_description': robot_description_content}
    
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
    controllers_yaml = load_yaml(moveit_config_pkg, 'config/ros2_controllers.yaml')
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
    
    # Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[robot_description],
    )
    
    # MoveIt Move Group Node
    move_group = Node(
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
            {'use_sim_time': False},
        ],
    )
    
    # ROS2 Control Node (with mock hardware)
    ros2_control_node = Node(
        package='controller_manager',
        executable='ros2_control_node',
        parameters=[
            robot_description,
            os.path.join(pkg_share, 'config', 'ros2_controllers.yaml'),
        ],
        output='screen',
    )
    
    # Joint State Broadcaster Spawner
    joint_state_broadcaster_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster', '--controller-manager', '/controller_manager'],
        output='screen',
    )
    
    # Arm Controller Spawner
    arm_controller_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['my_robot_controller', '--controller-manager', '/controller_manager'],
        output='screen',
    )
    
    # RViz with MoveIt config
    rviz_config_file = os.path.join(pkg_share, 'config', 'moveit.rviz')
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_config_file] if os.path.exists(rviz_config_file) else [],
        parameters=[
            robot_description,
            robot_description_semantic,
            kinematics_yaml,
        ],
    )
    
    return LaunchDescription([
        robot_state_publisher,
        ros2_control_node,
        joint_state_broadcaster_spawner,
        arm_controller_spawner,
        move_group,
        rviz,
    ])
