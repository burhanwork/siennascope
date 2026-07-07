using Test
using SiennaScope
using PowerSystems

const PSY = PowerSystems

@testset "SiennaScope.jl" begin
    include("test_system.jl")
    include("test_operations.jl")
    include("test_expansion.jl")
    include("test_powerflow.jl")
end
