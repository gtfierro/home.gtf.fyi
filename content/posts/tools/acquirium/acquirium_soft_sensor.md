---
title: "Riffing on soft sensors in Acquirium"
date: 2026-12-02
categories: ['acquirium','soft-sensor']
type: post
maturity: seedling
updates:
    - date: "2026-12-02"
      note: "Initial post"
---

In this post, I'll be showing some of the features I've been developing for our
IoT storage and soft sensing platform Acquirium {{< sn >}}Note the double pun with *Acquire*-ium (it acquires data) and *acquarium* (the water treatment domain that inspired the work){{< /sn >}}. 

I've been off "in the wilderness" working with Claude and Gemini 4 Neon to develop and implement a soft sensor framework that can be used to build and maintain derived data streams with a fair amount of performance.
One of the challenges in developing frameworks like this is in wrangling the high degree of parameterization that's available to us: how does data flow get triggered, how much data do operators see, when do they recalculate, and how overall how do we manage the state of the system? These configurations can get quite unwieldy, making it difficult for new users to get started. This post is a walkthrough for abstraction I've settled on to show how it works and attempt to defend (to myself, and others) the design decisions I've made.

At time of writing, the code for this is strewn across a half-dozen draft PRs all stacked on one another to make them easier for review. To make it easier to try this out{{< sn id="walkthrough-downloads" >}}You can download <a href="/posts/tools/acquirium/downloads/level_driver.py" download>level_driver.py</a>, <a href="/posts/tools/acquirium/downloads/acquirium.toml" download>acquirium.toml</a>, and <a href="/posts/tools/acquirium/downloads/clean_level.py" download>clean_level.py</a> directly here.{{< /sn >}}, I've created an offline wheel that should work on most modern Windows, Linux, and MacOS systems. You can install it in a virtual environment with the following commands:

Run these commands in the directory where you'll save the walkthrough files.

```bash
uv python pin 3.12
uv venv
uv pip install --python .venv "https://gtf.fyi/files/acquirium-0.4.2b3-py3-none-any.whl"
```

---

## 1: Generating Data with a Driver

`Driver`s are Python programs that take data from an existing source (like an MQTT broker, SCADA system, or data historian) and upload it into Acquirium.
They can also be used to generate fake data, which is what we're going to do today. 

Our fake data source is a simulated tank level sensor that rises from 8 m to 12.6 m over 24 samples, then resets to 8 m and starts over. The driver adds a little noise to each reading, and every seventh reading has a false spike of 8 m added to it.

Because we want our driver to report periodically, we're going to use the `PollingIngestDriver` base class, which calls the `read()` method periodically on a configurable interval.

There are two main parts to the driver: the `setup()` method, which declares the streams that will be reported, and the `read()` method, which is called periodically to add readings to those streams.

```python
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
```


To run the driver, we need to edit our Acquirium configuration file to point to the driver and configure it with *at least* a `source_id`, which uniquely identifies the driver to Acquirium. This lets Acquirium run multiple copies of a driver without conflict.

```toml
[server]
data_dir = ".acquirium"
exact_only = true

# new stuff for this driver
[[drivers]]
spec = "level_driver.py:TankLevelDriver"
source_id = "demo-tank" # we can choose whatever we want here
interval = 1.0  # call read() every second
```

This can be run with the following command:

```bash
uv run acquirium server --config acquirium.toml
```

After about a minute of startup (It's a little longer the first time, and much shorter every other time it starts, though we don't really expect you will be restarting your Acquirium server that often), you should see some output like this:

```
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     127.0.0.1:51928 - "GET /health HTTP/1.1" 200 OK
INFO:     127.0.0.1:51930 - "GET /health HTTP/1.1" 200 OK
INFO:     127.0.0.1:51930 - "POST /streams/register HTTP/1.1" 200 OK
INFO:     127.0.0.1:51930 - "GET /graph_version HTTP/1.1" 200 OK
2026-12-02 09:10:59,802 INFO acquirium.driver.TankLevelDriver Starting driver runner for TankLevelDriver
2026-12-02 09:10:59,802 INFO acquirium.driver.supervis Started driver 'TankLevelDriver' (level_driver.py:TankLevelDriver, interval=1.0s, pid=31482)
2026-12-02 09:10:59,802 INFO acquirium.api Started config driver 'TankLevelDriver' (level_driver.py:TankLevelDriver)
INFO:     127.0.0.1:51930 - "POST /insert_timeseries_arrow?wait=0 HTTP/1.1" 200 OK
INFO:     127.0.0.1:51930 - "POST /insert_timeseries_arrow?wait=0 HTTP/1.1" 200 OK
INFO:     127.0.0.1:51930 - "POST /insert_timeseries_arrow?wait=0 HTTP/1.1" 200 OK
INFO:     127.0.0.1:51930 - "POST /insert_timeseries_arrow?wait=0 HTTP/1.1" 200 OK
INFO:     127.0.0.1:51930 - "POST /insert_timeseries_arrow?wait=0 HTTP/1.1" 200 OK
INFO:     127.0.0.1:51930 - "POST /insert_timeseries_arrow?wait=0 HTTP/1.1" 200 OK
INFO:     127.0.0.1:51930 - "POST /insert_timeseries_arrow?wait=0 HTTP/1.1" 200 OK
INFO:     127.0.0.1:51930 - "POST /insert_timeseries_arrow?wait=0 HTTP/1.1" 200 OK
INFO:     127.0.0.1:51930 - "POST /insert_timeseries_arrow?wait=0 HTTP/1.1" 200 OK
```

Data is now being reported to Acquirium, where it is being saved in a time-series database. The next step is to view the data and see how it looks.

## 2. Querying Data

Open up another Python session in the same virtual environment:

```bash
uv run python
```

Then run the following commands to connect to the Acquirium server and query the data:

```python
import acquirium as aq

# connects to our local Acquirium server and returns a client object
client = aq.init(address="http://localhost:8000")

# we know the source_id and stream name from the driver,
# so we can get a stream object for it
tank_level = client.stream("demo-tank", "level")

# print the last 12 readings from the stream
print(tank_level.dataframe().tail(12))
```

This should give you something like:

```
┌────────────────────────────────┬───────────┐
│ time                           ┆ value     │
│ ---                            ┆ ---       │
│ datetime[ns, UTC]              ┆ f64       │
╞════════════════════════════════╪═══════════╡
│ 2026-12-02 16:39:36.542590 UTC ┆ 19.268252 │
│ 2026-12-02 16:39:37.573700 UTC ┆ 11.479157 │
│ 2026-12-02 16:39:38.601471 UTC ┆ 11.559781 │
│ 2026-12-02 16:39:39.634803 UTC ┆ 11.770174 │
│ 2026-12-02 16:39:40.657061 UTC ┆ 12.021084 │
│ …                              ┆ …         │
│ 2026-12-02 16:39:43.732175 UTC ┆ 20.47206  │
│ 2026-12-02 16:39:44.763476 UTC ┆ 8.001277  │
│ 2026-12-02 16:39:45.787773 UTC ┆ 8.279321  │
│ 2026-12-02 16:39:46.802020 UTC ┆ 8.333916  │
│ 2026-12-02 16:39:47.833444 UTC ┆ 8.746727  │
└────────────────────────────────┴───────────┘
```

Plotting this data reveals the spikes that we added to the readings, which is what we expect from our fake data source.

{{< figure width="100%" src="/posts/tools/acquirium/tank-level-raw.png" alt="Raw tank level readings, showing random spikes" >}}

Now, let's add a soft sensor to clean up the data and remove the spikes. We'll do this in the next section.

## 3. Cleaning the Data with a Soft Sensor

This is the first real "new" part -- the code above is very similar to what we've had in Acquirium so far.

We can see from the plot above that our data has some obvious spikes, which might complicate downstream analysis.
To clean this up, we're going to add a soft sensor that will apply a **canonical transform** to the data.
This transform will:

- flag readings more than 1.5 standard deviations away from the mean,
- replace those readings by interpolating between the remaining values.

I'm arbitrarily going to choose a 30 second window for the transform. The function will be applied to every 30 seconds of data, and we'll return the readings at their original timestamps. If a spike is at the edge of a window and there's nothing to interpolate from on one side, that reading will be left out of the cleaned series.
First, let's define the transform. This is done by subclassing `CanonicalTransform`{{< sn >}}Because this is a *canonical* transform, when we ask for the tank level data in the future, we'll get the cleaned values instead of the raw values.
We can stack canonical transforms on top of each other by passing a transform's `output()` as the next transform's `measurement`. This allows us to build a chain of transforms that can be applied to the data, and we can add new transforms without having to change the existing ones.
You can also apply other non-canonical transforms to the cleaned data, which we'll see in a later post.{{< /sn >}}
and implementing the `calculate()` method, which takes a DataFrame of readings and a context dictionary, and returns a DataFrame with the cleaned values.

`readings` is a Polars DataFrame with the following columns:

- `time` is the timestamp of the reading.
- `value` is the numeric value of the reading.
- `text` holds text readings and is null for our tank levels.
- `stream` is the URI of the input stream.

`context` contains `output_time`, `window_start`, `window_end`, `scope`, and `parameters`. For a fixed bucket, `output_time` is the start of the window. Here we return the original timestamps in `time`, so Acquirium uses those for the cleaned readings.

We'll use the `FixedBucket` class to define the window size for the transform. This will group the readings into 30 second windows, and call the `calculate()` method for each window.

This code goes into its own file, which we'll call `clean_level.py`:

```python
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
```

Now, we'll tell Acquirium about the transform by adding it to the configuration file. The `spec` points to the transform instance, which is `clean_level` in this case.

```toml
[[transforms]]
spec = "clean_level.py:clean_level"
```

With the server still running, apply the updated configuration from another terminal in the same directory.

```bash
uv run acquirium reload --config acquirium.toml
```

Once the transform has processed some readings, use the same `tank_level` object from the Python session above to compare the views.
These two calls to `dataframe()` return the same readings, but the first one returns the cleaned values, while the second one returns the raw (original) values.

```python
print(tank_level.dataframe().tail(12))
print(tank_level.dataframe(view="raw").tail(12))
```

In the plotted data, we can see that the spikes have been removed and replaced with interpolated values.

{{< figure width="100%" src="/posts/tools/acquirium/tank-level-canonical.png" alt="Tank level after replacing spikes with interpolated values." >}}

There are a large number of changes made to Acquirium to make the above possible, and I haven't even touched on the more advanced features of the soft sensor framework, like non-canonical transforms, parameterization, and state management. In future posts, I'll go into more detail on these topics and show how they can be used to build more complex soft sensors.
