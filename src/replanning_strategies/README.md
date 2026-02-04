# Replanning Strategies Project

Compare Periodic vs Event-Triggered Replanning in ROS 2 Nav2.

## Prerequisites
- ROS 2 Jazzy (or Humble)
- Gazebo Harmonic (`ros_gz_sim`, `ros_gz_bridge`)
- Nav2 (`nav2_bringup`)

## Build
```bash
cd ~/ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

## Running Experiments

### 1. Periodic Replanning
Re-plans constantly at 1 Hz.
```bash
ros2 launch replanning_strategies periodic_replanning.launch.py headless:=False
```
**Troubleshooting**: If Gazebo crashes or runs slowly, try running in headless mode:
```bash
ros2 launch replanning_strategies periodic_replanning.launch.py headless:=True
```
Check the output of `obstacle_monitor` in the terminal for metrics.

### 2. Event-Triggered Replanning
Re-plans only when path is blocked.
```bash
ros2 launch replanning_strategies event_triggered_replanning.launch.py headless:=False
```
**Troubleshooting**:
```bash
ros2 launch replanning_strategies event_triggered_replanning.launch.py headless:=True
```

## Metrics
The `obstacle_monitor` node prints:
- Time to Goal
- Total Replans
- Path Length
- Closest Obstacle Distance

## Notes
- To set a goal, use the "2D Goal Pose" tool in RViz (which launches automatically).
- The "Moving Obstacle" (Actor) will walk back and forth. Try to set a path that crosses its trajectory to observe replanning behavior.

## Apple Silicon / UTM Notes
- **Lidar**: The robot is configured with a CPU-based Ray Sensor (`type="lidar"`) instead of `gpu_lidar`. This ensures valid scan data even if GPU acceleration in the VM is limited.
- **Rendering**: If Gazebo window stays black or crashes, try running with:
  ```bash
  export LIBGL_ALWAYS_SOFTWARE=1
  ros2 launch ...
  ```
  However, on M4 Pro, default hardware acceleration usually works well with `ros_gz`.
