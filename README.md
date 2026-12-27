# RaceVision

RaceVision is a Python-based racing simulator designed to explore driver behavior, race strategy, and predictive AI.

The project simulates autonomous stock cars racing around an oval track, making decisions based on traffic, vehicle conditions, and surrounding hazards.

## Features

- 12 autonomous race cars with unique driver personalities
- Intelligent overtaking and smooth lane changes
- Fuel consumption, tire wear, and pit stops
- Controlled crashes and wreck avoidance
- Yellow flag cautions
- Live tactical racing advisor
- Race telemetry recorded to CSV
- Headless simulation for generating training data

## Technologies

- Python
- Pygame
- JSON
- CSV

## Installation

Requires Python 3.10+.

Create and activate a virtual environment:

    python3 -m venv .venv
    source .venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

## Running RaceVision

Launch the graphical simulator:

    python main.py

Run 10 simulated races without graphics:

    python main.py --headless --races 10

Run without automatic crashes:

    python main.py --no-auto-crashes

## Controls

| Key | Action |
|-----|--------|
| Space | Pause / Resume |
| 1 / 2 / 4 | Simulation speed |
| N | New race |
| C | Crash selected vehicle |
| Mouse | Select vehicle |
| Esc | Exit |

## Future Development

RaceVision aims to incorporate machine learning and computer vision to identify cars, analyze individual driver tendencies, predict upcoming maneuvers, and recommend racing decisions.

The current racing advisor is rule-based and uses simulator telemetry rather than camera footage.

## Status

Active development.
