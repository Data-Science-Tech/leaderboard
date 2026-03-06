# leaderboard/leaderboard/custom_criteria/comfort_criteria.py
import math
import numpy as np
import py_trees

from srunner.scenariomanager.carla_data_provider import CarlaDataProvider
from srunner.scenariomanager.timer import GameTime
from srunner.scenariomanager.traffic_events import TrafficEvent, TrafficEventType
from srunner.scenariomanager.scenarioatomics.atomic_criteria import Criterion


class ComfortJerkTest(Criterion):
    """
    统计舒适度：jerk（加加速度）的 RMS 与 max
    输出：TrafficEventType.NORMAL_DRIVING + dict: {'jerk_rms':..., 'jerk_max':...}
    """
    def __init__(self, actor, name="ComfortJerkTest", terminate_on_failure=False):
        super().__init__(name, actor, terminate_on_failure=terminate_on_failure)
        self._last_time = None
        self._last_vel = None
        self._last_acc = None
        self._sum_sq = 0.0
        self._count = 0
        self._max_jerk = 0.0

    def initialise(self):
        self._last_time = GameTime.get_time()
        v = CarlaDataProvider.get_velocity(self.actor)
        print("v===========",v)
        self._last_vel = v
        self._last_acc = 0

    def update(self):
        current_time = GameTime.get_time()
        dt = max(current_time - self._last_time, 1e-3)

        v = CarlaDataProvider.get_velocity(self.actor)
        vel = v

        acc = (vel - self._last_vel) / dt
        jerk = (acc - self._last_acc) / dt

        jerk_norm = float(np.linalg.norm(jerk))
        self._sum_sq += jerk_norm * jerk_norm
        self._count += 1
        self._max_jerk = max(self._max_jerk, jerk_norm)

        self._last_time = current_time
        self._last_vel = vel
        self._last_acc = acc

        # 这是统计型，不作为 fail/success 判定
        return py_trees.common.Status.RUNNING

    def terminate(self, new_status):
        if self._count > 0:
            jerk_rms = math.sqrt(self._sum_sq / self._count)
        else:
            jerk_rms = 0.0

        ev = TrafficEvent(
            TrafficEventType.NORMAL_DRIVING,
            CarlaDataProvider.get_world().get_snapshot().frame,
            message="Comfort metric collected",
            dictionary={"jerk_rms": jerk_rms, "jerk_max": self._max_jerk}
        )
        self.events.append(ev)
