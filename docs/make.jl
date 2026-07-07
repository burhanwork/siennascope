using Documenter
using SiennaScope

DocMeta.setdocmeta!(SiennaScope, :DocTestSetup, :(using SiennaScope); recursive = true)

makedocs(;
    modules = [SiennaScope],
    authors = "SiennaScope contributors",
    sitename = "SiennaScope",
    format = Documenter.HTML(;
        prettyurls = get(ENV, "CI", "false") == "true",
        canonical = "https://burhanwork.github.io/SiennaScope.jl",
        edit_link = "main",
        assets = String[],
    ),
    # Keep the docs build resilient: missing docstrings and cross-references warn
    # rather than fail, so documentation deploys even as the API evolves.
    warnonly = [:missing_docs, :cross_references],
    pages = [
        "Home" => "index.md",
        "Getting Started" => "getting-started.md",
        "Tutorials" => [
            "Production-Cost Operations" => "tutorials/production_cost.md",
            "Capacity Expansion" => "tutorials/capacity_expansion.md",
            "Network Power Flow" => "tutorials/power_flow.md",
        ],
        "How-To Guides" => [
            "Build a System from CSV" => "how-to/build-a-system.md",
            "Regenerate Results" => "how-to/regenerate-results.md",
        ],
        "Explanation" => [
            "Architecture" => "explanation/architecture.md",
            "Formulations" => "explanation/formulations.md",
        ],
        "Training" => "training/index.md",
        "Reference" => "reference/api.md",
    ],
)

deploydocs(;
    repo = "github.com/burhanwork/siennascope",
    devbranch = "main",
)
