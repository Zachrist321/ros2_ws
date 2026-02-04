import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node

def generate_launch_description():
    pkg_share = get_package_share_directory('replanning_strategies')
    
    urdf_file = os.path.join(pkg_share, 'urdf', 'robot.urdf')
    nav2_params_file = os.path.join(pkg_share, 'config', 'nav2_params.yaml')
    map_yaml_file = os.path.join(pkg_share, 'maps', 'map.yaml')
    default_bt_file = os.path.join(pkg_share, 'behavior_trees', 'periodic_replanning.xml')

    bt_xml = LaunchConfiguration('bt_xml')
    use_rviz = LaunchConfiguration('use_rviz')
    
    declare_bt = DeclareLaunchArgument(
        'bt_xml',
        default_value=default_bt_file,
        description='Behavior Tree XML file to use'
    )

    declare_rviz = DeclareLaunchArgument(
        'use_rviz',
        default_value='True',
        description='Whether to launch RViz'
    )

    # Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'use_sim_time': False, 
            'robot_description': Command(['xacro ', urdf_file])
        }]
    )

    # Joint State Publisher
    joint_state_publisher = Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
        name='joint_state_publisher',
        output='screen',
        parameters=[{'use_sim_time': False}]
    )

    # Simple Simulator
    simple_sim = Node(
        package='replanning_strategies',
        executable='simple_sim',
        name='simple_sim',
        output='screen',
        parameters=[{
            'obstacle_appear_time': 15.0,
            'use_sim_time': False 
        }]
    )

    # Metrics Monitor
    monitor = Node(
        package='replanning_strategies',
        executable='obstacle_monitor',
        name='obstacle_monitor',
        output='screen',
        parameters=[{'use_sim_time': False}] 
    )

    # --- NAV2 NODES ---
    map_server = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[nav2_params_file, {'yaml_filename': map_yaml_file}]
    )

    amcl = Node(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        parameters=[nav2_params_file]
    )

    controller_server = Node(
        package='nav2_controller',
        executable='controller_server',
        output='screen',
        parameters=[nav2_params_file]
    )

    planner_server = Node(
        package='nav2_planner',
        executable='planner_server',
        name='planner_server',
        output='screen',
        parameters=[nav2_params_file]
    )

    behavior_server = Node(
        package='nav2_behaviors',
        executable='behavior_server',
        name='behavior_server',
        output='screen',
        parameters=[nav2_params_file]
    )

    bt_navigator = Node(
        package='nav2_bt_navigator',
        executable='bt_navigator',
        name='bt_navigator',
        output='screen',
        parameters=[nav2_params_file, {'default_nav_to_pose_bt_xml': bt_xml}]
    )

    waypoint_follower = Node(
        package='nav2_waypoint_follower',
        executable='waypoint_follower',
        name='waypoint_follower',
        output='screen',
        parameters=[nav2_params_file]
    )

    # Collision Monitor (Bridges /cmd_vel to /cmd_vel_monitored)
    collision_monitor = Node(
        package='nav2_collision_monitor',
        executable='collision_monitor',
        name='collision_monitor',
        output='screen',
        parameters=[nav2_params_file]
    )

    # Lifecycle Manager
    lifecycle_nodes = ['map_server', 'amcl',
                       'controller_server',
                       'planner_server',
                       'behavior_server',
                       'bt_navigator',
                       'waypoint_follower',
                       'collision_monitor']

    lifecycle_manager = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_navigation',
        output='screen',
        parameters=[{'use_sim_time': False}, 
                    {'autostart': True},
                    {'node_names': lifecycle_nodes}]
    )
    
    rviz = Node(
        condition=IfCondition(use_rviz),
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        parameters=[{'use_sim_time': False}]
    )

    return LaunchDescription([
        declare_bt,
        declare_rviz,
        robot_state_publisher,
        joint_state_publisher,
        simple_sim,
        monitor,
        map_server,
        amcl,
        controller_server,
        planner_server,
        behavior_server,
        bt_navigator,
        waypoint_follower, # FIXED: Added to return list
        collision_monitor, # FIXED: Added to bridge cmd_vel topics
        lifecycle_manager,
        rviz
    ])