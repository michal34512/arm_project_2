# Przejście

W pierwszym terminalu uruchom symulator.

```bash
cd /arm_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select przejscie
source install/setup.bash
ros2 launch crosswalk_sim sim.launch.py scenario:=easy seed:=42
```

W drugim terminalu uruchom sterowanie.

```bash
cd /arm_ws
source install/setup.bash
ros2 run przejscie jedz
```

