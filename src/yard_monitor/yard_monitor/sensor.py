import rclpy
from rclpy.node import Node
from yard_interfaces.msg import Reading


class Sensor(Node):
    def __init__(self):
        super().__init__('yard_sensor')
        self.publisher = self.create_publisher(Reading, '/yard/environment', 10)
        self.sequence = 0
        self.cycle = [(22.0, 58.0), (23.0, 63.0), (24.0, 68.0)]
        self.create_timer(1.0, self.publish_reading)

    def publish_reading(self):
        temp, humidity = self.cycle[self.sequence % len(self.cycle)]
        self.sequence += 1
        reading = Reading(compartment='B-12', sequence=self.sequence,
                          temperature_c=temp, humidity_pct=humidity)
        self.publisher.publish(reading)
        self.get_logger().info(
            f'TX #{self.sequence} B-12 | {temp:.1f} C | {humidity:.1f} %RH')


def main(args=None):
    rclpy.init(args=args)
    node = Sensor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
