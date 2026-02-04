# Linux Deployment Guide (UTM / Ubuntu 24.04)

This guide outlines the steps to build and run the `replanning_strategies` package after copying it to your Linux environment.

## 1. Environment Setup
Ensure you have **ROS 2 Jazzy** and **Gazebo Harmonic** installed.
If you haven't installed them yet:
```bash
sudo apt update && sudo apt install -y ros-jazzy-desktop ros-jazzy-ros-gz
```

## 2. Workspace Setup & Dependencies
Assuming you have copied the `replanning_strategies` folder into `~/ros2_ws/src/`:

1. **Navigate to the workspace root**:
   ```bash
   cd ~/ros2_ws
   ```

2. **Install dependencies**:
   ```bash
   rosdep update
   rosdep install --from-paths src -y --ignore-src
   ```

## 3. Build the Project
Build the workspace using `colcon`:
```bash
colcon build --symlink-install
```
*Note: If you encounter memory issues in the VM, limit parallel workers: `colcon build --symlink-install --parallel-workers 1`*

## 4. Running the Simulation
Source the enviroment and launch the project.

### Option A: Pure Navigation (No specialized replanning)
```bash
source install/setup.bash
ros2 launch replanning_strategies pure_nav.launch.py
```

### Option B: Periodic Replanning
```bash
source install/setup.bash
ros2 launch replanning_strategies periodic_replanning.launch.py
```

### Option C: Event-Triggered Replanning
```bash
source install/setup.bash
ros2 launch replanning_strategies event_triggered_replanning.launch.py
```

## 5. UTM / Apple Silicon Notes
### Headless Mode (If Gazebo crashes)
Gazebo usually requires OpenGL support. If the 3D view crashes or is black in UTM:
1. Try enabling **GPU Acceleration** in UTM settings (Virtio-GPU).
2. If it still fails, run Gazebo in headless mode and use Rviz for visualization.
   *Modify the launch file or Gazebo command to use `-s libgztcp.so` without the GUI plugin if necessary, though the current launch files launch the full GUI by default.*

### Network
Ensure your `fastdds.xml` (in `config/`) is respected if you have communication issues, though for single-machine local simulation, the default DDS settings usually work fine.
