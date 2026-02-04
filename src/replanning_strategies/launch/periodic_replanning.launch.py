import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command, PythonExpression
from launch_ros.actions import Node

def generate_launch_description():
    pkg_share = get_package_share_directory('replanning_strategies')
    ros_gz_sim_pkg = get_package_share_directory('ros_gz_sim')
    nav2_bringup_pkg = get_package_share_directory('nav2_bringup')

    # Paths
    world_file = os.path.join(pkg_share, 'worlds', 'experiment_world.sdf')
    urdf_file = os.path.join(pkg_share, 'urdf', 'robot.urdf')
    nav2_params_file = os.path.join(pkg_share, 'config', 'nav2_params.yaml')
    bt_file = os.path.join(pkg_share, 'behavior_trees', 'periodic_replanning.xml')
    map_yaml_file = os.path.join(pkg_share, 'maps', 'map.yaml')
    fastdds_xml = os.path.join(pkg_share, 'config', 'fastdds.xml')
    
    # Env Vars
    set_fastdds_profile = SetEnvironmentVariable('FASTRTPS_DEFAULT_PROFILES_FILE', fastdds_xml)
    set_qos_xml = SetEnvironmentVariable('RMW_FASTRTPS_USE_QOS_FROM_XML', '1')

    # Gazebo
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(ros_gz_sim_pkg, 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': f'-r {world_file}'}.items(),
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'use_sim_time': True, 'robot_description': Command(['xacro ', urdf_file])}]
    )

    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-name', 'simple_bot', '-topic', 'robot_description', '-z', '0.2']
    )

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
            '/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V',
            '/cmd_vel_monitored@geometry_msgs/msg/Twist]gz.msgs.Twist',
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'
        ]
    )

    # Synced Node List
    nav_nodes = ['map_server', 'amcl', 'planner_server', 'controller_server', 'behavior_server', 'bt_navigator', 'velocity_smoother', 'collision_monitor']

    # Nav2 Bringup
    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(nav2_bringup_pkg, 'launch', 'bringup_launch.py')),
        launch_arguments={
            'use_sim_time': 'True',
            'params_file': nav2_params_file,
            'default_nav_to_pose_bt_xml': bt_file,
            'map': map_yaml_file,
            'autostart': 'True',
            'use_rviz': 'False',
            'use_composition': 'False',
            'use_docking': 'False',
            'nav2_nodes': str(nav_nodes).replace(" ", "")
        }.items(),
    )

    # Collision Monitor
    collision_monitor = Node(
        package='nav2_collision_monitor',
        executable='collision_monitor',
        name='collision_monitor',
        output='screen',
        parameters=[nav2_params_file, {'use_sim_time': True}]
    )

    # Rviz
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', os.path.join(pkg_share, 'config', 'nav2_default_view.rviz')],
        parameters=[{'use_sim_time': True}]
    )

    return LaunchDescription([
        set_fastdds_profile, set_qos_xml, gz_sim, 
        robot_state_publisher, spawn_robot, bridge, 
        nav2, collision_monitor, rviz
    ])