# Production-cost operations with PowerSimulations.jl.
#
# Implements the canonical sequential production-cost model: a daily
# unit-commitment decision model feeds its commitment status forward to an
# hourly economic-dispatch model via a `SemiContinuousFeedforward`. This is the
# operational backbone behind the studio's dispatch, price and emissions views.

"""
    template_unit_commitment(; network = CopperPlatePowerModel)

Build a `ProblemTemplate` for the day-ahead unit-commitment problem: binary
commitment on thermal units, full renewable dispatch, run-of-river hydro and
storage dispatch, on a copper-plate (or user-supplied) network.
"""
function template_unit_commitment(; network = CopperPlatePowerModel)
    template = ProblemTemplate()
    set_network_model!(template, NetworkModel(network))
    set_device_model!(template, ThermalStandard, ThermalStandardUnitCommitment)
    set_device_model!(template, RenewableDispatch, RenewableFullDispatch)
    set_device_model!(template, PowerLoad, StaticPowerLoad)
    set_device_model!(template, HydroDispatch, HydroDispatchRunOfRiver)
    set_device_model!(template, EnergyReservoirStorage, StorageDispatchWithReserves)
    set_device_model!(template, Line, StaticBranch)
    return template
end

"""
    template_economic_dispatch(; network = CopperPlatePowerModel)

Build a `ProblemTemplate` for the real-time economic-dispatch problem. Thermal
units use `ThermalStandardDispatch`; their on/off status is supplied by the
unit-commitment stage through a feedforward, so no binaries appear here.
"""
function template_economic_dispatch(; network = CopperPlatePowerModel)
    template = ProblemTemplate()
    set_network_model!(template, NetworkModel(network))
    set_device_model!(template, ThermalStandard, ThermalStandardDispatch)
    set_device_model!(template, RenewableDispatch, RenewableFullDispatch)
    set_device_model!(template, PowerLoad, StaticPowerLoad)
    set_device_model!(template, HydroDispatch, HydroDispatchRunOfRiver)
    set_device_model!(template, EnergyReservoirStorage, StorageDispatchWithReserves)
    set_device_model!(template, Line, StaticBranch)
    return template
end

"""
    run_production_cost(sys; horizon_hours=24, steps=7, solver, ed_solver, network)

Build and execute a sequential UC→ED `Simulation` over `steps` daily periods and
return its [`SimulationResults`]. The unit-commitment `OnVariable` is fed forward
to bound the economic-dispatch `ActivePowerVariable` (`SemiContinuousFeedforward`).
"""
function run_production_cost(
    sys::System;
    horizon_hours::Int = 24,
    steps::Int = 7,
    solver = default_milp_solver(),
    ed_solver = default_lp_solver(),
    network = CopperPlatePowerModel,
    simulation_folder::AbstractString = mktempdir(),
)
    uc = template_unit_commitment(; network = network)
    ed = template_economic_dispatch(; network = network)

    models = SimulationModels(
        decision_models = [
            DecisionModel(uc, sys; name = "UC", optimizer = solver,
                horizon = Hour(horizon_hours), system_to_file = false),
            DecisionModel(ed, sys; name = "ED", optimizer = ed_solver,
                horizon = Hour(1), system_to_file = false),
        ],
    )

    sequence = SimulationSequence(
        models = models,
        feedforwards = Dict(
            "ED" => [
                SemiContinuousFeedforward(;
                    component_type = ThermalStandard,
                    source = OnVariable,
                    affected_values = [ActivePowerVariable],
                ),
            ],
        ),
        ini_cond_chronology = InterProblemChronology(),
    )

    sim = Simulation(;
        name = "siennascope_pcm",
        steps = steps,
        models = models,
        sequence = sequence,
        simulation_folder = simulation_folder,
    )

    status = build!(sim)
    status == PSI.SimulationBuildStatus.BUILT ||
        error("Simulation failed to build: $(status)")
    execute!(sim; enable_progress_bar = false)
    return SimulationResults(sim)
end

"""
    run_economic_dispatch(sys; horizon_hours=24, solver, network)

Convenience: solve a single economic-dispatch `DecisionModel` (no commitment
binaries) and return its `OptimizationProblemResults`. Useful for quick checks
and for the LP-relaxation comparison with the Python pipeline.
"""
function run_economic_dispatch(
    sys::System;
    horizon_hours::Int = 24,
    solver = default_lp_solver(),
    network = CopperPlatePowerModel,
)
    template = template_economic_dispatch(; network = network)
    # Without an upstream commitment, dispatch thermal units with their own bounds.
    set_device_model!(template, ThermalStandard, ThermalBasicDispatch)
    model = DecisionModel(template, sys; optimizer = solver, horizon = Hour(horizon_hours))
    build!(model; output_dir = mktempdir())
    solve!(model)
    return OptimizationProblemResults(model)
end
