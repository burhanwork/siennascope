@testset "Capacity expansion" begin
    sys = build_tri_regional_system(; with_time_series = false)
    result = run_capacity_expansion(sys)

    @test result isa SiennaScope.ExpansionResults
    @test length(result.periods) == 6

    # Coal is retired on schedule (capacity goes to zero by 2034).
    coal = result.capacity_mw["coal"]
    @test coal[1] > 0
    @test coal[end] == 0

    # Emissions ratchet downward and respect the cap each period.
    emis = result.emissions_mt
    @test emis[1] > emis[end]
    @test emis[end] <= 0.05
    for p in 1:length(result.periods)
        @test emis[p] <= result.emissions_cap_mt[p] + 1e-3
    end

    # The plan builds clean capacity (solar/wind/storage) over the horizon.
    built_solar = sum(result.new_builds_mw["solar_pv"])
    @test built_solar > 0
    @test result.objective_busd > 0
end
