// Typed shapes for the JSON produced by the SiennaScope data pipeline.
// These mirror pipeline/siennascope_pipeline/exporter.py.

export interface TechMeta {
  label: string;
  color: string;
  group: string;
  order: number;
}

export interface ZoneMeta {
  color: string;
  blurb: string;
}

export interface Bus {
  id: string;
  name: string;
  zone: string;
  x: number;
  y: number;
  base_kv: number;
  type: string;
}

export interface Branch {
  id: string;
  name: string;
  from: string;
  to: string;
  rating: number;
  x_pu: number;
  kind: string;
}

export interface Generator {
  id: string;
  name: string;
  bus: string;
  zone: string;
  tech: string;
  capacity: number;
  var_cost: number;
  co2: number;
}

export interface SystemData {
  name: string;
  base_power_mva: number;
  n_bus: number;
  n_branch: number;
  n_generators: number;
  n_storage: number;
  total_capacity_mw: number;
  buses: Bus[];
  branches: Branch[];
  generators: Generator[];
  fleet_mw: Record<string, number>;
  fleet_by_zone_mw: Record<string, Record<string, number>>;
  tech_meta: Record<string, TechMeta>;
  zone_meta: Record<string, ZoneMeta>;
}

export interface WeekBlock {
  start_hour: number;
  load: number[];
  price: number[];
  dispatch: Record<string, number[]>;
  curtailment: number[];
}

export interface DurationCurve {
  pct: number[];
  value: number[];
}

export interface OperationsData {
  kpis: {
    demand_gwh: number;
    generation_gwh: Record<string, number>;
    renewable_share: number;
    clean_share: number;
    emissions_mt: number;
    emissions_rate_kg_per_mwh: number;
    avg_price: number;
    peak_price: number;
    peak_demand_mw: number;
    min_demand_mw: number;
    load_factor: number;
    curtailment_gwh: number;
    curtailment_pct: number;
    unserved_mwh: number;
    fuel_cost_busd: number;
    storage_throughput_gwh: number;
  };
  capacity_factor: Record<string, number>;
  summer_week: WeekBlock;
  winter_week: WeekBlock;
  price_duration: DurationCurve;
  load_duration: DurationCurve;
  monthly_generation_gwh: Record<string, number[]>;
  monthly_emissions_mt: number[];
  tech_order: string[];
}

export interface Snapshot {
  label: string;
  hour: number;
  total_load_mw: number;
  energy_price: number;
  lmp: Record<string, number>;
  zone_price: Record<string, number>;
  gen_by_bus: Record<string, number>;
  load_by_bus: Record<string, number>;
  flows: Record<string, number>;
  loading: Record<string, number>;
  congested: string[];
  by_tech: Record<string, number>;
}

export interface PowerFlowData {
  snapshots: Record<string, Snapshot>;
  price_spread: Record<string, number>;
}

export interface ExpansionData {
  scenario: string;
  periods: number[];
  capacity_mw: Record<string, number[]>;
  new_builds_mw: Record<string, number[]>;
  generation_gwh: Record<string, number[]>;
  emissions_mt: number[];
  emissions_cap_mt: number[];
  annual_cost_busd: number[];
  investment_busd: number[];
  reserve_margin: number[];
  objective_busd: number;
  assumptions: {
    demand_growth: number;
    discount_rate: number;
    reserve_margin_target: number;
    coal_retirement_year: number;
  };
}

export interface MetaData {
  generated_at: string;
  seed: number;
  base_power_mva: number;
  study: string;
  pipeline_version: string;
  studies: string[];
  tech_meta: Record<string, TechMeta>;
  zone_meta: Record<string, ZoneMeta>;
}
