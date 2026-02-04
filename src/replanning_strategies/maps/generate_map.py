import numpy as np

# Create a 400x400 map (20m x 20m at 0.05 res)
# 255 = free space
width = 400
height = 400
img = [[255 for _ in range(width)] for _ in range(height)]

def world_to_map(wx, wy):
    mx = int((wx - (-10.0)) / 0.05)
    my = int((wy - (-10.0)) / 0.05)
    # Clip
    mx = max(0, min(width-1, mx))
    my = max(0, min(height-1, my))
    return mx, my

# Fill function
def fill_rect(x1, y1, x2, y2):
    # y is inverted in image coords (0 is top) relative to map (0 is bottom)
    # usually map PGM: 0,0 is top-left? NO, PGM stores row by row.
    # ROS map_server: (0,0) is bottom-left (if origin is bottom-left).
    # IF we use P2 (ascii), it is row by row (top to bottom).
    # So map index (0,0) (bottom-left) corresponds to Image pixel (height-1, 0).
    
    # Range of map indices
    start_x = min(x1, x2)
    end_x = max(x1, x2)
    start_y = min(y1, y2)
    end_y = max(y1, y2)
    
    for mx in range(start_x, end_x):
        for my in range(start_y, end_y):
            # Convert map y to image row
            row = height - 1 - my
            col = mx
            img[row][col] = 0

# Wall 1: x=5, y=2. Size 10x0.2. centered.
x1, y1 = world_to_map(0, 1.9)
x2, y2 = world_to_map(10, 2.1)
fill_rect(x1, y1, x2, y2)

# Wall 2: x=5, y=-2.
x1, y1 = world_to_map(0, -2.1)
x2, y2 = world_to_map(10, -1.9)
fill_rect(x1, y1, x2, y2)

# Write P2 PGM
import os

# Write P2 PGM
script_dir = os.path.dirname(os.path.abspath(__file__))
map_path = os.path.join(script_dir, 'map.pgm')
with open(map_path, 'w') as f:
    f.write(f"P2\n{width} {height}\n255\n")
    for row in img:
        f.write(" ".join(map(str, row)) + "\n")
