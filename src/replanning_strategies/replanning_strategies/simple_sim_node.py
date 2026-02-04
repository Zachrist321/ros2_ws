#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, TransformStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from tf2_ros import TransformBroadcaster
import math

class SimpleSimNode(Node):
    def __init__(self):
        super().__init__('simple_sim_node')
        
        # 1. State Variables
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0
        self.vx = 0.0
        self.vtheta = 0.0
        
        self.last_time = self.get_clock().now()
        self.start_time = self.get_clock().now()
        
        # 2. Parameters
        self.declare_parameter('obstacle_appear_time', 15.0)
        self.obstacle_appear_time = self.get_parameter('obstacle_appear_time').value
        
        # 3. Topic Wiring (Monitored topic to respect Collision Monitor)
        self.cmd_vel_sub = self.create_subscription(
            Twist, 
            '/cmd_vel_monitored', # Nav2 output topic
            self.cmd_vel_callback, 
            10)
            
        self.odom_pub = self.create_publisher(Odometry, '/odom', 10)
        self.scan_pub = self.create_publisher(LaserScan, '/scan', 10)
        
        # 4. TF Broadcasters
        self.tf_broadcaster = TransformBroadcaster(self)
        
        # 5. Publish Static TF: base_link -> lidar_link
        # This solves the "Missing TF for lidar" er
        
        # 6. Timer (20Hz)
        self.create_timer(0.05, self.update)
        self.get_logger().info("Simulator Ready. Listening to /cmd_vel_monitored. Using base_link.")

    def cmd_vel_callback(self, msg):
        self.vx = msg.linear.x
        self.vtheta = msg.angular.z

    def update(self):
        current_time = self.get_clock().now()
        dt = (current_time - self.last_time).nanoseconds / 1e9
        if dt <= 0: return
        self.last_time = current_time
        
        # Kinematics
        self.x += self.vx * math.cos(self.theta) * dt
        self.y += self.vx * math.sin(self.theta) * dt
        self.theta += self.vtheta * dt
        self.theta = math.atan2(math.sin(self.theta), math.cos(self.theta))
        
        self.publish_odom(current_time)
        self.publish_scan(current_time)
        
    def publish_odom(self, current_time):
        now_msg = current_time.to_msg()

        # TF: odom -> base_link (Unified Frame Name)
        t = TransformStamped()
        t.header.stamp = now_msg
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_link' 
        t.transform.translation.x = self.x
        t.transform.translation.y = self.y
        t.transform.translation.z = 0.0
        
        q = self.euler_to_quaternion_list(0, 0, self.theta)
        t.transform.rotation.x, t.transform.rotation.y, t.transform.rotation.z, t.transform.rotation.w = q
        self.tf_broadcaster.sendTransform(t)
        
        # Odometry Message
        o = Odometry()
        o.header.stamp = now_msg
        o.header.frame_id = 'odom'
        o.child_frame_id = 'base_link'
        o.pose.pose.position.x = self.x
        o.pose.pose.position.y = self.y
        o.pose.pose.orientation = t.transform.rotation
        
        # Add basic covariance to satisfy Nav2/AMCL
        o.pose.covariance = [0.1] * 36 
        o.twist.covariance = [0.1] * 36
        
        o.twist.twist.linear.x = self.vx
        o.twist.twist.angular.z = self.vtheta
        self.odom_pub.publish(o)

    def publish_scan(self, current_time):
        scan = LaserScan()
        scan.header.stamp = current_time.to_msg()
        scan.header.frame_id = 'lidar_link' 
        scan.angle_min, scan.angle_max = -3.14, 3.14
        scan.angle_increment = 6.28 / 360.0
        scan.range_min, scan.range_max = 0.15, 10.0
        
        elapsed = (current_time - self.start_time).nanoseconds / 1e9
        spawn_obstacle = elapsed > self.obstacle_appear_time
        
        ranges = []
        for i in range(360):
            # Local sensor angle
            angle = i * scan.angle_increment + scan.angle_min
            # World angle (robot theta + sensor angle)
            world_angle = self.theta + angle
            
            # Distance to virtual room walls (x=±5, y=±5)
            r = 10.0
            cos_wa = math.cos(world_angle)
            sin_wa = math.sin(world_angle)
            
            if abs(cos_wa) > 0.01:
                tx = (5.0 - self.x)/cos_wa if cos_wa > 0 else (-5.0 - self.x)/cos_wa
                if tx > 0: r = min(r, tx)
            if abs(sin_wa) > 0.01:
                ty = (5.0 - self.y)/sin_wa if sin_wa > 0 else (-5.0 - self.y)/sin_wa
                if ty > 0: r = min(r, ty)

            # Dynamic Obstacle (X=2, Y=0 in world)
            if spawn_obstacle:
                dx, dy = 2.0 - self.x, 0.0 - self.y
                dist_to_obj = math.sqrt(dx**2 + dy**2)
                angle_to_obj = math.atan2(dy, dx) - self.theta
                angle_to_obj = math.atan2(math.sin(angle_to_obj), math.cos(angle_to_obj))
                if abs(angle - angle_to_obj) < 0.2:
                    r = min(r, dist_to_obj)
                    
            ranges.append(float(r))
            
        scan.ranges = ranges
        self.scan_pub.publish(scan)

    def euler_to_quaternion_list(self, r, p, y):
        return [
            math.sin(r/2)*math.cos(p/2)*math.cos(y/2) - math.cos(r/2)*math.sin(p/2)*math.sin(y/2),
            math.cos(r/2)*math.sin(p/2)*math.cos(y/2) + math.sin(r/2)*math.cos(p/2)*math.sin(y/2),
            math.cos(r/2)*math.cos(p/2)*math.sin(y/2) - math.sin(r/2)*math.sin(p/2)*math.cos(y/2),
            math.cos(r/2)*math.cos(p/2)*math.cos(y/2) + math.sin(r/2)*math.sin(p/2)*math.sin(y/2)
        ]

def main(args=None):
    rclpy.init(args=args)
    node = SimpleSimNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok(): rclpy.shutdown()

if __name__ == '__main__':
    main()