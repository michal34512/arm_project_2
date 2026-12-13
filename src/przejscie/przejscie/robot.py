import numpy as np
import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, PointCloud2
from sensor_msgs_py.point_cloud2 import read_points_numpy

from .kamera import Swiatlo, kolor
from .lidar import pas_zajety, wykryj


def czas(msg):
    return msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9


def steruj(y, v, zgoda, auta, pieszy, pozostalo=0.):
    if y >= 5.94:
        return 0., 'cel'
    if y < -3.5 and not zgoda:
        return 0., 'czekam na zielone'
    if pieszy:
        return 0., 'przeszkoda'
    hamowanie = v*v/6 + v*0.18
    if y < -3.5 and pas_zajety(1, auta, y, v, pozostalo):
        return 0., 'auto na pasie 1'
    if 0 < -y <= hamowanie + 0.10 and pas_zajety(2, auta, y, v, pozostalo):
        return 0., 'auto na pasie 2'
    if 6 - y <= hamowanie:
        return 0., 'hamowanie'
    return min(1.6, 2*(6 - y)), 'jazda'


class Robot(Node):
    def __init__(self):
        super().__init__('przejscie', parameter_overrides=[
            Parameter('use_sim_time', value=True)])
        self.y = -5.2
        self.v = 0.
        self.odom_t = self.lidar_t = -100.
        self.swiatlo = Swiatlo()
        self.auta = []
        self.pieszy = False
        self.stan = ''
        self.cmd = self.create_publisher(Twist, '/cmd_vel', 1)
        self.create_subscription(Odometry, '/odom', self.odom, qos_profile_sensor_data)
        self.create_subscription(Image, '/camera/image_raw', self.kamera, qos_profile_sensor_data)
        self.create_subscription(PointCloud2, '/lidar/points', self.lidar, qos_profile_sensor_data)
        self.create_timer(0.05, self.krok)

    def odom(self, msg):
        self.y = msg.pose.pose.position.x - 5.2
        self.v = max(0., msg.twist.twist.linear.x)
        self.odom_t = czas(msg)

    def kamera(self, msg):
        if self.y >= -3.5 or msg.encoding not in ('rgb8', 'bgr8'):
            return
        obraz = np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.step)
        rgb = obraz[:, :msg.width*3].reshape(msg.height, msg.width, 3)
        if msg.encoding == 'bgr8':
            rgb = rgb[:, :, ::-1]
        self.swiatlo.aktualizuj(kolor(rgb, self.y), czas(msg))

    def lidar(self, msg):
        xyz = read_points_numpy(msg, field_names=['x', 'y', 'z']).reshape(-1, 3)
        if not np.isfinite(xyz).all(axis=1).any():
            return
        t = czas(msg)
        self.auta, self.pieszy = wykryj(xyz, self.y, self.v, self.auta, t - self.lidar_t)
        self.lidar_t = t

    def krok(self):
        t = self.get_clock().now().nanoseconds * 1e-9
        cmd = Twist()
        if t - min(self.odom_t, self.lidar_t) > 0.35:
            stan = 'brak danych'
        else:
            zgoda = self.swiatlo.mozna_ruszyc(t, self.v > 0.05)
            cmd.linear.x, stan = steruj(self.y, self.v, zgoda, self.auta, self.pieszy,
                                        self.swiatlo.pozostalo(t))
        self.cmd.publish(cmd)
        if stan != self.stan:
            print(f'{stan}, y={self.y:.2f} m')
            self.stan = stan


def main():
    rclpy.init()
    robot = Robot()
    try:
        rclpy.spin(robot)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        if rclpy.ok():
            robot.cmd.publish(Twist())
        robot.destroy_node()
        rclpy.try_shutdown()
