"""
Move Group Launch File for my_robot
Launches only the MoveIt2 move_group node
Can be included by other launch files
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import yaml


def load_yaml(package_name, file_path):
    """Load a yaml file from package share directory"""
    package_path = get_package_share_directory(package_name)
    absolute_file_path = os.path.join(package_path, file_path)
    with open(absolute_file_path, 'r') as file:
        return yaml.safe_load(file)


def generate_launch_description():
    # Package directory
    moveit_config_pkg = 'my_robot_moveit_config'
    pkg_share = get_package_share_directory(moveit_config_pkg)
    
    # Declare arguments
    use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='Use simulation time'
    )
    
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
    
    # Move Group Node
    move_group = Node(
        package='moveit_ros_move_group',
        executable='move_group',
        output='screen',
        parameters=[
            robot_description_semantic,
            kinematics_yaml,
            joint_limits,
            ompl_planning_yaml,
            moveit_controllers,
            {'use_sim_time': LaunchConfiguration('use_sim_time')},
        ],
    )
    
    return LaunchDescription([
        use_sim_time,
        move_group,
    ])
