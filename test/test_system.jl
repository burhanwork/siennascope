@testset "System construction" begin
    sys = build_tri_regional_system(; with_time_series = false)

    @test sys isa System
    @test length(get_components(ACBus, sys)) == 12
    @test length(get_components(Line, sys)) == 17
    @test length(get_components(PSY.Area, sys)) == 3

    thermal = collect(get_components(ThermalStandard, sys))
    renewable = collect(get_components(RenewableDispatch, sys))
    hydro = collect(get_components(HydroDispatch, sys))
    @test length(thermal) == 14          # 1 nuclear + 2 coal + 5 gas_cc + 6 gas_ct
    @test length(renewable) == 10        # 1 offshore + 4 onshore wind + 5 solar
    @test length(hydro) == 3
    @test length(get_components(EnergyReservoirStorage, sys)) == 3

    # Reference bus is unique and present
    refs = [b for b in get_components(ACBus, sys) if get_bustype(b) == ACBusTypes.REF]
    @test length(refs) == 1

    # Total installed capacity is in the expected range (~10 GW)
    total_cap = sum(get_base_power(g) for g in get_components(Generator, sys))
    @test 9_000 <= total_cap <= 11_000

    # Nuclear must-run is committed and has a positive minimum
    nuc = get_component(ThermalStandard, sys, "NUC1")
    @test get_must_run(nuc)
    @test get_active_power_limits(nuc).min > 0
end

@testset "Time series attachment" begin
    sys = build_tri_regional_system(; with_time_series = true)
    load = first(get_components(PowerLoad, sys))
    @test has_time_series(load)
    solar = get_component(RenewableDispatch, sys, "PV_D1")
    @test has_time_series(solar)
end
