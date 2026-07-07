# Network power-flow analysis with PowerFlows.jl and PowerNetworkMatrices.jl.
#
# Provides AC and DC power-flow solutions plus PTDF-based branch-flow and
# loading analysis for a chosen operating snapshot. These results back the
# studio's locational-price and congestion views.

struct PowerFlowResults
    branch_flow_mw::Dict{String,Float64}
    branch_loading_pct::Dict{String,Float64}
    bus_voltage_pu::Dict{String,Float64}
    ptdf::Any
    congested::Vector{String}
end

"""
    run_power_flow(sys; dc=true, ac=true)

Solve the network power flow for the current operating point of `sys`. Computes
the PTDF matrix, DC branch flows and per-branch loadings, and (optionally) a
full AC solution for bus voltage magnitudes. Returns [`PowerFlowResults`].
"""
function run_power_flow(sys::System; dc::Bool = true, ac::Bool = true)
    ptdf = PowerNetworkMatrices.PTDF(sys)

    branch_flow = Dict{String,Float64}()
    loading = Dict{String,Float64}()
    congested = String[]
    if dc
        dc_result = solve_powerflow(DCPowerFlow(), sys)
        flows = dc_result["flow_results"]
        for row in eachrow(flows)
            name = row.line_name
            flow_mw = row.P_from_to * get_base_power(sys)
            rating_mw = get_rating(get_component(Branch, sys, name)) * get_base_power(sys)
            branch_flow[name] = flow_mw
            load = abs(flow_mw) / rating_mw
            loading[name] = 100 * load
            load >= 0.985 && push!(congested, name)
        end
    end

    voltages = Dict{String,Float64}()
    if ac
        ac_result = solve_powerflow(ACPowerFlow(), sys)
        for row in eachrow(ac_result["bus_results"])
            voltages[string(row.bus_number)] = row.Vm
        end
    end

    return PowerFlowResults(branch_flow, loading, voltages, ptdf, congested)
end

"""
    ptdf_branch_flows(sys, injections)

Compute branch flows (MW) for a vector/dict of nodal net injections (MW) using
the PTDF model — the linear sensitivity of branch flow to bus injection.
"""
function ptdf_branch_flows(sys::System, injections::AbstractVector)
    ptdf = PowerNetworkMatrices.PTDF(sys)
    return ptdf.data' * injections .* get_base_power(sys)
end

"""
    line_utilization(pf::PowerFlowResults; threshold=90.0)

Return the branches loaded above `threshold` percent, sorted most-loaded first —
a quick screen for transmission bottlenecks worth reinforcing.
"""
function line_utilization(pf::PowerFlowResults; threshold::Float64 = 90.0)
    loaded = [(name, pct) for (name, pct) in pf.branch_loading_pct if pct >= threshold]
    return sort(loaded; by = x -> x[2], rev = true)
end
