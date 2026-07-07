using PowerNetworkMatrices

@testset "Power flow — PTDF" begin
    sys = build_tri_regional_system(; with_time_series = false)
    ptdf = PowerNetworkMatrices.PTDF(sys)

    n_branch = length(get_components(Line, sys))
    n_bus = length(get_components(ACBus, sys))
    @test size(ptdf.data) == (n_bus, n_branch) || size(ptdf.data) == (n_branch, n_bus)

    # PTDF entries are bounded sensitivities.
    @test all(abs.(ptdf.data) .<= 1.0 + 1e-6)
end

# AC/DC power-flow solves require the full network to converge; run on demand.
if get(ENV, "SIENNASCOPE_RUN_PF", "0") == "1"
    @testset "Power flow — DC solve (smoke)" begin
        sys = build_tri_regional_system()
        pf = run_power_flow(sys; ac = false)
        @test pf isa SiennaScope.PowerFlowResults
        @test !isempty(pf.branch_flow_mw)
    end
end
