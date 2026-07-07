using PowerSimulations
const PSI = PowerSimulations

@testset "Operations templates" begin
    uc = SiennaScope.template_unit_commitment()
    ed = SiennaScope.template_economic_dispatch()

    @test uc isa ProblemTemplate
    @test ed isa ProblemTemplate

    # Unit commitment uses binary commitment; economic dispatch does not.
    @test PSI.get_device_formulation(uc.devices[:ThermalStandard]) ==
          ThermalStandardUnitCommitment
    @test PSI.get_device_formulation(ed.devices[:ThermalStandard]) ==
          ThermalStandardDispatch

    # Renewables and loads are modeled in both stages.
    @test haskey(uc.devices, :RenewableDispatch)
    @test haskey(ed.devices, :PowerLoad)
end

# The full sequential UC→ED simulation is exercised only on demand (it is the
# heaviest test); set SIENNASCOPE_RUN_SIM=1 to enable it in CI.
if get(ENV, "SIENNASCOPE_RUN_SIM", "0") == "1"
    @testset "Production-cost simulation (smoke)" begin
        sys = build_tri_regional_system()
        results = run_production_cost(sys; steps = 2)
        @test results isa SimulationResults
    end
end
