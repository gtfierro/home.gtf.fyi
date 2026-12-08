from random import Random
import acquirium as aq

class TankLevelDriver(aq.PollingIngestDriver):
    def setup(self):
        """Declare the stream and start a repeatable simulation."""
        # Declare these names (like 'level') so they are unique *within* the driver.
        # The "source_id" for the driver acts as a namespace for the streams,
        # so you can have multiple drivers that declare the same stream names without conflict.
        self.declare(
            "level",
            label="Tank level", # human-readable label for the stream
            unit="http://qudt.org/vocab/unit/M", # unit URI for the stream (meters)
            value_kind="numeric", # technically optional, but helps the system know how to handle the data
        )
        self.sample_number = 0 # internal state for our fake data
        self.random = Random(42) # seed the RNG

    def read(self):
        """Add one reading with noise and an occasional false spike."""
        # Rise for 24 samples, then start filling the tank again.
        level = 8.0 + 0.2 * (self.sample_number % 24)
        level += self.random.uniform(-0.15, 0.15)
        # Simulate a false spike in the sensor readings.
        if self.sample_number % 7 == 6:
            level += 8.0

        # self.add takes a third argument, a timestamp,
        # but if you don't provide one it will use the current UTC time
        self.add("level", level)
        self.sample_number += 1
