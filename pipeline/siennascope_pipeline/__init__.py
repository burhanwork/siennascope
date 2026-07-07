"""SiennaScope reproducible data pipeline.

A transparent, dependency-light Python reimplementation of the SiennaScope
reference study used to generate the results that drive the web "results studio".
The authoritative modeling implementation lives in the Julia package
``SiennaScope.jl`` built on the Sienna platform (PowerSystems.jl,
PowerSimulations.jl, PowerFlows.jl); this pipeline mirrors it closely enough to
produce directly comparable numbers without a Julia toolchain.
"""

__version__ = "1.0.0"
