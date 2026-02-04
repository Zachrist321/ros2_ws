import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command, PathJoinSubstitution, PythonExpression
from launch.actions import SetEnvironmentVariable
from launch_ros.actions import Node

def generate_launch_description():
    pkg_share = get_package_share_directory('replanning_strategies')
    ros_gz_sim_pkg = get_package_share_directory('ros_gz_sim')
    nav2_bringup_pkg = get_package_share_directory('nav2_bringup')

    # Configs
    fastdds_xml = os.path.join(pkg_share, 'config', 'fastdds.xml')
    
    # Environment Variables (Stability Fixes)
    set_fastdds_profile = SetEnvironmentVariable('FASTRTPS_DEFAULT_PROFILES_FILE', fastdds_xml)
    set_qos_xml = SetEnvironmentVariable('RMW_FASTRTPS_USE_QOS_FROM_XML', '1')

    # Paths
    world_file = os.path.join(pkg_share, 'worlds', 'experiment_world.sdf')
    urdf_file = os.path.join(pkg_share, 'urdf', 'robot.urdf')
    nav2_params_file = os.path.join(pkg_share, 'config', 'nav2_params.yaml')
    bt_file = os.path.join(pkg_share, 'behavior_trees', 'event_triggered_replanning.xml')
    map_yaml_file = os.path.join(pkg_share, 'maps', 'map.yaml')

    # Launch Arguments
    headless = LaunchConfiguration('headless')
    declare_headless_cmd = DeclareLaunchArgument(
        'headless', default_value='False',
        description='Whether to run Gazebo in headless mode')

    # Gazebo Sim
    gz_args = PythonExpression([
        "'-r -s " + world_file + "' if 'True' == '", headless, "' else '-r " + world_file + "'"
    ])

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_pkg, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={'gz_args': gz_args}.items(),
    )

    # Robot State Publisher (process xacro)
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'robot_description': Command(['xacro ', urdf_file])
        }]
    )

    # Spawn Robot
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-name', 'simple_bot',
            '-topic', 'robot_description',
            '-x', '0', '-y', '0', '-z', '0.2'
        ],
        output='screen'
    )

    # Bridge
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
            '/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V',
            '/cmd_vel_monitored@geometry_msgs/msg/Twist]gz.msgs.Twist',
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'
        ],
        output='screen'
    )

    # Nav2
    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_pkg, 'launch', 'bringup_launch.py')
        ),
        launch_arguments={
            'use_sim_time': 'True',
            'params_file': nav2_params_file,
            'default_nav_to_pose_bt_xml': bt_file,
            'map': map_yaml_file,
            'autostart': 'True',
            'use_rviz': 'True'
        }.items(),
    )

    # Monitor
    monitor = Node(
        package='replanning_strategies',
        executable='obstacle_monitor',
        name='obstacle_monitor',
        output='screen',
        parameters=[{'use_sim_time': True}]
    )

    # Collision Monitor
    collision_monitor = Node(
        package='nav2_collision_monitor',
        executable='collision_monitor',
        name='collision_monitor',
        output='screen',
        parameters=[nav2_params_file]
    )

    # Lifecycle Manager for Collision Monitor
    lifecycle_manager_collision = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_collision',
        output='screen',
        parameters=[{'use_sim_time': True},
                    {'autostart': True},
                    {'node_names': ['collision_monitor']}]
    )

    # Rviz
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', os.path.join(pkg_share, 'config', 'nav2_default_view.rviz')],
        parameters=[{'use_sim_time': True}]
    )

    return LaunchDescription([
        set_fastdds_profile,
        set_qos_xml,
        declare_headless_cmd,
        gz_sim,
        robot_state_publisher,
        spawn_robot,
        bridge,
        nav2,
        monitor,
        collision_monitor,
        lifecycle_manager_collision,
        rviz
    ])
