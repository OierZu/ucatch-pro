<p align="center">
  <img src="docs/images/banner.svg" width="100%"
       alt="U-CATCH PRO. Streamflow for rivers that nobody measures. One year of measured and simulated flow in Villaverde de Arcayos">
</p>

<p align="center">
  <a href="https://github.com/OierZu/ucatch-pro/actions/workflows/ci.yml"><img src="https://github.com/OierZu/ucatch-pro/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776ab" alt="Python 3.10 or later">
  <img src="https://img.shields.io/badge/runs_on-Windows_%7C_Linux-12304f" alt="Runs on Windows and Linux">
</p>

<p align="center">
  <a href="#what-we-found">Results</a> ·
  <a href="#a-look-inside">Screenshots</a> ·
  <a href="#get-it-running">Installation</a> ·
  <a href="docs/USAGE.md">Guide</a> ·
  <a href="reports/poster">Poster</a>
</p>

Most rivers have no gauge. U-CATCH PRO is a desktop application that estimates the daily flow of one of them from
its weather and what we know of its land. It borrows from similar catchments that do have a gauge, runs a physical
model and machine learning side by side, and warns you when the answer should not be trusted.

![Simulation of Villaverde de Arcayos in the application](docs/images/simulation.png)

## What we found

We hid 48 catchments of the Duero and the Ebro, one at a time, and asked seven models for their flow in years that
none of them had seen either. These are the medians of the 48, where 1 is a perfect score:

| Model | KGE | NSE |
|---|:---:|:---:|
| SCS-CN, a physical model with five parameters | **0.51** | 0.43 |
| Hybrid, Random Forest fed with the physical model | 0.49 | **0.50** |
| Neural network | 0.49 | 0.47 |
| Hybrid, XGBoost fed with the physical model | 0.47 | 0.49 |
| Random Forest | 0.46 | **0.50** |
| XGBoost | 0.44 | 0.49 |
| Support vectors (SVR) | 0.42 | 0.35 |
| *EFASv5, an operational European system, for reference* | *0.40* | *0.33* |

**No model wins.** The differences in KGE between the seven are not significant (Friedman test, p = 0.48). Five
parameters get as far as machine learning.

**Dry catchments are the problem.** Where less than 20 % of the rain reaches the river, the hybrid fails in 7 of 17
catchments. In the other 31 it fails once.

**The warning helps, but it misses some.** It catches 4 of those 8 failures. No warning is not a guarantee.

## How it works

```mermaid
flowchart LR
    target["<b>Your catchment</b><br/>weather and 6 descriptors"]
    donors["<b>10 similar catchments</b><br/>with a gauge"]
    physical["<b>Physical model</b><br/>soil, quick flow, baseflow"]
    forest["<b>Random Forest</b><br/>trained on the others"]
    flow(["<b>Daily flow</b>"])
    warning{{"<b>Warning</b><br/>too different? too dry?"}}

    target --> forest
    target --> physical
    donors -- parameters --> physical
    physical -- simulated flow --> forest
    forest --> flow
    physical --> warning
    target --> warning
    warning -.-> flow
```

A catchment is never judged by a model that has seen it. When we hide one, any other on the same river goes with
it, and the settings are chosen without looking at the test years. The rules are in
[ARCHITECTURE.md](docs/ARCHITECTURE.md#4-anti-leakage-rules-ml), with tests that fail if somebody breaks them.

## A look inside

<table>
  <tr>
    <td width="50%"><img src="docs/images/warning.png" alt="Red warning over the simulation of Batea"></td>
    <td width="50%"><img src="docs/images/donors.png" alt="Map of the donor catchments of Villaverde"></td>
  </tr>
  <tr>
    <td><b>It says when not to trust it.</b> Batea is lower and drier than anything the models learned from.</td>
    <td><b>It shows who lends the data.</b> The ten catchments behind an estimate, and how much each one counts.</td>
  </tr>
  <tr>
    <td><img src="docs/images/map.png" alt="Map of the 48 catchments coloured by KGE"></td>
    <td><img src="docs/images/models.png" alt="Boxplots and table comparing the seven models"></td>
  </tr>
  <tr>
    <td><b>Where it works and where it doesn’t.</b> The 48 catchments, coloured by score or by any descriptor.</td>
    <td><b>All the models, side by side.</b> The full comparison, with its quartiles and its failures.</td>
  </tr>
  <tr>
    <td colspan="2"><img src="docs/images/setup.png" alt="Outline and rivers of Villaverde drawn from a DEM"></td>
  </tr>
  <tr>
    <td colspan="2"><b>It draws the catchment for you.</b> Load a DEM, click on the outlet, and the area, elevation and slope reach the simulation.</td>
  </tr>
</table>

## Get it running

You need Python 3.10 or later.

```bash
git clone https://github.com/OierZu/ucatch-pro.git
cd ucatch-pro
python -m venv .venv
source .venv/bin/activate          # on Windows: .venv\Scripts\activate
pip install -e ".[gui,gis]"
ucatch --check                     # says what is missing
ucatch
```

The app opens like this, but to simulate it needs the CAMELS-ES data, a free download of 403 MB.
[DATA.md](docs/DATA.md) explains where to put it. If the map libraries give you trouble on Windows, use conda:
`conda env create -f environment.yml`.

## Find your way around

| Read | To know |
|---|---|
| [Guide](docs/USAGE.md) | How to simulate a catchment, yours or one of ours, and how to repeat the experiments |
| [Data](docs/DATA.md) | Where the data come from, and why these 48 catchments |
| [Architecture](docs/ARCHITECTURE.md) | The layers of the code and the rules between them |
| [Demo](docs/DEMO.md) | Five minutes with the app, step by step |
| [Poster](reports/poster) | The A2 poster and how to print it |
| [Changelog](CHANGELOG.md) | What version 1.0 has, and what we left out |
| [Contributing](CONTRIBUTING.md) | Branches, tests and pull requests |

## Credits

Made by [Oier Zuñiga](https://github.com/OierZu) and [Vicky Rweyemam](https://github.com/VickieSmiley) for Applied
Artificial Intelligence, a subject of the Master's in Computer Engineering at IPCA.

The data are from [CAMELS-ES](https://doi.org/10.5281/zenodo.15040948) (Casado Rodríguez, 2025, CC BY 4.0), which
follows the [Caravan](https://doi.org/10.1038/s41597-023-01975-w) format (Kratzert et al., 2023).
