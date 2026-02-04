#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Path, Odometry
from geometry_msgs.msg import PoseStamped
import math
import time

class ObstacleMonitorNode(Node):
    def __init__(self):
        super().__init__('obstacle_monitor_node')

        self.get_logger().info("Initializing Obstacle Monitor Node...")

        # Subscriptions
        self.create_subscription(LaserScan, '/scan', self.scan_callback, 10)
        self.create_subscription(Path, '/plan', self.plan_callback, 10)
        self.create_subscription(Odometry, '/odom', self.odom_callback, 10)
        self.create_subscription(PoseStamped, '/goal_pose', self.goal_callback, 10)

        # Metrics State
        self.start_time = None
        self.goal_reached = False
        self.current_goal = None
        self.path_history = []
        self.replans_count = 0
        self.last_path_timestamp = 0
        self.min_obstacle_dist = float('inf')

        self.last_pos = None
        self.total_distance_traveled = 0.0

    def goal_callback(self, msg):
        self.get_logger().info("New Goal Received. Resetting metrics.")
        self.current_goal = msg
        self.start_time = self.get_clock().now()
        self.goal_reached = False
        self.replans_count = 0
        self.path_history = []
        self.total_distance_traveled = 0.0
        self.min_obstacle_dist = float('inf')
        self.last_pos = None

    def plan_callback(self, msg):
        # Every time a path is published, it's a re-plan (except strictly the first one, but Nav2 publishes frequently)
        # We can debounce this if it publishes too often for the same plan.
        
        # Simple count for now
        current_time = self.get_clock().now().nanoseconds / 1e9
        if current_time - self.last_path_timestamp > 2.0:
            self.replans_count += 1
            self.last_path_timestamp = current_time
            self.get_logger().info(f"Path update detected. Total Replans: {self.replans_count}")

    def scan_callback(self, msg):
        # Find closest obstacle
        if not msg.ranges:
            return
            
        # Filter out inf and nan
        valid_ranges = [r for r in msg.ranges if not math.isinf(r) and not math.isnan(r)]
        if valid_ranges:
            min_dist = min(valid_ranges)
            self.min_obstacle_dist = min(self.min_obstacle_dist, min_dist)
            
            if min_dist < 0.30: # Threshold for near-collision (Robot radius 0.22)
                 self.get_logger().warn(f"Near Collision Warning! Distance: {min_dist:.2f}m")

    def odom_callback(self, msg):
        if self.current_goal is None or self.goal_reached:
            return

        # Track Position
        pos = msg.pose.pose.position
        
        if self.last_pos:
            dx = pos.x - self.last_pos.x
            dy = pos.y - self.last_pos.y
            dist = math.sqrt(dx*dx + dy*dy)
            self.total_distance_traveled += dist
        
        self.last_pos = pos

        # Check if goal reached (simple distance check)
        goal_pos = self.current_goal.pose.position
        dx = pos.x - goal_pos.x
        dy = pos.y - goal_pos.y
        dist_to_goal = math.sqrt(dx*dx + dy*dy)

        if dist_to_goal < 0.3: # 30cm tolerance
            self.finish_run()

    def finish_run(self):
        self.goal_reached = True
        end_time = self.get_clock().now()
        duration = (end_time - self.start_time).nanoseconds / 1e9
        
        self.get_logger().info("Goal Reached!")
        self.get_logger().info("========================================")
        self.get_logger().info(f"Time to Goal: {duration:.2f} seconds")
        self.get_logger().info(f"Total Replans: {self.replans_count}")
        self.get_logger().info(f"Path Length Traveled: {self.total_distance_traveled:.2f} m")
        self.get_logger().info(f"Closest Obstacle Encountered: {self.min_obstacle_dist:.2f} m")
        self.get_logger().info("========================================")

def main(args=None):
    rclpy.init(args=args)
    node = ObstacleMonitorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        # FIX: Only try to shutdown if rclpy is still running
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()