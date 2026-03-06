from srunner.scenariomanager.scenarioatomics.atomic_criteria import Criterion
import carla
import math

class SmoothnessTest(Criterion):

    def __init__(self, actor, name="SmoothnessTest", threshold=3.0):
        super(SmoothnessTest, self).__init__(name, actor, optional=True)
        self._actor = actor
        self._threshold = threshold
        self._prev_acc = None
        self.jerk_violations = 0

    def update(self):
        velocity = self._actor.get_velocity()
        acc = self._actor.get_acceleration()

        if self._prev_acc is not None:
            jerk = math.sqrt(
                (acc.x - self._prev_acc.x)**2 +
                (acc.y - self._prev_acc.y)**2 +
                (acc.z - self._prev_acc.z)**2
            )

            if jerk > self._threshold:
                self.jerk_violations += 1

        self._prev_acc = acc
        return self._status
