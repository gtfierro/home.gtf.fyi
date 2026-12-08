import polars as pl
import acquirium as aq


class CleanLevel(aq.CanonicalTransform):
    window = aq.FixedBucket("30s")

    def calculate(self, readings, context):
        # Find readings more than 1.5 standard deviations from the mean.
        value = pl.col("value")
        outlier = (value - value.mean()).abs() > 1.5 * value.std()

        sorted_readings = readings.sort("time")

        # Keep every timestamp, but replace outlier values with null.
        masked_readings = sorted_readings.select(
            "time",
            pl.when(outlier).then(None).otherwise(value).alias("value"),
        )

        # Fill the gaps using the timestamps on either side.
        return masked_readings.with_columns(value.interpolate_by("time"))


# Select the driver's stream by its source and name.
level = aq.Stream.from_source("demo-tank", "level")
clean_level = CleanLevel(
    name="clean-level",
    measurement=aq.Query().measurement(stream=level),
)
