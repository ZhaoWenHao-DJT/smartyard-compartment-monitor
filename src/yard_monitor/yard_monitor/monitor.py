from collections import deque
from threading import Condition
from time import monotonic

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from yard_interfaces.action import SampleEnvironment
from yard_interfaces.msg import Reading
from yard_interfaces.srv import GetLatest


class Monitor(Node):
    def __init__(self):
        super().__init__('yard_monitor')
        self.changed = Condition()
        self.readings = deque(maxlen=64)
        self.received = 0
        self.busy = False
        group = ReentrantCallbackGroup()
        self.create_subscription(Reading, '/yard/environment', self.receive, 10)
        self.create_service(GetLatest, '/yard/latest', self.latest, callback_group=group)
        self.server = ActionServer(
            self, SampleEnvironment, '/yard/sample', self.sample,
            goal_callback=self.accept, cancel_callback=self.cancel, callback_group=group)

    def receive(self, reading):
        with self.changed:
            self.received += 1
            self.readings.append((self.received, reading))
            self.changed.notify_all()
        self.get_logger().info(
            f'RX #{reading.sequence} {reading.compartment} | '
            f'{reading.temperature_c:.1f} C | {reading.humidity_pct:.1f} %RH')

    def latest(self, request, response):
        with self.changed:
            response.available = bool(self.readings)
            if response.available:
                response.latest = self.readings[-1][1]
        self.get_logger().info(f'Latest reading requested: available={response.available}')
        return response

    def accept(self, goal):
        with self.changed:
            if self.busy or not 1 <= goal.samples <= 30:
                return GoalResponse.REJECT
            self.busy = True
        return GoalResponse.ACCEPT

    def cancel(self, goal):
        return CancelResponse.ACCEPT

    def sample(self, handle):
        result = SampleEnvironment.Result()
        temperatures, humidities = [], []
        requested = handle.request.samples
        try:
            with self.changed:
                cursor = self.received
            deadline = monotonic() + 5.0
            while rclpy.ok() and len(temperatures) < requested:
                if handle.is_cancel_requested:
                    handle.canceled()
                    break
                with self.changed:
                    batch = [(i, r) for i, r in self.readings if i > cursor]
                    if not batch and monotonic() < deadline:
                        self.changed.wait(timeout=0.1)
                        continue
                if not batch:
                    handle.abort()
                    self.get_logger().warning('No new reading for five seconds')
                    break
                for cursor, reading in batch[:requested - len(temperatures)]:
                    temperatures.append(reading.temperature_c)
                    humidities.append(reading.humidity_pct)
                    handle.publish_feedback(SampleEnvironment.Feedback(
                        collected=len(temperatures), temperature_c=reading.temperature_c,
                        humidity_pct=reading.humidity_pct))
                deadline = monotonic() + 5.0
            if len(temperatures) == requested:
                handle.succeed()
            if temperatures:
                result.collected = len(temperatures)
                result.mean_temperature_c = sum(temperatures) / result.collected
                result.mean_humidity_pct = sum(humidities) / result.collected
            self.get_logger().info(f'Sampling finished: {result.collected}/{requested}')
            return result
        finally:
            with self.changed:
                self.busy = False


def main(args=None):
    rclpy.init(args=args)
    node = Monitor()
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        executor.shutdown()
        node.destroy_node()
        rclpy.try_shutdown()
