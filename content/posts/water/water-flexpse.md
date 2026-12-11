---
title: "Generating FlexPSE models"
date: 2026-12-11
categories: ['watr', 'water','flex-pse','ontology']
type: post
maturity: seedling
updates:
    - date: "2026-12-11"
      note: "Initial post. Mostly proof of concept! Very little testing has been done."
---


The WaTr ontology helps us model water treatment system trains, sensors, and processes in a knowledge graph.
We'd like to use that knowledge graph to generate FlexPSE models for simulation and optimization of water treatment systems.

All of the examples in this post use the code in the [watr-codec GitHub repository](https://github.com/DataDrivenCPS/watr-codec/pull/14). Check out the repo and run these commands to get started:

```bash
uv tool install '.[flex]'
flex-shacl --help
```

We'll start with a simple water treatment train consisting of a pump and a tank, where the pump fills the tank.
The plant also has a behind-the-meter battery that shifts electrical demand across time at the site's grid connection.

This model can be represented in the WaTr ontology as a system with three members: a pump, a tank, and a battery.
We also add a number of properties that represent the data we will be observing and simulating. For a real plant, these properties would also represent the real-world telemetry that we could compare against our simulated data (but that's a future topic!).

```ttl
@prefix : <urn:example:pump-tank-battery#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix quantitykind: <http://qudt.org/vocab/quantitykind/> .
@prefix qudt: <http://qudt.org/schema/qudt/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix s223: <http://data.ashrae.org/standard223#> .
@prefix unit: <http://qudt.org/vocab/unit/> .
@prefix watr: <https://watermetadata.org/ontology/watr#> .

<urn:example:pump-tank-battery> a owl:Ontology ;
    rdfs:label "Pump, storage tank, and battery load shifting" ;
    owl:imports <https://watermetadata.org/ontology/watr>,
        <http://data.ashrae.org/standard223/1.0/model/all> .

:facility a s223:System ;
    rdfs:label "Water supply and electrical storage facility" ;
    rdfs:comment "The pump fills the tank, which supplies the facility draw. The pump load and battery charging and discharging are accounted for at the same site electrical boundary." ;
    s223:hasMember :pump, :tank, :battery ;
    s223:hasBoundaryConnectionPoint :pump-suction, :tank-delivery, :battery-grid ;
    s223:hasProperty :water-demand, :grid-power .

# Water enters at the pump suction and leaves at the tank delivery port.
:pump a watr:Pump ;
    rdfs:label "Water supply pump" ;
    s223:hasConnectionPoint :pump-suction, :pump-discharge ;
    s223:hasProperty :pump-max-flow, :pump-energy-intensity, :pump-power .

:pump-suction a s223:InletConnectionPoint ;
    rdfs:label "Pump suction" ;
    s223:hasMedium s223:Fluid-Water ;
    s223:isConnectionPointOf :pump ;
    s223:hasProperty :pump-flow .

:pump-discharge a s223:OutletConnectionPoint ;
    rdfs:label "Pump discharge" ;
    s223:hasMedium s223:Fluid-Water ;
    s223:isConnectionPointOf :pump .

:tank a watr:Tank ;
    rdfs:label "Water storage tank" ;
    s223:hasConnectionPoint :tank-fill, :tank-delivery ;
    s223:hasProperty :tank-capacity, :stored-water-volume .

:tank-fill a s223:InletConnectionPoint ;
    rdfs:label "Tank fill port" ;
    s223:hasMedium s223:Fluid-Water ;
    s223:isConnectionPointOf :tank .

:tank-delivery a s223:OutletConnectionPoint ;
    rdfs:label "Tank delivery port" ;
    s223:hasMedium s223:Fluid-Water ;
    s223:isConnectionPointOf :tank .

:fill-pipe a s223:Pipe ;
    rdfs:label "Pump discharge to tank fill" ;
    s223:hasMedium s223:Fluid-Water ;
    s223:cnx :pump-discharge, :tank-fill .

:pump-max-flow a s223:QuantifiableProperty ;
    rdfs:label "Maximum pumping flow" ;
    s223:hasAspect s223:Aspect-Maximum ;
    s223:hasValue 300.0 ;
    qudt:hasQuantityKind quantitykind:VolumeFlowRate ;
    qudt:hasUnit unit:M3-PER-HR .

:pump-energy-intensity a s223:QuantifiableProperty ;
    rdfs:label "Electrical energy per volume pumped" ;
    s223:hasAspect s223:Aspect-Nominal ;
    s223:hasValue 500.0 ;
    qudt:hasQuantityKind quantitykind:EnergyDensity ;
    qudt:hasUnit unit:W-HR-PER-M3 .

:tank-capacity a s223:QuantifiableProperty ;
    rdfs:label "Maximum tank storage volume" ;
    s223:hasAspect s223:Aspect-Maximum ;
    s223:hasValue 1000.0 ;
    qudt:hasQuantityKind quantitykind:Volume ;
    qudt:hasUnit unit:M3 .

:water-demand a s223:QuantifiableProperty ;
    rdfs:label "Constant water delivery demand" ;
    s223:hasAspect s223:Aspect-Setpoint ;
    s223:hasValue 100.0 ;
    qudt:hasQuantityKind quantitykind:VolumeFlowRate ;
    qudt:hasUnit unit:M3-PER-HR .

:pump-flow a s223:QuantifiableObservableProperty ;
    rdfs:label "Pump inlet flow" ;
    qudt:hasQuantityKind quantitykind:VolumeFlowRate ;
    qudt:hasUnit unit:M3-PER-HR .

:pump-power a s223:QuantifiableObservableProperty ;
    rdfs:label "Pump electrical power" ;
    qudt:hasQuantityKind quantitykind:ElectricPower ;
    qudt:hasUnit unit:KiloW .

:stored-water-volume a s223:QuantifiableObservableProperty ;
    rdfs:label "Stored water volume" ;
    qudt:hasQuantityKind quantitykind:Volume ;
    qudt:hasUnit unit:M3 .

# The battery exchanges electricity through a single bidirectional port.
:battery a watr:Battery ;
    rdfs:label "Behind-the-meter battery" ;
    s223:hasConnectionPoint :battery-grid ;
    s223:hasProperty :battery-energy-rating, :max-charge-power, :max-discharge-power,
        :charge-efficiency, :discharge-efficiency, :min-soc, :max-soc, :state-of-charge .

:battery-grid a s223:BidirectionalConnectionPoint ;
    rdfs:label "Battery electrical connection" ;
    s223:hasMedium s223:Constituent-Electricity ;
    s223:isConnectionPointOf :battery ;
    s223:hasProperty :charge-power, :discharge-power .

# Both directions share one port, so aspects distinguish their ratings and observations.
:charging a s223:EnumerationKind-Aspect ;
    rdfs:label "Charging direction" ;
    rdfs:comment "Electricity flows into storage." .

:discharging a s223:EnumerationKind-Aspect ;
    rdfs:label "Discharging direction" ;
    rdfs:comment "Electricity flows out of storage." .

:battery-energy-rating a s223:QuantifiableProperty ;
    rdfs:label "Rated stored energy" ;
    s223:hasAspect s223:Aspect-Rated ;
    s223:hasValue 2000.0 ;
    qudt:hasQuantityKind quantitykind:Energy ;
    qudt:hasUnit unit:KiloW-HR .

:max-charge-power a s223:QuantifiableProperty ;
    rdfs:label "Maximum charging power" ;
    s223:hasAspect s223:Aspect-Maximum, :charging ;
    s223:hasValue 500.0 ;
    qudt:hasQuantityKind quantitykind:ElectricPower ;
    qudt:hasUnit unit:KiloW .

:max-discharge-power a s223:QuantifiableProperty ;
    rdfs:label "Maximum discharging power" ;
    s223:hasAspect s223:Aspect-Maximum, :discharging ;
    s223:hasValue 500.0 ;
    qudt:hasQuantityKind quantitykind:ElectricPower ;
    qudt:hasUnit unit:KiloW .

:charge-efficiency a s223:QuantifiableProperty ;
    rdfs:label "Charging efficiency" ;
    s223:hasAspect s223:Aspect-Nominal, :charging ;
    s223:hasValue 95.0 ;
    qudt:hasQuantityKind quantitykind:Efficiency ;
    qudt:hasUnit unit:PERCENT .

:discharge-efficiency a s223:QuantifiableProperty ;
    rdfs:label "Discharging efficiency" ;
    s223:hasAspect s223:Aspect-Nominal, :discharging ;
    s223:hasValue 95.0 ;
    qudt:hasQuantityKind quantitykind:Efficiency ;
    qudt:hasUnit unit:PERCENT .

:min-soc a s223:QuantifiableProperty ;
    rdfs:label "Minimum operating state of charge" ;
    s223:hasAspect s223:Aspect-Minimum ;
    s223:hasValue 10.0 ;
    qudt:hasQuantityKind quantitykind:StateOfCharge ;
    qudt:hasUnit unit:PERCENT .

:max-soc a s223:QuantifiableProperty ;
    rdfs:label "Maximum operating state of charge" ;
    s223:hasAspect s223:Aspect-Maximum ;
    s223:hasValue 90.0 ;
    qudt:hasQuantityKind quantitykind:StateOfCharge ;
    qudt:hasUnit unit:PERCENT .

:state-of-charge a s223:QuantifiableObservableProperty ;
    rdfs:label "Battery state of charge" ;
    qudt:hasQuantityKind quantitykind:StateOfCharge ;
    qudt:hasUnit unit:PERCENT .

:charge-power a s223:QuantifiableObservableProperty ;
    rdfs:label "Battery charging power" ;
    s223:hasAspect :charging ;
    qudt:hasQuantityKind quantitykind:ElectricPower ;
    qudt:hasUnit unit:KiloW .

:discharge-power a s223:QuantifiableObservableProperty ;
    rdfs:label "Battery discharging power" ;
    s223:hasAspect :discharging ;
    qudt:hasQuantityKind quantitykind:ElectricPower ;
    qudt:hasUnit unit:KiloW .

:grid-power a s223:QuantifiableObservableProperty ;
    rdfs:label "Net site electrical demand" ;
    qudt:hasQuantityKind quantitykind:ElectricPower ;
    qudt:hasUnit unit:KiloW .
```

## Validation

First, we validate the model using SHACL. This tells us whether the model is well-formed and meets the requirements of the WaTr ontology.

```bash
flex-shacl validate examples/flexpse/pump-tank-battery/plant.ttl
```

This outputs:

```
FlexPSE components selected: 0.
Add flex:model annotations to check FlexPSE configuration.
plant.ttl conforms against FlexPSE shapes + WaTr 0.3.rc2 + ASHRAE 223.

[Warning] :charge-power · http://data.ashrae.org/standard223#ObservableProperty
  s223: An `ObservableProperty` is usually referred to by a `Sensor` using the relation `observes`.
  Detail: at least 1 value(s) required along ^<http://data.ashrae.org/standard223#observes>, found 0

[Warning] :discharge-power · http://data.ashrae.org/standard223#ObservableProperty
  s223: An `ObservableProperty` is usually referred to by a `Sensor` using the relation `observes`.
  Detail: at least 1 value(s) required along ^<http://data.ashrae.org/standard223#observes>, found 0

[Warning] :grid-power · http://data.ashrae.org/standard223#ObservableProperty
  s223: An `ObservableProperty` is usually referred to by a `Sensor` using the relation `observes`.
  Detail: at least 1 value(s) required along ^<http://data.ashrae.org/standard223#observes>, found 0

[Warning] :pump-flow · http://data.ashrae.org/standard223#ObservableProperty
  s223: An `ObservableProperty` is usually referred to by a `Sensor` using the relation `observes`.
  Detail: at least 1 value(s) required along ^<http://data.ashrae.org/standard223#observes>, found 0

[Warning] :pump-power · http://data.ashrae.org/standard223#ObservableProperty
  s223: An `ObservableProperty` is usually referred to by a `Sensor` using the relation `observes`.
  Detail: at least 1 value(s) required along ^<http://data.ashrae.org/standard223#observes>, found 0

[Warning] :state-of-charge · http://data.ashrae.org/standard223#ObservableProperty
  s223: An `ObservableProperty` is usually referred to by a `Sensor` using the relation `observes`.
  Detail: at least 1 value(s) required along ^<http://data.ashrae.org/standard223#observes>, found 0

[Warning] :stored-water-volume · http://data.ashrae.org/standard223#ObservableProperty
  s223: An `ObservableProperty` is usually referred to by a `Sensor` using the relation `observes`.
  Detail: at least 1 value(s) required along ^<http://data.ashrae.org/standard223#observes>, found 0
```

There are a bunch of warnings here because the ontology complains about observable properties without sensors. We can handle this later when we integrate the model with an actual plant, but for now this will suffice.
Note the first few lines:

```
FlexPSE components selected: 0.
Add flex:model annotations to check FlexPSE configuration.
```

These tell us that we haven't yet told the system which FlexPSE components to use for the equipment in our knowledge graph. In the future we will try to handle this automatically, but for now we run a simple script (`annotate.py`) to add the necessary annotations to the model.

The script first runs this SPARQL UPDATE to choose a FlexPSE model for each piece of equipment:

```sparql
PREFIX watr: <https://watermetadata.org/ontology/watr#>
PREFIX flex: <https://flex-pse.org/ns#>

INSERT { ?equipment flex:model ?shape . }
WHERE {
    VALUES (?equipmentType ?shape) {
        (watr:Pump    flex:PumpShape)
        (watr:Tank    flex:TankShape)
        (watr:Battery flex:BatteryModelShape)
    }
    ?equipment a ?equipmentType .
    FILTER NOT EXISTS { ?equipment flex:model ?existingShape . }
}
```

It then copies the battery ratings we already put in the graph into the fields FlexPSE expects. The energy capacity and power limits are copied over as plain numbers:

```sparql
INSERT { ?battery ?field ?value . }
WHERE {
    VALUES (?property ?field ?unit) {
        (plant:battery-energy-rating flex:energy_capacity     unit:KiloW-HR)
        (plant:max-charge-power      flex:power_charge_max    unit:KiloW)
        (plant:max-discharge-power   flex:power_discharge_max unit:KiloW)
    }
    ?battery flex:model flex:BatteryModelShape ;
        s223:hasProperty ?property .
    ?property s223:hasValue ?value ;
        qudt:hasUnit ?unit .
    FILTER NOT EXISTS { ?battery ?field ?existingValue . }
}
```

A second, similar update does the same for the efficiencies and state-of-charge limits, wrapping each value in a `qudt:QuantityValue` so that its percent unit comes along with it.

Here's how to run the script:

```bash
uv run examples/flexpse/pump-tank-battery/annotate.py \
  examples/flexpse/pump-tank-battery/plant.ttl --output plant_annotated.ttl
```

Now, when we re-run validation, we see that the FlexPSE components have been selected, but the model isn't quite ready yet.

```bash
# here, I'm using --profile flex to ignore the warnings from before
flex-shacl validate plant_annotated.ttl --profile flex
```

This gives the following output:

```
Applied 23 FlexPSE defaults for validation.
FlexPSE components selected: 3.
plant_annotated.ttl does not conform against FlexPSE shapes.

[Violation] :pump · https://flex-pse.org/ns#PumpShape
  Set flex:property_package to an IRI typed as exactly one supported package: flex:SimpleAqueousFlow, flex:SimpleGasFlow.
  Detail: at least 1 value(s) required along flex:property_package, found 0

[Violation] :tank · https://flex-pse.org/ns#TankShape
  Set flex:property_package to an IRI typed as exactly one supported package: flex:SimpleAqueousFlow, flex:SimpleGasFlow.
  Detail: at least 1 value(s) required along flex:property_package, found 0
```

The codec applies FlexPSE's default values to the model, and the battery is fully specified thanks to the ratings we copied over. There are still two things it needs our input on: the property packages for the pump and the tank.

## Repairing/Completing the Model

The FlexPSE codec requires all of the necessary information to be present in the knowledge graph so that it can generate the FlexPSE model programmatically. You can edit the graph directly, but there's also a tool that uses the validation shapes to give you more context and, where possible, suggest fixes. Once you provide the right information, it adds it to the graph for you.

```bash
flex-shacl repair plant_annotated.ttl --output plant_repaired.ttl
```

This starts an interactive session that walks through each validation error and asks how we want to fix it. The interface could be improved, and it almost certainly shouldn't be a command-line tool, but this is what I have working, so it's what we're going to use!

Rather than showing the entire session, I'll just show each of the prompts it gives us:

```
Focus node :pump
  Value node :pump
    flex:property_package (flex:PumpShape) · Missing 1 value
      Set flex:property_package to an IRI typed as exactly one supported package: flex:SimpleAqueousFlow, flex:SimpleGasFlow.
      1. Create :pump-SimpleAqueousFlow (flex:SimpleAqueousFlow, pressure enabled) and link it
      2. Create :pump-SimpleGasFlow (flex:SimpleGasFlow) and link it
      Option number or your own value (m to force manual entry), Enter to skip, q to finish. 1
      Accepted.
```

Here, it noted that the pump is missing a property package and offered the two options it knows about. I selected option 1, which created a `SimpleAqueousFlow` property package (with pressure enabled) and linked it to the pump.

```
Focus node :tank
  Value node :tank
    flex:property_package (flex:TankShape) · Missing 1 value
      Set flex:property_package to an IRI typed as exactly one supported package: flex:SimpleAqueousFlow, flex:SimpleGasFlow.
      1. :pump-SimpleAqueousFlow (existing resource)
      2. Create :tank-SimpleAqueousFlow (flex:SimpleAqueousFlow, pressure enabled) and link it
      3. Create :tank-SimpleGasFlow (flex:SimpleGasFlow) and link it
      Option number or your own value (m to force manual entry), Enter to skip, q to finish. 1
      Accepted.
```

Similarly, I selected the existing aqueous flow package for the tank.

When the session finishes, it writes the result to `plant_repaired.ttl`. We can now re-run validation on the new model:

```bash
flex-shacl validate plant_repaired.ttl --profile flex
```

Success!

```
FlexPSE components selected: 3.
plant_repaired.ttl conforms against FlexPSE shapes.
No SHACL findings.
```

## Generating the FlexPSE model

At this point, let's look at how the knowledge graph has changed to support generating the FlexPSE model. Here's what our pump looked like before:

```ttl
:pump a watr:Pump ;
    rdfs:label "Water supply pump" ;
    s223:hasConnectionPoint :pump-suction, :pump-discharge ;
    s223:hasProperty :pump-max-flow, :pump-energy-intensity, :pump-power .
```

and here's what it looks like after the repair and application of the defaults:

```ttl
:pump a watr:Pump ;
    rdfs:label "Water supply pump" ;
    s223:hasConnectionPoint :pump-discharge,
        :pump-suction ;
    s223:hasProperty :pump-energy-intensity,
        :pump-max-flow,
        :pump-power ;
    flex:allow_pass_through true ;
    flex:dynamic false ;
    flex:efficiency [ a qudt:QuantityValue ;
            qudt:numericValue 7e-01 ;
            qudt:unit unit:UNITLESS ] ;
    flex:has_holdup false ;
    flex:model flex:PumpShape ;
    flex:power_relation "constant_intensity"^^xsd:string ;
    flex:property_package :pump-SimpleAqueousFlow .
```

If you inspect `plant_repaired.ttl`, you'll see that the defaults have been applied to all of the components in the model.

Now we can generate the FlexPSE model using the `flex-shacl scaffold` command. This generates a Python representation of the FlexPSE model. We could just as easily execute that code and export the JSON-serialized FlexPSE model, but we'll stick with Python for now.

```bash
flex-shacl scaffold plant_repaired.ttl --output plant.py
```

This generates a Python file that looks like this:

```python
'Editable FlexPSE scaffold for plant_repaired.ttl. Review the TODOs before using it.'

import pyomo.environ as pyo
from flexops import PlantBlock, TimeBlock, unit_models
from flexops import properties
from flexops.core.units import parse_quantity
from pyomo.network import Arc

model = pyo.ConcreteModel(name='plant_repaired')
# Review this example time horizon for your operating data.
model.time_block = TimeBlock(start_date="2025-01-01", end_date="2025-01-01T00:45",
                            time_step=15 * pyo.units.min)
model.plant = PlantBlock(time_block=model.time_block)

# Property packages
model.pump_SimpleAqueousFlow = properties.SimpleAqueousFlow(
    has_pressure=True,
)

# Units
# Behind-the-meter battery (urn:example:pump-tank-battery#battery)
model.plant.battery = unit_models.BatteryModel(
    dynamic=False,
    has_holdup=False,
    allow_pass_through=False,
    energy_capacity=parse_quantity({'value': 2000.0, 'units': 'kWh'}),
    power_charge_max=parse_quantity({'value': 500.0, 'units': 'kW'}),
    power_discharge_max=parse_quantity({'value': 500.0, 'units': 'kW'}),
    eta_charge=0.9500000000000001,
    eta_discharge=0.9500000000000001,
    soc_min=0.1,
    soc_max=0.9,
    initial_soc=0.5,
    fix_initial_state=True,
    cyclic=False,
    soh=0.85,
    charge_leakage_rate=parse_quantity({'value': 0.0005, 'units': '1/d'}),
)

# Water supply pump (urn:example:pump-tank-battery#pump)
model.plant.pump = unit_models.Pump(
    dynamic=False,
    has_holdup=False,
    property_package=model.pump_SimpleAqueousFlow,
    allow_pass_through=True,
    power_relation='constant_intensity',
    efficiency=0.7,
)

# Water storage tank (urn:example:pump-tank-battery#tank)
model.plant.tank = unit_models.Tank(
    dynamic=False,
    has_holdup=False,
    property_package=model.pump_SimpleAqueousFlow,
    allow_pass_through=True,
    min_volume=parse_quantity({'value': 0.0, 'units': 'm^3'}),
    max_volume=parse_quantity({'value': 1000.0, 'units': 'm^3'}),
    initial_volume=parse_quantity({'value': 500.0, 'units': 'm^3'}),
    fix_initial_state=True,
    cyclic=False,
    level_min=0.0,
    level_max=1.0,
)


# Connections
# Pump discharge to tank fill (urn:example:pump-tank-battery#fill-pipe)
# ASHRAE 223 connection pump.pump-discharge -> tank.tank-fill
model.plant.fill_pipe = Arc(
    source=model.plant.pump.find_component('outlet'),
    destination=model.plant.tank.find_component('inlet'),
)

pyo.TransformationFactory("network.expand_arcs").apply_to(model)
```

The connection between the pump and tank was pulled out of the knowledge graph, and the unit models are instantiated from the graph's contents. Note that the battery's ratings made it all the way through: the percentages from the graph show up as fractions (the efficiencies are 0.95, give or take floating-point noise). The result can now be tweaked, run, and folded into any downstream process that uses a FlexPSE model. The same ideas should also carry over to other packages built on top of Pyomo.
