# IMDb Analytics

[![Pipeline](https://img.shields.io/github/actions/workflow/status/SyNikolai/imdb-analytics/pipeline.yml?branch=main&label=pipeline&logo=githubactions&logoColor=white)](https://github.com/SyNikolai/imdb-analytics/actions/workflows/pipeline.yml)
![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https://raw.githubusercontent.com/SyNikolai/imdb-analytics/main/pyproject.toml&logo=python&logoColor=white)
[![uv](https://img.shields.io/badge/uv-DE5FE9?logo=uv&logoColor=white)](https://github.com/astral-sh/uv)
![DuckDB](https://img.shields.io/badge/DuckDB-FFF000?logo=duckdb&logoColor=black)

A DuckDB warehouse of the public IMDb datasets, and a zoomable map of who has worked with whom in film and television.

**[Read the article and explore the map →](https://synikolai.github.io/imdb-analytics/)**

## Overview and changes

The first version loaded each IMDb file into its own SQLite table with pandas (you can check git history). It was ok as an initial attempt and testing ground of the data, but analytical queries took up to 18 minutes. In terms of memory size the base was around 17G, and any analysis was so computationally expensive that I would need hours just to compute the connections between individuals.

DuckDB is a columnar engine built for exactly this kind of query, and it lives in a single file. Moving to it made a layered warehouse possible, and the graph on top of it.

Currently I am working in a new branch that will replace the version you are looking at as the final version of the project. Things that I plan to change:

- Retrieval only of the relevant data (smaller memory requirements)
- Creating more efficient marts with better sql queries
- Move into a new graph structure with emphasis in computation complexity issues
- Using ml clustering to determine graph clusters
- Utilise better abstraction and decomposition concepts and reduce code redundancy
- Move to a more manageable and easier to use js site
- Automation will include all production parts
- Use a decorator approach for help-functions related to monitoring processess
- Simplify the makefile automation commands so that anyone who clones the project can get the graph with the analysis and any specific custom query on the data through a single command.


## Project architecture

### Before

```mermaid
flowchart LR
    A[IMDb .tsv.gz files] --> B[(SQLite<br/>one table per file)] --> C[pandas queries<br/>in a notebook]
```
---
### After

```mermaid
%%{init: {"themeVariables": {"fontSize": "18px"}, "flowchart": {"nodeSpacing": 40, "rankSpacing": 50}}}%%
flowchart TD
    A["<b>IMDb datasets</b><br/>7 .tsv.gz files, downloaded weekly"]

    subgraph warehouse ["DuckDB warehouse"]
        R["<b>raw</b><br/>every file as downloaded, all text"]
        S["<b>staging</b><br/>typed columns, integer ids, lists"]
        M["<b>marts</b><br/>who worked on what, graph vertices"]
        R --> S --> M
    end

    A --> R
    M --> T["<b>pytest</b><br/>data quality checks"]
    M --> P["<b>Parquet</b><br/>marts for other tools"]
    M --> L["<b>layout</b><br/>k-core skeleton with DrL,<br/>everyone else placed by anchor"]
    L --> D["<b>render</b><br/>coloured density image,<br/>cut into WebP tiles"]
    D --> G["<b>static site</b><br/>article and map on GitHub Pages"]
```

## The warehouse schemas

Every file is initially stored in `raw`, as text. Then `staging` gives every column its proper type, turns IMDb ids such as `nm0000001` into integers, and splits comma lists into real lists. Finally `marts` holds the graph: who worked on what, and an id for every vertex.

The marts are also exported to Parquet, so other tools (pandas, Polars, Spark) can read the results without opening the database.

## Data quality

A pytest suite checks every build. Checks aim to verify that:
 -  No rows are lost between layers.
 -  No value is silently dropped while typing it.
 -  Keys are present and unique.
 -  Every credit points to a real title.

IMDb's own data has a few errors, such as people who died before they were born. Those are reported as warnings and tolerated in small numbers, so a typo upstream doesn't stop the pipeline, but a real change in the data does.

## The graph

**People and titles are both vertices, and 
a credit is an edge between a person and a title**. Linking people directly to each other would turn a title with 10 credited people into 45 edges. The two-sided (bipartite) graph keeps it at 10.

Only films, TV films, series and mini-series are included. TV episodes are left out: one long-running show would otherwise connect thousands of people who never met.

The graph you can view in the project's github page has a skeleton of 2+ million vertices so it offers the most detail on the available data.

## The layout

About 4.5 million vertices are too many for a force-directed layout. So the densest core of the network (its k-core) is laid out first with DrL, and everyone else is placed ring by ring next to their most embedded neighbour.

Placing a vertex at the average of its neighbours was tried first. It put people who worked in two groups in the empty space between them, and the whole map turned into one blob. Refining the layout with ForceAtlas2 was tried too, and it destroyed more structure than it added.

## The map

The map image shows only people; titles shape the layout but aren't drawn. Brightness shows how many people share a spot, on a log scale with a soft glow, so sparse areas stay visible when zoomed out.

Colour shows dense regions. Each region gets its own colour, and neighbouring colours blend into each other. The colours are a visual aid for finding groups, not a community analysis.

The image is 12,288 pixels wide and is cut into WebP tiles, so the browser only loads the part you're looking at.

## The site

The site is fully static: HTML, CSS, JavaScript and JSON, with no backend. You can search for a person, click anyone on the map, and see their strongest collaborators. The lines are shaded by how many titles each pair shared, and clicking one lists those titles.

## Automation

GitHub Actions lints every pull request and rebuilds the warehouse from fresh IMDb data every Monday, then runs the tests and posts a row-count report on the run's summary page. The map is too heavy for the free runners, so it's republished by hand.

## Running it

You need [uv](https://docs.astral.sh/uv/) and about 20 GB of free disk space.

```bash
git clone https://github.com/SyNikolai/imdb-analytics.git
cd imdb-analytics

make all          # create the graph data
make graph-setup  # install the map dependencies
make layout       # position every vertex
make map          # draw the map and export the site data
make article      # build the article page
make preview      # open http://localhost:8000
```

`make test-map` runs the same map pipeline at a small size in a few minutes. Map settings live in `map.toml`.

## Limits

IMDb's free datasets list only the top-billed people of each title, about 10 per title, so smaller roles and most of the crew are missing. Release dates are only available as years.

## Data

The data comes from the [IMDb Non-Commercial Datasets](https://developer.imdb.com/non-commercial-datasets/) and is used for non-commercial purposes only.