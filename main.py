"""
RaceVision V2.7.3
Predictive Pit Merge Edition

Features:
- Real 2026 NASCAR Cup Series driver names and numbers
- Persistent driver personalities
- Intelligent driver decisions
- Smooth lane changes
- Stock car graphics
- Fuel and tire management
- Pit stops
- Controlled automatic crashes
- Manual crash testing
- Temporary stationary wrecks
- Wreck avoidance
- Emergency braking
- Secondary collisions
- Yellow flag cautions
- Tactical racing advisor
- Center-field RaceVision branding
- NASCAR driver leaderboard
- Driver identity in telemetry
- CSV telemetry
- Headless simulation

The tactical observer reads simulator positions,
not camera images.

RaceVisionAI is a separate computer-vision project
and should independently identify cars from video.

Automatic incidents are deliberately controlled
to keep normal race completion rates high.
"""

import argparse
import csv
import json
import math
import random

from dataclasses import dataclass
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

TAU = math.tau

FINISH_ANGLE = 0.5 * math.pi

WIDTH = 1280
HEIGHT = 800
FPS = 60

CX = 480
CY = 390

A = 375
B = 235

LANES = (
    -38.0,
    0.0,
    38.0
)

PIT_OFFSET = -105.0

PIT_ENTRY = 0.35
PIT_EXIT = 2.80

PIT_SYSTEM_V27 = True
MULTI_PIT_V271 = True

# Five separated pit stalls.
# Positions are angular coordinates.
PIT_STALLS = (
    0.88,
    1.19,
    1.50,
    1.81,
    2.12
)

# Begin preparing before fuel becomes critical.
EARLY_PIT_FUEL = 68.0
EARLY_PIT_TIRES = 70.0

# Merge clearance corridor.
MERGE_LOOK_BEHIND = 0.25

# PIT_MERGE_V272
PREDICTIVE_PIT_MERGE_V273 = True

# Extra clearance at the end of a merge.
# Angular distance, not pixels.
MERGE_FINISH_GAP = 0.16

# Check traffic for a short period after
# the merging car enters the racing lane.
MERGE_EXTRA_LOOKAHEAD = 0.65

# Number of positions checked along the merge.
MERGE_PREDICTION_STEPS = 16
# Use realistic gaps plus physical hitbox checks.
PIT_MERGE_MIN_CLEARANCE = 0.12
PIT_MERGE_REACTION_TIME = 0.65
MERGE_LOOK_AHEAD = 0.18


PIT_TRAVEL_SPEED = 0.23

# Stop before the exit merging section.
PIT_MERGE_GATE = PIT_EXIT - 0.35

PIT_MERGE_BEHIND = 0.75
PIT_MERGE_AHEAD = 0.35

PIT_APPROACH_FUEL = 52.0
PIT_APPROACH_TIRES = 55.0


DEFAULT_LAPS = 12

# ============================================================
# PHYSICAL VEHICLE BOUNDARIES
# ============================================================

PHYSICAL_CAR_LENGTH = 34.0
PHYSICAL_CAR_WIDTH = 18.0

# Clearance is added to physical dimensions.
CAR_SAFETY_MARGIN = 2.0

# Oval track edges are at offsets -67 and +67.
TRACK_INNER_WALL = -67.0
TRACK_OUTER_WALL = 67.0

# Space reserved between the vehicle center
# and each track boundary.
WALL_CLEARANCE = 13.0

# Number of binary-search steps when a vehicle
# must stop before another physical hitbox.
COLLISION_SOLVER_STEPS = 14

TRAFFIC_FLOW_V263 = True

# A car moving extremely slowly for this long
# will actively seek an available passing lane.
STUCK_SPEED_THRESHOLD = 0.045
STUCK_TIME_THRESHOLD = 1.5

# Follow-distance parameters.
FOLLOW_DESIRED_GAP = 0.13
FOLLOW_RESPONSE = 1.7

# Avoid changing lanes into nearby traffic.
RECOVERY_AHEAD = 0.19
RECOVERY_BEHIND = 0.15

# ============================================================
# STARTING COUNTDOWN
# ============================================================

START_COUNTDOWN_SECONDS = 3.0


# NASCAR-style race start
FORMATION_SPEED = 0.20

# Grid begins behind start/finish.
GRID_LEADER_GAP = 0.28
GRID_ROW_SPACING = 0.23

# Pace car ahead of first row.
PACE_CAR_GAP = 0.19
PACE_TRACK_OFFSET = -18.0

# Pace car enters pits before green.
PACE_ENTRY_BEFORE_LINE = 0.44
PACE_GONE_BEFORE_LINE = 0.12

# One formation lap before racing.
GREEN_FLAG_PROGRESS = FINISH_ANGLE + TAU



# ============================================================
# CRASH SETTINGS
# ============================================================

WRECK_SECONDS = 4.0

WARNING_DISTANCE = 1.0

COLLISION_PIXELS = 12.0

CAUTION_SECONDS = 4.0


# ============================================================
# NASCAR 2026 DRIVER DATABASE
# ============================================================

NASCAR_DRIVERS = {

    5: {
        "name": "Kyle Larson",
        "team": "Hendrick Motorsports",
        "manufacturer": "Chevrolet",
        "color": (54, 146, 239)
    },

    9: {
        "name": "Chase Elliott",
        "team": "Hendrick Motorsports",
        "manufacturer": "Chevrolet",
        "color": (35, 105, 220)
    },

    11: {
        "name": "Denny Hamlin",
        "team": "Joe Gibbs Racing",
        "manufacturer": "Toyota",
        "color": (245, 84, 75)
    },

    12: {
        "name": "Ryan Blaney",
        "team": "Team Penske",
        "manufacturer": "Ford",
        "color": (241, 191, 58)
    },

    23: {
        "name": "Bubba Wallace",
        "team": "23XI Racing",
        "manufacturer": "Toyota",
        "color": (111, 210, 225)
    },

    20: {
        "name": "Christopher Bell",
        "team": "Joe Gibbs Racing",
        "manufacturer": "Toyota",
        "color": (234, 199, 64)
    },

    22: {
        "name": "Joey Logano",
        "team": "Team Penske",
        "manufacturer": "Ford",
        "color": (239, 203, 76)
    },

    24: {
        "name": "William Byron",
        "team": "Hendrick Motorsports",
        "manufacturer": "Chevrolet",
        "color": (244, 121, 57)
    },

    45: {
        "name": "Tyler Reddick",
        "team": "23XI Racing",
        "manufacturer": "Toyota",
        "color": (214, 100, 172)
    },

    42: {
        "name": "John Hunter Nemechek",
        "team": "Legacy Motor Club",
        "manufacturer": "Toyota",
        "color": (107, 207, 117)
    },

    48: {
        "name": "Alex Bowman",
        "team": "Hendrick Motorsports",
        "manufacturer": "Chevrolet",
        "color": (161, 113, 235)
    },

    2: {
        "name": "Austin Cindric",
        "team": "Team Penske",
        "manufacturer": "Ford",
        "color": (235, 88, 95)
    }
}


NUMBERS = tuple(NASCAR_DRIVERS.keys())


# ============================================================
# NASCAR HELPER FUNCTIONS
# ============================================================

def get_driver(number):

    return NASCAR_DRIVERS.get(
        number,
        {
            "name": "Unknown Driver",
            "team": "Unknown Team",
            "manufacturer": "Unknown",
            "color": (180, 180, 180)
        }
    )


def get_driver_name(number):

    return get_driver(number)["name"]


def get_driver_team(number):

    return get_driver(number)["team"]


def get_driver_manufacturer(number):

    return get_driver(number)["manufacturer"]


# ============================================================
# COLORS
# ============================================================

BG = (12, 19, 26)

TRACK = (55, 63, 71)

GRASS = (20, 68, 51)

WHITE = (231, 238, 243)

YELLOW = (250, 207, 82)

MUTED = (154, 172, 182)

RED = (250, 94, 94)

PANEL = (22, 31, 41)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def clamp(x, lo, hi):

    return max(lo, min(hi, x))


def ease(x):

    x = clamp(x, 0.0, 1.0)

    return x * x * (3 - 2 * x)


def pos(theta, offset=0.0):

    return (
        CX + (A + offset) * math.cos(theta),
        CY - (B + offset) * math.sin(theta)
    )


def curve(
    offset,
    start=0.0,
    end=TAU,
    count=200
):

    return [
        pos(
            start + (end - start) * i / count,
            offset
        )
        for i in range(count + 1)
    ]


def front_gap(a, b):

    return (
        b.theta - a.theta
    ) % TAU


def signed_gap(a, b):

    return (
        b.theta
        - a.theta
        + math.pi
    ) % TAU - math.pi


# ============================================================
# PERSISTENT DRIVER PROFILES
# ============================================================

def load_profiles():

    path = Path("data/drivers.json")

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    saved = {}

    if path.exists():

        try:

            loaded = json.loads(
                path.read_text(encoding="utf-8")
            )

            if isinstance(loaded, dict):
                saved = loaded

        except (json.JSONDecodeError, OSError):

            saved = {}

    styles = (
        "aggressive",
        "defensive",
        "balanced",
        "cautious"
    )

    required = (
        "style",
        "skill",
        "aggression",
        "inside_bias"
    )

    updated = {}

    for i, number in enumerate(NUMBERS):

        key = str(number)

        existing = saved.get(key, {})

        if (
            isinstance(existing, dict)
            and all(
                field in existing
                for field in required
            )
        ):

            profile = {
                field: existing[field]
                for field in required
            }

        else:

            profile = {

                "style": styles[i % 4],

                "skill": round(
                    0.90 + (i * 7 % 17) / 100,
                    2
                ),

                "aggression": round(
                    0.35 + (i * 11 % 55) / 100,
                    2
                ),

                "inside_bias": round(
                    0.30 + (i * 13 % 60) / 100,
                    2
                )
            }

        # Store identity for easier inspection.
        # Driving behavior remains simulated.

        profile["name"] = get_driver_name(number)
        profile["team"] = get_driver_team(number)

        updated[key] = profile

    path.write_text(
        json.dumps(updated, indent=2) + "\n",
        encoding="utf-8"
    )

    return updated


# ============================================================
# CAR CLASS
# ============================================================

@dataclass
class Car:

    number: int
    color: tuple

    progress: float
    lane: int

    style: str
    skill: float
    aggression: float
    inside_bias: float

    fuel: float

    tires: float = 100.0
    speed: float = 0.0

    offset: float = 0.0

    lane_from: float = 0.0
    lane_to: float = 0.0

    lane_t: float = 1.0
    lane_duration: float = 1.0

    lateral_speed: float = 0.0

    action: str = "GRID"

    pit_state: str = "track"
    pit_timer: float = 0.0
    pit_stops: int = 0

    pit_box: float = 1.3
    pit_origin: float = -38.0

    cooldown: float = 0.0
    decision_timer: float = 0.0

    retired: bool = False
    finished: bool = False

    finish_position: int = 0

    wreck_visible: bool = False
    wreck_clear_time: float = 0.0

    crashed_at: float = -1.0
    crash_reason: str = ""

    # --------------------------------------------------------
    # NASCAR IDENTITY
    # --------------------------------------------------------

    @property
    def name(self):

        return get_driver_name(self.number)

    @property
    def team(self):

        return get_driver_team(self.number)

    @property
    def manufacturer(self):

        return get_driver_manufacturer(
            self.number
        )

    # --------------------------------------------------------
    # TRACK POSITION
    # --------------------------------------------------------

    @property
    def theta(self):

        return self.progress % TAU

    @property
    def laps(self):

        return max(
            0,
            int(
                (self.progress - GREEN_FLAG_PROGRESS + 1e-8)
                / TAU
            )
        )

    # --------------------------------------------------------
    # LANE CHANGE STATUS
    # --------------------------------------------------------

    def changing(self):

        return self.lane_t < 1.0

    # --------------------------------------------------------
    # PHYSICAL OFFSET
    # --------------------------------------------------------

    def visual_offset(self):

        if self.retired:
            return self.offset

        t = self.theta

        if self.pit_state == "entry":

            blend = ease(
                (t - PIT_ENTRY) / 0.34
            )

            return (
                self.pit_origin
                + (
                    PIT_OFFSET - self.pit_origin
                ) * blend
            )

        if self.pit_state == "service":

            return PIT_OFFSET

        if self.pit_state == "exit":

            if not getattr(
                self,
                "merge_approved",
                False
            ):
                return PIT_OFFSET

            blend = ease(
                (t - PIT_MERGE_GATE)
                / (PIT_EXIT - PIT_MERGE_GATE)
            )

            return (
                PIT_OFFSET
                + (LANES[0] - PIT_OFFSET) * blend
            )

        return self.offset

    # --------------------------------------------------------
    # SCREEN POSITION
    # --------------------------------------------------------

    def xy(self):

        return pos(
            self.theta,
            self.visual_offset()
        )

    # --------------------------------------------------------
    # BEGIN LANE CHANGE
    # --------------------------------------------------------

    def change_lane(
        self,
        lane,
        emergency=False
    ):

        if not 0 <= lane < len(LANES):
            return False

        if lane == self.lane:
            return False

        if self.changing():
            return False

        self.lane_from = self.offset

        self.lane_to = LANES[lane]

        self.lane_t = 0.0

        if emergency:

            self.lane_duration = 0.85

        else:

            self.lane_duration = clamp(
                1.7 - 0.65 * self.aggression,
                0.9,
                1.6
            )

        self.lane = lane

        self.cooldown = (
            self.lane_duration
            + (
                0.4 if emergency else 1.3
            )
        )

        return True

    # --------------------------------------------------------
    # UPDATE STEERING
    # --------------------------------------------------------

    def steer(self, dt):

        if not self.changing():

            self.lateral_speed = 0.0
            return

        before = self.offset

        self.lane_t = min(
            1.0,
            self.lane_t
            + dt / self.lane_duration
        )

        self.offset = (
            self.lane_from
            + (
                self.lane_to - self.lane_from
            ) * ease(self.lane_t)
        )

        self.lateral_speed = (
            self.offset - before
        ) / dt


# ============================================================
# RACE SIMULATOR
# ============================================================

class RaceSimulator:

    def __init__(
        self,
        laps=DEFAULT_LAPS,
        record=True,
        auto_incidents=True
    ):

        self.lap_limit = laps

        self.record = record

        self.auto_incidents = auto_incidents

        ids = [
            int(path.stem[5:])

            for path in Path("data/raw").glob(
                "race_*.csv"
            )

            if path.stem[5:].isdigit()
        ]

        self.race_number = max(
            ids,
            default=0
        )

        self.driver_profiles = load_profiles()

        self.telemetry_file = None
        self.telemetry_writer = None

        self.selected = 24

        self.start_new_race()

    # --------------------------------------------------------
    # EVENT LOG
    # --------------------------------------------------------

    def log(self, message):

        self.events.insert(
            0,
            f"{self.time:05.1f}s {message}"
        )

        self.events = self.events[:7]

    # --------------------------------------------------------
    # CLOSE TELEMETRY
    # --------------------------------------------------------

    def close(self):

        if self.telemetry_file:

            self.telemetry_file.close()

        self.telemetry_file = None
        self.telemetry_writer = None

    # --------------------------------------------------------
    # START NEW RACE
    # --------------------------------------------------------

    def start_new_race(self):

        self.close()

        self.race_number += 1

        self.time = 0.0
        self.record_timer = 0.0

        self.current_step_dt = 0.02

        self.caution_timer = 0.0
        self.transition = 0.0

        self.complete = False

        self.events = []
        self.results = []
        self.cars = []

        self.phase = "GRID"

        # Only one active pit-road reservation.
        # This prevents overlapping pit stalls
        # while we develop multi-car pit physics.

        self.pit_owner = None

        # Each stall can be reserved independently.
        self.pit_stalls = {
            index: None
            for index in range(len(PIT_STALLS))
        }

        self.countdown_remaining = (
            START_COUNTDOWN_SECONDS
        )

        # Fixed order during the formation lap.
        self.grid_order = list(NUMBERS)

        # Unnumbered pace car, separate from sim.cars.
        self.pace_state = "LEADING"

        self.pace_progress = (
            FINISH_ANGLE
            - GRID_LEADER_GAP
            + PACE_CAR_GAP
        )

        self.pace_offset = PACE_TRACK_OFFSET

        self.green_flag_time = None

        # ====================================================
        # CONTROLLED AUTOMATIC CRASHES
        # ====================================================

        self.auto_crashes = 0

        if self.auto_incidents:

            self.auto_budget = random.choice(
                (1, 1, 1, 2)
            )

        else:

            self.auto_budget = 0

        self.incident_laps = []

        if self.auto_budget:

            self.incident_laps.append(
                min(
                    2.5,
                    max(
                        0.3,
                        self.lap_limit * 0.38
                    )
                )
            )

        if self.auto_budget == 2:

            self.incident_laps.append(
                min(
                    7.2,
                    max(
                        0.7,
                        self.lap_limit * 0.77
                    )
                )
            )

        self.incident_index = 0

        # ====================================================
        # CREATE NASCAR VEHICLES
        # ====================================================

        for i, number in enumerate(NUMBERS):

            profile = self.driver_profiles[
                str(number)
            ]

            driver = get_driver(number)

            # Double-file starting grid.
            # Two vehicles per row.
            # Third lane remains available for racing.

            lane = i % 2
            row = i // 2

            starting_progress = (
                FINISH_ANGLE
                - GRID_LEADER_GAP
                - row * GRID_ROW_SPACING
            )

            car = Car(

                number=number,

                color=driver["color"],

                progress=starting_progress,

                lane=lane,

                style=profile["style"],

                skill=profile["skill"],

                aggression=profile["aggression"],

                inside_bias=profile["inside_bias"],

                fuel=random.uniform(
                    72,
                    92
                )
            )

            car.offset = LANES[lane]

            car.lane_from = LANES[lane]
            car.lane_to = LANES[lane]

            car.pit_box = 1.10 + 0.06 * i

            car.stuck_timer = 0.0

            car.pit_slot = None
            car.pit_pending = False

            self.cars.append(car)

        # ====================================================
        # CREATE TELEMETRY
        # ====================================================

        if self.record:

            folder = Path("data/raw")

            folder.mkdir(
                parents=True,
                exist_ok=True
            )

            filename = folder / (
                f"race_{self.race_number:03d}.csv"
            )

            self.telemetry_file = filename.open(
                "w",
                newline="",
                encoding="utf-8"
            )

            self.telemetry_writer = csv.writer(
                self.telemetry_file
            )

            # Existing telemetry columns remain
            # in their original positions.
            #
            # Driver name is appended at the end.

            self.telemetry_writer.writerow([
                "race",
                "time",
                "car",
                "lap",
                "theta",
                "x",
                "y",
                "lane",
                "offset",
                "lateral_speed",
                "speed",
                "fuel",
                "tires",
                "pit_state",
                "action",
                "retired",
                "wreck_visible",
                "crash_reason",
                "incident_source",
                "driver_name"
            ])

        self.log(
            f"RACE {self.race_number} GRID READY"
        )

        self.log(
            "DRIVERS PREPARE FOR FORMATION"
        )



    # ========================================================
    # NASCAR STARTING COUNTDOWN
    # ========================================================

    def update_countdown(self, dt):

        if self.phase != "GRID":
            return

        self.countdown_remaining = max(
            0.0,
            self.countdown_remaining - dt
        )

        # Cars and pace car remain stationary.
        for car in self.cars:

            car.speed = 0.0
            car.lateral_speed = 0.0
            car.action = "STARTING GRID"

        if self.countdown_remaining <= 0.0:

            self.phase = "FORMATION"

            self.log("ROLL OUT - FORMATION LAP")

            self.log("PACE CAR LEADS THE FIELD")

    # ========================================================
    # FORMATION LAP CONTROLLER
    # ========================================================

    def update_formation(self, dt):

        if self.phase != "FORMATION":
            return

        # --------------------------------------------
        # HOLD THE STARTING GRID
        # --------------------------------------------

        for car in self.cars:

            car.speed = FORMATION_SPEED

            car.progress += FORMATION_SPEED * dt

            car.lateral_speed = 0.0

            car.action = "FORMATION LAP"

            # No racing decisions, incidents,
            # pit stops, or lane changes.

        # --------------------------------------------
        # MOVE PACE CAR
        # --------------------------------------------

        if self.pace_state != "GONE":

            self.pace_progress += FORMATION_SPEED * dt

        entry_progress = (
            GREEN_FLAG_PROGRESS
            - PACE_ENTRY_BEFORE_LINE
        )

        gone_progress = (
            GREEN_FLAG_PROGRESS
            - PACE_GONE_BEFORE_LINE
        )

        # --------------------------------------------
        # PACE CAR PIT ENTRY
        # --------------------------------------------

        if (
            self.pace_state == "LEADING"
            and self.pace_progress >= entry_progress
        ):

            self.pace_state = "PITTING"

            self.log("PACE CAR ENTERS PIT ROAD")

        if self.pace_state == "PITTING":

            blend = ease(
                (
                    self.pace_progress - entry_progress
                ) / (
                    gone_progress - entry_progress
                )
            )

            self.pace_offset = (
                PACE_TRACK_OFFSET
                + (
                    PIT_OFFSET - PACE_TRACK_OFFSET
                ) * blend
            )

            if self.pace_progress >= gone_progress:

                self.pace_state = "GONE"

                self.log("PACE CAR OFF TRACK")

        # --------------------------------------------
        # GREEN FLAG
        # --------------------------------------------

        leader_progress = max(
            car.progress for car in self.cars
        )

        if leader_progress >= GREEN_FLAG_PROGRESS:

            self.phase = "GREEN"

            self.pace_state = "GONE"

            self.green_flag_time = self.time

            self.log("GREEN FLAG - RACING BEGINS")

            for car in self.cars:

                car.action = "GREEN FLAG"

                car.decision_timer = 0.25

                car.cooldown = 0.5

                car.speed = FORMATION_SPEED

    # ========================================================
    # PACE CAR POSITION
    # ========================================================

    def pace_car_xy(self):

        return pos(
            self.pace_progress % TAU,
            self.pace_offset
        )

    # ========================================================
    # ACTIVE WRECKS
    # ========================================================

    def wrecks(self):

        return [
            car
            for car in self.cars
            if car.retired and car.wreck_visible
        ]

    # ========================================================
    # CHECK LANE SAFETY
    # ========================================================

    def lane_clear(
        self,
        car,
        lane,
        ahead=0.22,
        behind=0.16
    ):

        if not 0 <= lane < len(LANES):
            return False

        # Protect a pit merge already underway.
        # Do not initiate a lane change into the
        # inside lane near the merge corridor.

        if lane == 0:

            for merging in self.cars:

                if merging is car:
                    continue

                if merging.pit_state != "exit":
                    continue

                if not getattr(
                    merging,
                    "merge_approved",
                    False
                ):
                    continue

                separation = abs(
                    (
                        car.progress
                        - merging.progress
                        + math.pi
                    ) % TAU - math.pi
                )

                if separation < 0.65:
                    return False

        target = LANES[lane]

        for other in self.cars:

            if other is car:
                continue

            if other.finished:
                continue

            if (
                other.retired
                and not other.wreck_visible
            ):
                continue

            if (
                not other.retired
                and other.pit_state != "track"
            ):
                continue

            physically_near = (
                abs(
                    other.visual_offset() - target
                ) < 23
            )

            moving_into_lane = (
                not other.retired
                and other.changing()
                and abs(
                    other.lane_to - target
                ) < 2
            )

            if physically_near or moving_into_lane:

                gap = signed_gap(
                    car,
                    other
                )

                if -behind < gap < ahead:

                    return False

        return True

    # ========================================================
    # FIND NEAREST CAR AHEAD
    # ========================================================

    def ahead(self, car):

        choices = []

        for other in self.cars:

            if other is car:
                continue

            if other.retired or other.finished:
                continue

            if other.pit_state != "track":
                continue

            if (
                abs(
                    other.visual_offset()
                    - car.visual_offset()
                ) >= 23
            ):
                continue

            gap = front_gap(
                car,
                other
            )

            if 0.001 < gap < 0.45:

                choices.append(
                    (gap, other)
                )

        if choices:

            return min(
                choices,
                key=lambda pair: pair[0]
            )

        return float("inf"), None

    # ========================================================
    # WRECK DETECTION
    # ========================================================

    def hazard(
        self,
        car,
        radius=WARNING_DISTANCE,
        path_only=True
    ):

        candidates = []

        for wreck in self.wrecks():

            if wreck is car:
                continue

            gap = front_gap(
                car,
                wreck
            )

            if not 0 < gap < radius:
                continue

            if path_only:

                distance = min(

                    abs(
                        wreck.offset - car.offset
                    ),

                    abs(
                        wreck.offset
                        - LANES[car.lane]
                    )
                )

                if distance > 28:
                    continue

            candidates.append(
                (gap, wreck)
            )

        if candidates:

            return min(
                candidates,
                key=lambda pair: pair[0]
            )

        return float("inf"), None

    # ========================================================
    # CRASH SYSTEM
    # ========================================================

    def crash(
        self,
        car,
        reason,
        other=None,
        automatic=False
    ):

        for victim in (car, other):

            if victim is None:
                continue

            if victim.retired or victim.finished:
                continue

            if automatic:

                if self.auto_crashes >= 2:
                    break

                self.auto_crashes += 1

            victim.offset = (
                victim.visual_offset()
            )

            victim.retired = True
            victim.wreck_visible = True

            self.release_pit_stall(victim)

            victim.crashed_at = self.time

            victim.wreck_clear_time = (
                self.time + WRECK_SECONDS
            )

            victim.speed = 0.0
            victim.lateral_speed = 0.0

            victim.lane_t = 1.0

            victim.action = "CRASH / DNF"

            victim.crash_reason = reason

            self.log(
                f"CRASH #{victim.number} "
                f"{victim.name}: {reason}"
            )

            self.caution_timer = max(
                self.caution_timer,
                CAUTION_SECONDS
            )

    # ========================================================
    # SCHEDULE AUTOMATIC INCIDENTS
    # ========================================================

    def spawn_auto_incident(self):

        if (
            self.incident_index
            >= len(self.incident_laps)
        ):
            return

        if self.auto_crashes >= 2:
            return

        leader = (
            max(
                (
                    car.progress
                    for car in self.cars
                    if not car.retired
                ),
                default=GREEN_FLAG_PROGRESS
            ) - GREEN_FLAG_PROGRESS
        ) / TAU

        threshold = self.incident_laps[
            self.incident_index
        ]

        if leader < threshold:
            return

        if self.wrecks():
            return

        candidates = [
            car
            for car in self.cars
            if (
                not car.retired
                and not car.finished
                and car.pit_state == "track"
            )
        ]

        if not candidates:
            return

        candidates.sort(
            key=lambda car: car.progress,
            reverse=True
        )

        pool_size = max(
            2,
            len(candidates) // 2
        )

        chosen = random.choice(
            candidates[:pool_size]
        )

        self.crash(
            chosen,
            "SCHEDULED DRIVER SPIN",
            automatic=True
        )

        self.incident_index += 1

    # ========================================================
    # WRECK CLEANUP
    # ========================================================

    def clear_wrecks(self):

        for wreck in self.wrecks():

            if self.time >= wreck.wreck_clear_time:

                wreck.wreck_visible = False

                self.log(
                    f"#{wreck.number} CLEARED"
                )

    # ========================================================
    # WRECK AVOIDANCE
    # ========================================================

    def avoid_wreck(self, car):

        gap, wreck = self.hazard(car)

        if wreck is None:

            return float("inf")

        # ====================================================
        # SEARCH FOR ESCAPE LANE
        # ====================================================

        if (
            not car.changing()
            and gap < 0.82
        ):

            candidates = []

            for lane in (
                car.lane - 1,
                car.lane + 1
            ):

                if not 0 <= lane < len(LANES):
                    continue

                clear = self.lane_clear(
                    car,
                    lane,
                    ahead=0.24,
                    behind=0.20
                )

                separated = (
                    abs(
                        LANES[lane] - wreck.offset
                    ) > 29
                )

                if clear and separated:

                    candidates.append(lane)

            if candidates:

                best = max(
                    candidates,
                    key=lambda lane: abs(
                        LANES[lane] - wreck.offset
                    )
                )

                changed = car.change_lane(
                    best,
                    emergency=True
                )

                if changed:

                    car.action = (
                        f"AVOID WRECK #{wreck.number}"
                    )

                    self.log(
                        f"#{car.number} "
                        f"EVADES #{wreck.number}"
                    )

        # ====================================================
        # EMERGENCY BRAKING
        # ====================================================

        blocked = (

            abs(
                wreck.offset - car.offset
            ) < 28

            or (

                car.changing()

                and abs(
                    wreck.offset - car.lane_to
                ) < 28

            )
        )

        if blocked:

            return clamp(
                0.48 * (gap - 0.075),
                0.0,
                0.20
            )

        return float("inf")

    # ========================================================
    # DRIVER DECISION ENGINE
    # ========================================================

    def choose_action(self, car):

        if self.caution_timer > 0:
            return

        if car.changing():
            return

        if car.cooldown > 0:
            return

        _, wreck = self.hazard(car)

        if wreck is not None:
            return

        gap, lead = self.ahead(car)

        # ====================================================
        # OPEN TRACK
        # ====================================================

        if lead is None or gap > 0.27:

            car.action = "CRUISE"

            if car.lane > 0:

                inside = car.lane - 1

                if (
                    self.lane_clear(car, inside)
                    and random.random() < 0.12
                ):

                    if car.change_lane(inside):

                        car.action = "RETURN INSIDE"

            return

        # ====================================================
        # FOLLOWING TRAFFIC
        # ====================================================

        car.action = "FOLLOW"

        advantage = (
            0.32 * car.skill
            - lead.speed
        )

        willingness = clamp(

            0.20

            + car.aggression * 0.40

            + advantage * 2.0

            + (car.tires - 50) * 0.002,

            0.05,

            0.85
        )

        if car.fuel < 18 or car.tires < 35:

            willingness *= 0.35

        if random.random() > willingness:
            return

        # ====================================================
        # FIND AVAILABLE PASSING LANES
        # ====================================================

        choices = [
            lane

            for lane in (
                car.lane - 1,
                car.lane + 1
            )

            if self.lane_clear(
                car,
                lane
            )
        ]

        if not choices:
            return

        if len(choices) == 1:

            target = choices[0]

        else:

            if random.random() < car.inside_bias:

                target = min(choices)

            else:

                target = max(choices)

        previous = car.lane

        if car.change_lane(target):

            car.action = (
                "INSIDE PASS"
                if target < previous
                else "OUTSIDE PASS"
            )


    # ========================================================
    # TRAFFIC RECOVERY / PASSING
    # ========================================================

    def recover_traffic(self, car, dt):

        """
        If a car remains slow behind traffic,
        seek another lane.

        Never force a lane change through another
        vehicle. Existing collision detection
        still checks the maneuver.
        """

        if (
            car.retired
            or car.finished
            or car.pit_state != "track"
        ):
            car.stuck_timer = 0.0
            return

        if self.phase != "GREEN":
            car.stuck_timer = 0.0
            return

        gap, lead = self.ahead(car)

        blocked_by_traffic = (
            lead is not None
            and gap < 0.28
            and car.speed < STUCK_SPEED_THRESHOLD
        )

        if blocked_by_traffic:

            car.stuck_timer += dt

        else:

            car.stuck_timer = max(
                0.0,
                car.stuck_timer - dt * 2.0
            )

        if car.stuck_timer < STUCK_TIME_THRESHOLD:
            return

        if car.changing() or car.cooldown > 0:
            return

        candidates = []

        for target_lane in (
            car.lane - 1,
            car.lane + 1
        ):

            if not 0 <= target_lane < len(LANES):
                continue

            if not self.lane_clear(
                car,
                target_lane,
                ahead=RECOVERY_AHEAD,
                behind=RECOVERY_BEHIND
            ):
                continue

            # Give priority to the lane with
            # the largest available forward gap.

            nearest_gap = float("inf")

            for other in self.cars:

                if other is car:
                    continue

                if other.retired or other.finished:
                    continue

                if other.pit_state != "track":
                    continue

                if abs(
                    other.visual_offset()
                    - LANES[target_lane]
                ) > 25:
                    continue

                difference = front_gap(
                    car,
                    other
                )

                if 0.001 < difference < nearest_gap:
                    nearest_gap = difference

            candidates.append(
                (nearest_gap, target_lane)
            )

        if not candidates:

            car.action = "WAITING FOR PASSING GAP"
            return

        candidates.sort(reverse=True)

        target_lane = candidates[0][1]

        if car.change_lane(target_lane):

            car.action = "TRAFFIC RECOVERY PASS"

            car.stuck_timer = 0.0

            self.log(
                f"#{car.number} SEEKS OPEN LANE"
            )

    # ========================================================
    # PIT OPERATIONS
    # ========================================================


    def update_pit(self, car, dt):

        if car.pit_state == "service":

            car.speed = 0.0
            car.action = "PIT SERVICE"

            car.pit_timer -= dt

            if car.pit_timer <= 0:

                car.fuel = 100.0
                car.tires = 100.0

                car.pit_stops += 1

                car.pit_state = "exit"
                car.pit_timer = 0.0

                car.merge_approved = False

                self.log(
                    f"#{car.number} SERVICE COMPLETE"
                )

            return

        if car.pit_state == "entry":

            car.action = "PIT ENTRY"
            car.speed = PIT_TRAVEL_SPEED

            base = math.floor(
                car.progress / TAU
            ) * TAU

            destination = base + car.pit_box

            car.progress = min(
                destination,
                car.progress + car.speed * dt
            )

            if car.progress >= destination - 1e-8:

                car.progress = destination
                car.pit_state = "service"

                car.pit_timer = random.uniform(
                    3.0,
                    5.0
                )

                car.speed = 0.0
                car.action = "PIT SERVICE"

                self.log(
                    f"#{car.number} PIT SERVICE"
                )

            return

        if car.pit_state == "exit":

            base = math.floor(
                car.progress / TAU
            ) * TAU

            gate = base + PIT_MERGE_GATE

            car.speed = PIT_TRAVEL_SPEED

            if not getattr(
                car,
                "merge_approved",
                False
            ):

                if car.progress < gate:

                    car.progress = min(
                        gate,
                        car.progress + car.speed * dt
                    )

                    car.action = "PIT EXIT"
                    return

                car.progress = gate

                if not self.pit_merge_clear(car):

                    car.speed = 0.0
                    car.action = "WAITING TO REJOIN"

                    return

                car.merge_approved = True

                self.log(
                    f"#{car.number} MERGE APPROVED"
                )

            car.action = "PIT MERGING"

            car.progress = min(
                base + PIT_EXIT,
                car.progress + car.speed * dt
            )

            if car.progress >= base + PIT_EXIT - 1e-8:

                car.pit_state = "track"

                car.lane = 0
                car.offset = LANES[0]

                car.lane_from = LANES[0]
                car.lane_to = LANES[0]
                car.lane_t = 1.0

                car.lateral_speed = 0.0
                car.cooldown = 1.5

                car.merge_approved = False

                self.release_pit_stall(car)

                self.log(
                    f"#{car.number} REJOINS TRACK"
                )

    # ========================================================
    # UPDATE INDIVIDUAL CAR
    # ========================================================




    def pit_merge_clear(self, car):

        """
        Predict traffic during the complete pit merge.

        A pit-exit car may join only if its expected
        trajectory remains clear of cars already
        racing in the inside lane.

        This is an approximation based on currently
        observed positions and speeds. The normal
        physical collision solver still operates
        during the actual movement.
        """

        # ====================================================
        # ONLY ONE CAR MAY BE ACTIVELY MERGING
        # ====================================================

        for other in self.cars:

            if other is car:
                continue

            if other.finished:
                continue

            if other.retired:
                continue

            if (
                other.pit_state == "exit"
                and getattr(
                    other,
                    "merge_approved",
                    False
                )
            ):
                return False

        # ====================================================
        # PREDICT THE MERGING CAR'S TRAJECTORY
        # ====================================================

        base = math.floor(
            car.progress / TAU
        ) * TAU

        start_progress = base + PIT_MERGE_GATE
        end_progress = base + PIT_EXIT

        merge_distance = (
            end_progress - start_progress
        )

        merge_speed = max(
            PIT_TRAVEL_SPEED,
            0.01
        )

        merge_duration = (
            merge_distance / merge_speed
        )

        # ====================================================
        # CHECK CURRENT AND FUTURE POSITIONS
        # ====================================================

        for step in range(
            MERGE_PREDICTION_STEPS + 1
        ):

            fraction = (
                step / MERGE_PREDICTION_STEPS
            )

            future_time = (
                fraction * merge_duration
            )

            # Where the pit-exit car will be.
            merge_progress = (
                start_progress
                + merge_distance * fraction
            )

            merge_offset = (
                PIT_OFFSET
                + (
                    LANES[0] - PIT_OFFSET
                ) * ease(fraction)
            )

            merge_x, merge_y = pos(
                merge_progress % TAU,
                merge_offset
            )

            merge_corners = self.vehicle_corners(
                car,
                merge_progress,
                merge_offset
            )

            for other in self.cars:

                if other is car:
                    continue

                if other.finished:
                    continue

                if (
                    other.retired
                    and not other.wreck_visible
                ):
                    continue

                if other.pit_state != "track":
                    continue

                # Predict the other car's position
                # using its current forward speed.

                other_progress = (
                    other.progress
                    + other.speed * future_time
                )

                # If another car is already moving
                # toward the inside lane, include
                # that possible conflict.

                other_offset = (
                    other.visual_offset()
                )

                if (
                    other.changing()
                    and other.lane_to
                    < other_offset
                ):

                    other_offset = min(
                        other_offset,
                        other.lane_to
                    )

                other_x, other_y = pos(
                    other_progress % TAU,
                    other_offset
                )

                distance = math.hypot(
                    merge_x - other_x,
                    merge_y - other_y
                )

                # Skip distant traffic.
                if distance > 85:
                    continue

                other_corners = (
                    self.vehicle_corners(
                        other,
                        other_progress,
                        other_offset
                    )
                )

                if self.rectangles_overlap(
                    merge_corners,
                    other_corners
                ):

                    return False

                # As the car approaches the racing
                # lane, require a meaningful gap
                # beyond mere non-overlap.

                if merge_offset > -65:

                    angular_gap = abs(
                        (
                            other_progress
                            - merge_progress
                            + math.pi
                        ) % TAU - math.pi
                    )

                    if (
                        other_offset < -15
                        and angular_gap
                        < MERGE_FINISH_GAP
                    ):

                        return False

        # ====================================================
        # CHECK THE PERIOD IMMEDIATELY AFTER MERGING
        # ====================================================

        for other in self.cars:

            if other is car:
                continue

            if other.finished or other.retired:
                continue

            if other.pit_state != "track":
                continue

            if (
                other.visual_offset() >= -15
                and not (
                    other.changing()
                    and other.lane_to <= LANES[0]
                )
            ):
                continue

            future_time = (
                merge_duration
                + MERGE_EXTRA_LOOKAHEAD
            )

            other_future = (
                other.progress
                + other.speed * future_time
            )

            # Approximate the newly merged car
            # accelerating along the inside lane.

            car_future = (
                end_progress
                + PIT_TRAVEL_SPEED
                * MERGE_EXTRA_LOOKAHEAD
            )

            angular_gap = abs(
                (
                    other_future
                    - car_future
                    + math.pi
                ) % TAU - math.pi
            )

            if angular_gap < MERGE_FINISH_GAP:

                return False

        return True


    def prepare_for_pit(self, car):

        if car.pit_state != "track":
            return

        if car.retired or car.finished:
            return

        if car.lane == 0:
            return

        if car.changing() or car.cooldown > 0:
            return

        finish = (
            GREEN_FLAG_PROGRESS
            + self.lap_limit * TAU
        )

        remaining = max(
            0.0,
            finish - car.progress
        )

        # Avoid preparing to pit when the
        # remaining fuel and tires are enough
        # to complete the race.

        fuel_needed = 2.9 * remaining + 4.0
        tires_needed = 2.0 * remaining + 4.0

        approaching = (
            (
                car.fuel < PIT_APPROACH_FUEL
                and car.fuel < fuel_needed
            )
            or (
                car.tires < PIT_APPROACH_TIRES
                and car.tires < tires_needed
            )
        )

        if not approaching:
            return

        target = car.lane - 1

        if self.lane_clear(
            car,
            target,
            ahead=0.24,
            behind=0.20
        ):

            if car.change_lane(target):

                car.action = "PREPARING TO PIT"



    # ========================================================
    # PIT STALL MANAGEMENT
    # ========================================================

    def available_pit_stall(self):

        # Prefer the furthest stall first.
        # Subsequent cars can stop behind it.

        for index in reversed(range(len(PIT_STALLS))):

            if self.pit_stalls[index] is None:
                return index

        return None

    def release_pit_stall(self, car):

        slot = car.pit_slot

        if slot is not None:

            if self.pit_stalls.get(slot) == car.number:
                self.pit_stalls[slot] = None

        car.pit_slot = None

    def pit_needed(self, car):

        finish = (
            GREEN_FLAG_PROGRESS
            + self.lap_limit * TAU
        )

        remaining = max(
            0.0,
            finish - car.progress
        )

        fuel_needed = (
            2.9 * remaining + 6.0
        )

        tires_needed = (
            2.0 * remaining + 5.0
        )

        # A short race shouldn't require
        # unnecessary stops.

        requires_fuel = (
            car.fuel < fuel_needed
            and car.fuel < EARLY_PIT_FUEL
        )

        requires_tires = (
            car.tires < tires_needed
            and car.tires < EARLY_PIT_TIRES
        )

        return requires_fuel or requires_tires

    def pit_merge_clear(self, car):

        # A car cannot begin merging if
        # racing traffic occupies the corridor.

        for other in self.cars:

            if other is car:
                continue

            if other.finished:
                continue

            if (
                other.retired
                and not other.wreck_visible
            ):
                continue

            # Do not let two cars merge together.

            if other.pit_state != "track":

                if (
                    other.pit_state == "exit"
                    and getattr(
                        other,
                        "merge_approved",
                        False
                    )
                ):
                    return False

                continue

            inside = (
                other.visual_offset() < -15
                or (
                    other.changing()
                    and other.lane_to <= LANES[0]
                )
            )

            if not inside:
                continue

            # Evaluate around the entire
            # pit-exit merge section.

            relative = (
                other.progress
                - car.progress
                + math.pi
            ) % TAU - math.pi

            if (
                -MERGE_LOOK_BEHIND
                <= relative
                <= MERGE_LOOK_AHEAD
            ):
                return False

        return True

    def prepare_for_pit(self, car):

        if car.pit_state != "track":
            return

        if car.retired or car.finished:
            return

        if not self.pit_needed(car):
            car.pit_pending = False
            return

        car.pit_pending = True

        if car.lane == 0 and not car.changing():
            return

        if car.changing() or car.cooldown > 0:
            return

        target = car.lane - 1

        if target < 0:
            return

        if self.lane_clear(
            car,
            target,
            ahead=0.22,
            behind=0.18
        ):

            if car.change_lane(target):
                car.action = "PREPARING TO PIT"

    def update_car(self, car, dt):

        if car.retired or car.finished:
            return

        car.cooldown = max(
            0.0,
            car.cooldown - dt
        )

        car.decision_timer -= dt

        previous_progress = car.progress

        previous_offset = car.visual_offset()

        previous_lane_t = car.lane_t

        # Preserve state so blocked pit movement
        # can be rolled back consistently.

        car._motion_snapshot = {
            "progress": car.progress,
            "offset": car.offset,
            "lane": car.lane,
            "lane_from": car.lane_from,
            "lane_to": car.lane_to,
            "lane_t": car.lane_t,
            "lateral_speed": car.lateral_speed,
            "pit_state": car.pit_state,
            "pit_timer": car.pit_timer,
            "pit_stops": car.pit_stops,
            "pit_origin": car.pit_origin,
            "merge_approved": getattr(
                car, "merge_approved", False
            ),
            "pit_slot": car.pit_slot,
            "pit_pending": car.pit_pending,
            "fuel": car.fuel,
            "tires": car.tires
        }

        # ====================================================
        # PIT LANE
        # ====================================================

        if car.pit_state != "track":

            self.update_pit(car, dt)

        else:

            # =================================================
            # STEERING
            # ====================================================

            car.steer(dt)

            # =================================================
            # HAZARD AWARENESS
            # ====================================================

            safe_speed = self.avoid_wreck(
                car
            )

            # =================================================
            # NORMAL DRIVER DECISIONS
            # ====================================================

            if car.decision_timer <= 0:

                self.prepare_for_pit(car)

                if (
                    not car.changing()
                    and not car.pit_pending
                ):
                    self.choose_action(car)

                car.decision_timer = 0.4

            # =================================================
            # TIRE CONDITION
            # ====================================================

            tire_factor = (
                0.77
                + 0.23 * car.tires / 100
            )

            # =================================================
            # FUEL CONDITION
            # ====================================================

            fuel_factor = (
                0.70
                if car.fuel < 6
                else 1.0
            )

            # =================================================
            # TARGET SPEED
            # ====================================================

            target = (
                0.34
                * car.skill
                * tire_factor
                * fuel_factor
            )

            # =================================================
            # FOLLOWING DISTANCE
            # ====================================================

            gap, lead = self.ahead(car)

            if (
                lead is not None
                and gap < 0.19
            ):

                # Match the leading car's speed
                # while maintaining a useful gap.
                #
                # Physical collision detection remains
                # responsible for final separation.

                following_target = (
                    lead.speed
                    + FOLLOW_RESPONSE
                    * (gap - FOLLOW_DESIRED_GAP)
                )

                target = min(
                    target,
                    max(0.0, following_target)
                )

            # =================================================
            # CAUTION SPEED
            # ====================================================

            if self.caution_timer > 0:

                target = min(
                    target,
                    0.17
                )

            # =================================================
            # WRECK AVOIDANCE SPEED
            # ====================================================

            target = min(
                target,
                safe_speed
            )

            # =================================================
            # ACCELERATION / BRAKING
            # ====================================================

            car.speed = max(

                0.0,

                car.speed + clamp(

                    target - car.speed,

                    -1.0 * dt,

                    0.35 * dt
                )
            )

            # =================================================
            # ADVANCE VEHICLE
            # ====================================================

            car.progress += (
                car.speed * dt
            )

            # =================================================
            # FUEL CONSUMPTION
            # ====================================================

            car.fuel = max(

                0.0,

                car.fuel
                - 2.9 * car.speed * dt
            )

            # =================================================
            # TIRE DEGRADATION
            # ====================================================

            car.tires = max(

                0.0,

                car.tires
                - 2.0 * car.speed * dt
            )

            # =================================================
            # FUEL-SAVING MODE
            # ====================================================

            if car.fuel <= 0:

                # A depleted car continues at a
                # reduced limp-home speed so it
                # can eventually reach pit entry.
                #
                # This is a simplified game mechanic,
                # not a realistic empty-tank model.

                car.speed = min(
                    car.speed,
                    0.12
                )

                car.action = "LOW FUEL"

            # =================================================
            # PIT STRATEGY
            # ====================================================

            # V2.7.1 predictive pit strategy.
            # Prepare early enough to reach the
            # inside lane and reserve a stall.

            needs_pit = self.pit_needed(car)

            if needs_pit:

                threshold = (

                    math.floor(
                        (
                            previous_progress
                            - PIT_ENTRY
                        ) / TAU
                    ) + 1

                ) * TAU + PIT_ENTRY

                if (
                    previous_progress
                    < threshold
                    <= car.progress
                    and car.lane == 0
                    and not car.changing()
                ):

                    slot = self.available_pit_stall()

                    if slot is not None:

                        self.pit_stalls[slot] = car.number

                        car.pit_slot = slot
                        car.pit_box = PIT_STALLS[slot]

                        car.pit_origin = car.offset
                        car.pit_state = "entry"

                        car.lane_t = 1.0

                        car.pit_pending = False

                        car.action = "PIT ENTRY"

                        self.log(
                            f"#{car.number} ENTERS PITS "
                            f"STALL {slot + 1}"
                        )

        # ====================================================
        # PHYSICAL COLLISION PREVENTION
        # ====================================================

        if car.pit_state != "service":

            self.resolve_vehicle_motion(
                car,
                previous_progress,
                previous_offset,
                previous_lane_t
            )

        # Reassess traffic after the physical solver
        # has determined the car's actual speed.
        self.recover_traffic(car, dt)

        # ====================================================
        # FINISH LINE
        # ====================================================

        if (
            car.progress >= GREEN_FLAG_PROGRESS + self.lap_limit * TAU
        ):

            car.progress = (
                GREEN_FLAG_PROGRESS + self.lap_limit * TAU
            )

            car.finished = True

            self.release_pit_stall(car)

            car.finish_position = (
                len(self.results) + 1
            )

            self.results.append(car)

            car.action = "FINISHED"

            self.log(
                f"P{car.finish_position} "
                f"#{car.number} FINISHED"
            )


    # ========================================================
    # PHYSICAL COLLISION SYSTEM
    # ========================================================

    def vehicle_corners(
        self,
        car,
        progress=None,
        offset=None
    ):

        """
        Return four corners of a vehicle's
        oriented collision rectangle.

        The rectangle follows the oval tangent,
        rather than remaining axis-aligned.

        This allows side-by-side racing.
        """

        if progress is None:
            progress = car.progress

        if offset is None:
            offset = car.visual_offset()

        theta = progress % TAU

        x, y = pos(theta, offset)

        # Tangent direction.
        dx = -(A + offset) * math.sin(theta)
        dy = -(B + offset) * math.cos(theta)

        magnitude = max(
            1e-9,
            math.hypot(dx, dy)
        )

        forward_x = dx / magnitude
        forward_y = dy / magnitude

        side_x = -forward_y
        side_y = forward_x

        half_length = (
            PHYSICAL_CAR_LENGTH
            + CAR_SAFETY_MARGIN
        ) / 2.0

        half_width = (
            PHYSICAL_CAR_WIDTH
            + CAR_SAFETY_MARGIN
        ) / 2.0

        corners = []

        for front, side in (
            (1, 1),
            (1, -1),
            (-1, -1),
            (-1, 1)
        ):

            corners.append(
                (
                    x
                    + front * half_length * forward_x
                    + side * half_width * side_x,

                    y
                    + front * half_length * forward_y
                    + side * half_width * side_y
                )
            )

        return corners

    # ========================================================
    # SAT RECTANGLE INTERSECTION
    # ========================================================

    @staticmethod
    def rectangles_overlap(corners_a, corners_b):

        """
        Separating Axis Theorem.

        Two convex rectangles do not overlap
        if at least one edge-normal axis
        separates their projected intervals.
        """

        for polygon in (
            corners_a,
            corners_b
        ):

            for i in range(4):

                x1, y1 = polygon[i]

                x2, y2 = polygon[
                    (i + 1) % 4
                ]

                edge_x = x2 - x1
                edge_y = y2 - y1

                axis_x = -edge_y
                axis_y = edge_x

                length = math.hypot(
                    axis_x,
                    axis_y
                )

                if length < 1e-9:
                    continue

                axis_x /= length
                axis_y /= length

                projection_a = [
                    x * axis_x + y * axis_y
                    for x, y in corners_a
                ]

                projection_b = [
                    x * axis_x + y * axis_y
                    for x, y in corners_b
                ]

                if (
                    max(projection_a)
                    <= min(projection_b)
                    or max(projection_b)
                    <= min(projection_a)
                ):

                    return False

        return True

    # ========================================================
    # TRACK-WALL LIMITS
    # ========================================================

    def within_track_walls(self, car, offset):

        # Pit-road vehicles are allowed beyond
        # the inner racing wall.

        if car.pit_state != "track":
            return True

        lower = (
            TRACK_INNER_WALL
            + WALL_CLEARANCE
        )

        upper = (
            TRACK_OUTER_WALL
            - WALL_CLEARANCE
        )

        return lower <= offset <= upper

    # ========================================================
    # CHECK WHETHER VEHICLE CAN OCCUPY A POSITION
    # ========================================================

    def position_clear(
        self,
        car,
        progress,
        offset
    ):

        if not self.within_track_walls(
            car,
            offset
        ):

            return False

        proposed = self.vehicle_corners(
            car,
            progress,
            offset
        )

        proposed_x, proposed_y = pos(
            progress % TAU,
            offset
        )

        for other in self.cars:

            if other is car:
                continue

            # Finished cars are removed from the
            # collision field.

            if other.finished:
                continue

            # Cleared wrecks no longer obstruct
            # the racing surface.

            if (
                other.retired
                and not other.wreck_visible
            ):
                continue

            other_x, other_y = other.xy()

            # Broad-phase rejection.
            # Avoid unnecessary SAT calculations.

            if (
                math.hypot(
                    proposed_x - other_x,
                    proposed_y - other_y
                ) > 60.0
            ):

                continue

            other_corners = self.vehicle_corners(
                other
            )

            if self.rectangles_overlap(
                proposed,
                other_corners
            ):

                return False

        return True


    # ========================================================
    # PREVENT PHYSICAL INTERSECTION
    # ========================================================

    def resolve_vehicle_motion(
        self,
        car,
        previous_progress,
        previous_offset,
        previous_lane_t
    ):

        """
        Resolve blocked movement without corrupting
        pit-road or lane-change state.

        Strategy:
        1. Accept the intended position when clear.
        2. Roll back the complete movement state.
        3. Attempt a partial forward move.
        4. Stop at the nearest safe position.
        5. Keep lateral movement consistent.

        Pit-road and racing-lane movement both use
        the vehicle's actual visual offset.
        """

        if car.retired or car.finished:
            return

        proposed_progress = car.progress
        proposed_offset = car.visual_offset()

        # ----------------------------------------------------
        # ACCEPT SAFE MOVEMENT
        # ----------------------------------------------------

        if self.position_clear(
            car,
            proposed_progress,
            proposed_offset
        ):
            return

        snapshot = car._motion_snapshot

        # ----------------------------------------------------
        # RESTORE COMPLETE PREVIOUS STATE
        # ----------------------------------------------------

        for field, value in snapshot.items():
            setattr(car, field, value)

        # ----------------------------------------------------
        # FIND A SAFE FORWARD POSITION
        # ----------------------------------------------------

        start = snapshot["progress"]
        end = proposed_progress

        # If a state transition attempted to move
        # backward, do not run a forward search.

        end = max(start, end)

        # The previous position should already be
        # valid. If it is not, freezing would not
        # fix the underlying intersection.

        old_offset = car.visual_offset()

        if not self.position_clear(
            car,
            start,
            old_offset
        ):

            car.speed = 0.0
            car.lateral_speed = 0.0
            car.action = "TRAFFIC - BLOCKED"
            return

        # ----------------------------------------------------
        # BINARY SEARCH ALONG ORIGINAL PATH
        # ----------------------------------------------------

        low = start
        high = end

        for _ in range(COLLISION_SOLVER_STEPS):

            midpoint = (low + high) / 2.0

            # Important:
            #
            # During pit entry and exit,
            # visual_offset() depends on progress.
            #
            # We must calculate the offset at
            # each candidate position.

            car.progress = midpoint

            candidate_offset = car.visual_offset()

            if self.position_clear(
                car,
                midpoint,
                candidate_offset
            ):

                low = midpoint

            else:

                high = midpoint

        car.progress = low

        car.lateral_speed = 0.0

        # ----------------------------------------------------
        # ACTUAL MOVEMENT SPEED
        # ----------------------------------------------------

        if self.current_step_dt > 0:

            car.speed = max(
                0.0,
                (car.progress - start)
                / self.current_step_dt
            )

        else:

            car.speed = 0.0

        # ----------------------------------------------------
        # RESUME LANE-CHANGE SAFELY
        # ----------------------------------------------------

        if car.pit_state == "track":

            # A failed lateral transition cannot
            # simply keep its old animation timer.

            # If we were changing lanes, return
            # toward the nearest established lane.

            if car.changing():

                # Keep the existing transition
                # paused at its last safe position.
                #
                # Do not repeatedly start a new
                # transition toward the nearest lane.

                car.lateral_speed = 0.0

                car.cooldown = max(
                    car.cooldown,
                    0.15
                )

            car.action = "TRAFFIC - YIELDING"

        else:

            car.action = "PIT TRAFFIC - YIELDING"

    # ========================================================
    # COLLISION DETECTION
    # ========================================================

    def check_collisions(self):

        if self.auto_crashes >= 2:
            return

        active = [
            car
            for car in self.cars
            if (
                not car.retired
                and not car.finished
                and car.pit_state == "track"
            )
        ]

        for car in active:

            for wreck in self.wrecks():

                angle_gap = abs(
                    signed_gap(
                        car,
                        wreck
                    )
                )

                distance = math.dist(
                    car.xy(),
                    wreck.xy()
                )

                if (
                    angle_gap < 0.10
                    and distance < COLLISION_PIXELS
                ):

                    self.crash(

                        car,

                        f"HIT WRECK #{wreck.number}",

                        automatic=True
                    )

                    break

    # ========================================================
    # TELEMETRY RECORDING
    # ========================================================

    def record_telemetry(self):

        if self.telemetry_writer is None:
            return

        for car in self.cars:

            x, y = car.xy()

            if (
                car.crash_reason
                == "SCHEDULED DRIVER SPIN"
            ):

                source = "scheduled"

            elif (
                car.crash_reason
                == "MANUAL INCIDENT"
            ):

                source = "manual"

            elif car.crash_reason.startswith(
                "HIT WRECK"
            ):

                source = "secondary"

            else:

                source = "none"

            self.telemetry_writer.writerow([

                self.race_number,

                round(self.time, 2),

                car.number,

                car.laps,

                round(car.theta, 5),

                round(x, 2),

                round(y, 2),

                car.lane,

                round(
                    car.visual_offset(),
                    2
                ),

                round(
                    car.lateral_speed,
                    2
                ),

                round(car.speed, 4),

                round(car.fuel, 2),

                round(car.tires, 2),

                car.pit_state,

                car.action,

                int(car.retired),

                int(car.wreck_visible),

                car.crash_reason,

                source,

                car.name
            ])

    # ========================================================
    # UPDATE SIMULATION
    # ========================================================

    def update(self, dt):

        if self.complete:

            self.transition -= dt

            if self.transition <= 0:

                self.start_new_race()

            return

        remaining = dt

        while remaining > 1e-9:

            step = min(
                0.02,
                remaining
            )

            remaining -= step

            self.time += step

            self.current_step_dt = step

            # --------------------------------------------
            # STATIONARY STARTING GRID
            # --------------------------------------------

            if self.phase == "GRID":

                self.update_countdown(step)

                self.record_timer += step

                if self.record_timer >= 0.2:

                    self.record_timer -= 0.2

                    self.record_telemetry()

                continue

            if self.phase == "FORMATION":

                self.update_formation(step)

                self.record_timer += step

                if self.record_timer >= 0.2:

                    self.record_timer -= 0.2

                    self.record_telemetry()

                # Do not run racing logic
                # during the formation lap.

                continue

            self.caution_timer = max(
                0.0,
                self.caution_timer - step
            )

            self.clear_wrecks()

            self.spawn_auto_incident()

            # Move leading vehicles first so
            # following vehicles can use the space
            # opened ahead of them.

            ordered_cars = sorted(
                self.cars,
                key=lambda car: car.progress,
                reverse=True
            )

            for car in ordered_cars:

                self.update_car(
                    car,
                    step
                )

            self.check_collisions()

            self.record_timer += step

            if self.record_timer >= 0.2:

                self.record_timer -= 0.2

                self.record_telemetry()

            # =================================================
            # RACE COMPLETION
            # ====================================================

            race_over = all(

                car.finished or car.retired

                for car in self.cars
            )

            if race_over:

                self.complete = True

                self.transition = 6.0

                self.log(
                    "RACE COMPLETE"
                )

                if self.telemetry_file:

                    self.telemetry_file.flush()

                break

    # ========================================================
    # RACEVISION TACTICAL ADVISOR
    # ========================================================

    def recommendation(self, car):

        if self.phase == "GRID":

            return (
                "STARTING GRID",
                "Waiting for formation countdown"
            )

        if self.phase == "FORMATION":

            return (
                "HOLD POSITION",
                "Follow pace car - formation lap"
            )

        if car.retired:

            return (
                "DNF",
                "Selected car is out of the race"
            )

        if car.finished:

            return (
                "FINISHED",
                "Race complete"
            )

        if car.pit_state != "track":

            return (
                "PIT LANE",
                "Observe pit speed"
            )

        # ====================================================
        # WRECK AWARENESS
        # ====================================================

        gap, wreck = self.hazard(car)

        if wreck is not None:

            if car.changing():

                return (
                    "EVASIVE MOVE",
                    f"Avoiding wreck #{wreck.number}"
                )

            for lane in (
                car.lane - 1,
                car.lane + 1
            ):

                if not 0 <= lane < len(LANES):
                    continue

                clear = self.lane_clear(
                    car,
                    lane
                )

                separated = (
                    abs(
                        LANES[lane] - wreck.offset
                    ) > 29
                )

                if clear and separated:

                    direction = (
                        "INSIDE"
                        if lane < car.lane
                        else "OUTSIDE"
                    )

                    return (
                        f"AVOID {direction}",
                        f"Wreck #{wreck.number} ahead"
                    )

            return (
                "BRAKE / HOLD",
                f"Wreck #{wreck.number}; lanes blocked"
            )

        # ====================================================
        # NORMAL TRAFFIC ANALYSIS
        # ====================================================

        gap, lead = self.ahead(car)

        if (
            lead is not None
            and gap < 0.17
        ):

            if (
                lead.lateral_speed > 9
                and car.lane > 0
                and self.lane_clear(
                    car,
                    car.lane - 1
                )
            ):

                return (
                    "MOVE INSIDE",
                    f"#{lead.number} moving outward"
                )

            if (
                lead.lateral_speed < -9
                and car.lane < 2
                and self.lane_clear(
                    car,
                    car.lane + 1
                )
            ):

                return (
                    "MOVE OUTSIDE",
                    f"#{lead.number} moving inward"
                )

            if gap < 0.085:

                return (
                    "BRAKE / HOLD",
                    f"#{lead.number} close ahead"
                )

            return (
                "FOLLOW",
                f"#{lead.number} ahead"
            )

        return (
            "HOLD LINE",
            "No immediate threat"
        )


# ============================================================
# GRAPHICAL APPLICATION
# ============================================================

def run_graphical(sim):

    import pygame

    pygame.init()

    screen = pygame.display.set_mode(
        (WIDTH, HEIGHT)
    )

    pygame.display.set_caption(
        "RaceVision V2.7.3 | Predictive Pit Merge"
    )

    clock = pygame.time.Clock()

    font = pygame.font.SysFont(
        "arial",
        15
    )

    small = pygame.font.SysFont(
        "arial",
        12,
        bold=True
    )

    tiny = pygame.font.SysFont(
        "arial",
        11,
        bold=True
    )

    big = pygame.font.SysFont(
        "arial",
        26,
        bold=True
    )

    brand = pygame.font.SysFont(
        "arial",
        37,
        bold=True
    )

    paused = False
    timescale = 1

    # ========================================================
    # TEXT
    # ========================================================

    def text(
        value,
        x,
        y,
        color=WHITE,
        use_font=None
    ):

        rendered = (
            use_font or font
        ).render(
            str(value),
            True,
            color
        )

        screen.blit(
            rendered,
            (int(x), int(y))
        )

    # ========================================================
    # DRAW CAR
    # ========================================================

    def draw_car(car):

        # Finished vehicles leave the racing
        # surface so they cannot visually overlap
        # cars still completing their race.

        if car.finished:
            return

        if (
            car.retired
            and not car.wreck_visible
        ):
            return

        x, y = car.xy()

        theta = car.theta

        offset = car.visual_offset()

        # ====================================================
        # VEHICLE HEADING
        # ========================================================

        dx = (
            -(A + offset)
            * math.sin(theta)
            + car.lateral_speed
            * math.cos(theta)
        )

        dy = (
            -(B + offset)
            * math.cos(theta)
            - car.lateral_speed
            * math.sin(theta)
        )

        norm = max(
            1,
            math.hypot(dx, dy)
        )

        fx = dx / norm
        fy = dy / norm

        sx = -fy
        sy = fx

        # ====================================================
        # LOCAL COORDINATES
        # ========================================================

        def point(front, side):

            return (
                round(
                    x
                    + front * fx
                    + side * sx
                ),

                round(
                    y
                    + front * fy
                    + side * sy
                )
            )

        # ====================================================
        # FOUR TIRES
        # ========================================================

        for front in (-9, 9):

            for side in (-9, 9):

                pygame.draw.circle(
                    screen,
                    (7, 9, 12),
                    point(front, side),
                    4
                )

        # ====================================================
        # BODY
        # ========================================================

        body = [
            point(16, 0),
            point(13, -6),
            point(4, -8),
            point(-12, -8),
            point(-16, -5),
            point(-16, 5),
            point(-12, 8),
            point(4, 8),
            point(13, 6)
        ]

        pygame.draw.polygon(
            screen,
            car.color,
            body
        )

        pygame.draw.polygon(
            screen,
            (10, 14, 20),
            body,
            2
        )

        # ====================================================
        # WINDSHIELD
        # ========================================================

        windshield = [
            point(5, -5),
            point(5, 5),
            point(0, 5),
            point(0, -5)
        ]

        pygame.draw.polygon(
            screen,
            (40, 76, 94),
            windshield
        )

        # ====================================================
        # SPOILER
        # ========================================================

        pygame.draw.line(
            screen,
            (19, 25, 31),
            point(-14, -8),
            point(-14, 8),
            2
        )

        # ====================================================
        # CAR NUMBER
        # ========================================================

        label = small.render(
            str(car.number),
            True,
            WHITE
        )

        rect = label.get_rect(
            center=(
                round(x),
                round(y)
            )
        )

        pygame.draw.rect(
            screen,
            (16, 23, 31),
            rect.inflate(4, 2)
        )

        screen.blit(
            label,
            rect
        )

        # ====================================================
        # SELECTED VEHICLE
        # ========================================================

        if car.number == sim.selected:

            pygame.draw.circle(
                screen,
                YELLOW,
                (
                    round(x),
                    round(y)
                ),
                26,
                2
            )

        # ====================================================
        # CRASHED VEHICLE
        # ========================================================

        if car.retired:

            pygame.draw.line(
                screen,
                RED,
                point(-12, -11),
                point(12, 11),
                3
            )

            pygame.draw.line(
                screen,
                RED,
                point(12, -11),
                point(-12, 11),
                3
            )

            text(
                "WRECK",
                x - 20,
                y - 35,
                RED,
                small
            )


    # ========================================================
    # DRAW UNNUMBERED PACE CAR
    # ========================================================

    def draw_pace_car():

        if sim.pace_state == "GONE":
            return

        x, y = sim.pace_car_xy()

        theta = sim.pace_progress % TAU

        offset = sim.pace_offset

        dx = -(A + offset) * math.sin(theta)
        dy = -(B + offset) * math.cos(theta)

        norm = max(1.0, math.hypot(dx, dy))

        fx = dx / norm
        fy = dy / norm

        sx = -fy
        sy = fx

        def point(front, side):

            return (
                round(x + front * fx + side * sx),
                round(y + front * fy + side * sy)
            )

        # Tires
        for front in (-9, 9):

            for side in (-8, 8):

                pygame.draw.circle(
                    screen,
                    (8, 10, 13),
                    point(front, side),
                    4
                )

        # White pace car body
        body = [
            point(17, 0),
            point(13, -7),
            point(-12, -7),
            point(-17, -4),
            point(-17, 4),
            point(-12, 7),
            point(13, 7)
        ]

        pygame.draw.polygon(
            screen,
            (235, 238, 241),
            body
        )

        pygame.draw.polygon(
            screen,
            (30, 38, 45),
            body,
            2
        )

        # Windshield
        pygame.draw.polygon(
            screen,
            (52, 82, 101),
            [
                point(5, -5),
                point(5, 5),
                point(-1, 5),
                point(-1, -5)
            ]
        )

        # Flashing amber lights
        flashing = int(sim.time * 5) % 2 == 0

        light_color = (
            (255, 185, 30)
            if flashing
            else (105, 76, 20)
        )

        pygame.draw.circle(
            screen,
            light_color,
            point(0, -4),
            3
        )

        pygame.draw.circle(
            screen,
            light_color,
            point(0, 4),
            3
        )

        # No NASCAR number.
        label = small.render(
            "PACE",
            True,
            WHITE
        )

        screen.blit(
            label,
            label.get_rect(
                center=(round(x), round(y - 25))
            )
        )

    # ========================================================
    # MAIN LOOP
    # ========================================================

    try:

        running = True

        while running:

            dt = min(
                clock.tick(FPS) / 1000,
                0.075
            )

            # =================================================
            # INPUT
            # ========================================================

            for event in pygame.event.get():

                if event.type == pygame.QUIT:

                    running = False

                elif event.type == pygame.KEYDOWN:

                    if event.key == pygame.K_ESCAPE:

                        running = False

                    elif event.key == pygame.K_SPACE:

                        paused = not paused

                    elif event.key == pygame.K_n:

                        sim.start_new_race()

                    elif event.key in (
                        pygame.K_1,
                        pygame.K_2,
                        pygame.K_4
                    ):

                        timescale = {
                            pygame.K_1: 1,
                            pygame.K_2: 2,
                            pygame.K_4: 4
                        }[event.key]

                    # =========================================
                    # MANUAL CRASH
                    # =========================================

                    elif event.key == pygame.K_c:

                        selected = next(
                            car
                            for car in sim.cars
                            if car.number == sim.selected
                        )

                        if (
                            sim.phase == "GREEN"
                            and not selected.retired
                            and not selected.finished
                            and selected.pit_state == "track"
                        ):

                            sim.crash(
                                selected,
                                "MANUAL INCIDENT"
                            )

                # =============================================
                # SELECT VEHICLE
                # =============================================

                elif (
                    event.type
                    == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                    and event.pos[0] < 940
                ):

                    visible = [
                        car
                        for car in sim.cars
                        if (
                            not car.retired
                            or car.wreck_visible
                        )
                    ]

                    if visible:

                        closest = min(
                            visible,
                            key=lambda car: math.dist(
                                car.xy(),
                                event.pos
                            )
                        )

                        if (
                            math.dist(
                                closest.xy(),
                                event.pos
                            ) < 35
                        ):

                            sim.selected = closest.number

            # =================================================
            # UPDATE
            # ========================================================

            if not paused:

                sim.update(
                    dt * timescale
                )

            # =================================================
            # TRACK BACKGROUND
            # ========================================================

            screen.fill(BG)

            pygame.draw.ellipse(
                screen,
                TRACK,
                (
                    CX - A - 67,
                    CY - B - 67,
                    2 * (A + 67),
                    2 * (B + 67)
                )
            )

            pygame.draw.ellipse(
                screen,
                GRASS,
                (
                    CX - A + 67,
                    CY - B + 67,
                    2 * (A - 67),
                    2 * (B - 67)
                )
            )

            # =================================================
            # TRACK BOUNDARIES
            # ========================================================

            for offset in (-67, 67):

                pygame.draw.lines(
                    screen,
                    WHITE,
                    True,
                    curve(offset)[:-1],
                    3
                )

            # =================================================
            # LANE DIVIDERS
            # ========================================================

            for offset in (-20, 20):

                pygame.draw.lines(
                    screen,
                    (116, 126, 134),
                    True,
                    curve(offset)[:-1],
                    1
                )

            # =================================================
            # PIT LANE
            # ========================================================

            pygame.draw.lines(
                screen,
                (94, 102, 111),
                False,
                curve(
                    PIT_OFFSET,
                    PIT_ENTRY,
                    PIT_EXIT
                ),
                30
            )

            pygame.draw.lines(
                screen,
                YELLOW,
                False,
                curve(
                    PIT_OFFSET,
                    PIT_ENTRY,
                    PIT_EXIT
                ),
                2
            )

            # =================================================
            # PIT ENTRY / EXIT
            # ========================================================

            for angle in (
                PIT_ENTRY,
                PIT_EXIT
            ):

                pygame.draw.line(
                    screen,
                    WHITE,
                    pos(angle, -40),
                    pos(angle, PIT_OFFSET),
                    7
                )

            # =================================================
            # START / FINISH
            # ========================================================

            pygame.draw.line(
                screen,
                WHITE,
                pos(FINISH_ANGLE, -65),
                pos(FINISH_ANGLE, 65),
                7
            )

            # =================================================
            # CENTER-FIELD BRANDING
            # ========================================================

            title = brand.render(
                "RACEVISION",
                True,
                (75, 137, 105)
            )

            screen.blit(
                title,
                title.get_rect(
                    center=(
                        CX,
                        CY - 25
                    )
                )
            )

            subtitle = font.render(
                "NASCAR AI RACING SIMULATION",
                True,
                (89, 157, 119)
            )

            screen.blit(
                subtitle,
                subtitle.get_rect(
                    center=(
                        CX,
                        CY + 15
                    )
                )
            )

            # =================================================
            # DRAW VEHICLES
            # ========================================================

            for car in sim.cars:

                draw_car(car)

            draw_pace_car()

            # =================================================
            # HEADER
            # ========================================================

            text(
                "RACEVISION",
                24,
                20,
                WHITE,
                big
            )

            text(
                f"RACE {sim.race_number:03d}"
                f"  |  {sim.lap_limit} LAPS",
                24,
                60,
                YELLOW
            )

            if paused:

                status = "PAUSED"

            elif sim.phase == "GRID":

                status = "COUNTDOWN"

            elif sim.phase == "FORMATION":

                status = "FORMATION"

            elif sim.caution_timer > 0:

                status = "CAUTION"

            else:

                status = "GREEN"

            text(
                f"TIME {sim.time:.1f}s"
                f"  |  {timescale}x"
                f"  |  {status}",
                24,
                86,
                MUTED
            )

            # =================================================
            # STARTING COUNTDOWN
            # ========================================================

            if sim.phase == "GRID":

                countdown_number = max(
                    1,
                    math.ceil(
                        sim.countdown_remaining
                    )
                )

                text(
                    f"FORMATION STARTS IN {countdown_number}",
                    300,
                    40,
                    YELLOW,
                    big
                )

            # =================================================
            # FORMATION BANNER
            # ========================================================

            if sim.phase == "FORMATION":

                banner = (
                    "FORMATION LAP - FOLLOW PACE CAR"
                    if sim.pace_state == "LEADING"
                    else "PACE CAR OFF - PREPARE FOR GREEN"
                )

                text(
                    banner,
                    265,
                    40,
                    YELLOW,
                    big
                )

            # =================================================
            # CAUTION BANNER
            # ========================================================

            if sim.caution_timer > 0:

                text(
                    "CAUTION - WRECK ON TRACK",
                    320,
                    40,
                    YELLOW,
                    big
                )

            # =================================================
            # CONTROLS
            # ========================================================

            text(
                "SPACE Pause | "
                "1/2/4 Speed | "
                "N Next | "
                "C Crash Selected | "
                "ESC Exit",
                24,
                757,
                MUTED
            )

            # =================================================
            # SIDE PANEL
            # ========================================================

            pygame.draw.rect(
                screen,
                PANEL,
                (
                    950,
                    0,
                    330,
                    HEIGHT
                )
            )

            text(
                "LIVE TIMING",
                969,
                19,
                WHITE,
                big
            )

            # =================================================
            # NASCAR LEADERBOARD HEADER
            # ========================================================

            text(
                "POS",
                969,
                67,
                MUTED,
                tiny
            )

            text(
                "DRIVER",
                1001,
                67,
                MUTED,
                tiny
            )

            text(
                "LAP",
                1149,
                67,
                MUTED,
                tiny
            )

            text(
                "FUEL",
                1183,
                67,
                MUTED,
                tiny
            )

            text(
                "TIRE",
                1226,
                67,
                MUTED,
                tiny
            )

            # =================================================
            # LEADERBOARD
            # ========================================================

            board = sorted(
                sim.cars,
                key=lambda car: (
                    0 if car.retired else 1,

                    (
                        GREEN_FLAG_PROGRESS
                        + sim.lap_limit * TAU
                        + (
                            len(sim.cars) - car.finish_position
                        ) * 0.01

                        if car.finished

                        else car.progress
                    )
                ),
                reverse=True
            )

            if sim.phase in (
                "GRID",
                "FORMATION"
            ):

                board = sorted(
                    sim.cars,
                    key=lambda car: (
                        sim.grid_order.index(car.number)
                    )
                )

            # Original leaderboard logic removed below.
            # =================================================

            for i, car in enumerate(board):

                if car.retired:

                    car_status = "DNF"

                elif car.finished:

                    car_status = "FIN"

                else:

                    car_status = "RUN"

                if car.number == sim.selected:

                    color = YELLOW

                elif car.retired:

                    color = RED

                else:

                    color = WHITE

                y = 94 + i * 25

                # Driver row

                text(
                    f"{i + 1:>2}",
                    969,
                    y,
                    color,
                    tiny
                )

                # Number and compact surname

                surname = car.name.split()[-1]

                if car.number == 42:
                    surname = "Nemechek"

                text(
                    f"#{car.number} {surname[:12]}",
                    1001,
                    y,
                    color,
                    tiny
                )

                text(
                    f"{car.laps:>2}",
                    1150,
                    y,
                    color,
                    tiny
                )

                text(
                    f"{car.fuel:>3.0f}%",
                    1179,
                    y,
                    color,
                    tiny
                )

                text(
                    f"{car.tires:>3.0f}%",
                    1222,
                    y,
                    color,
                    tiny
                )

                # Selected row indicator

                if car.number == sim.selected:

                    pygame.draw.rect(
                        screen,
                        YELLOW,
                        (
                            960,
                            y - 2,
                            3,
                            17
                        )
                    )

            # =================================================
            # SELECTED VEHICLE
            # ========================================================

            selected = next(
                car
                for car in sim.cars
                if car.number == sim.selected
            )

            recommendation, explanation = (
                sim.recommendation(selected)
            )

            # =================================================
            # ADVISOR PANEL
            # ========================================================

            pygame.draw.line(
                screen,
                (67, 79, 89),
                (968, 420),
                (1260, 420)
            )

            # =================================================
            # NASCAR DRIVER IDENTITY
            # ========================================================

            text(
                f"#{selected.number} {selected.name}",
                968,
                432,
                YELLOW,
                font
            )

            text(
                selected.team[:37],
                968,
                454,
                MUTED,
                small
            )

            # =================================================
            # RECOMMENDATION
            # ========================================================

            rec_color = (
                RED
                if "BRAKE" in recommendation
                else YELLOW
            )

            text(
                recommendation,
                968,
                477,
                rec_color,
                big
            )

            text(
                explanation[:42],
                968,
                515,
                MUTED,
                small
            )

            # =================================================
            # VEHICLE STATUS
            # ========================================================

            text(
                f"ACTION: {selected.action[:32]}",
                968,
                550
            )

            text(
                f"PIT: {selected.pit_state.upper()}"
                f"  STOPS: {selected.pit_stops}",
                968,
                575
            )

            # =================================================
            # WRECK STATUS
            # ========================================================

            wreck_count = len(
                sim.wrecks()
            )

            text(
                f"ACTIVE WRECKS: {wreck_count}",
                968,
                600,
                RED if wreck_count else MUTED
            )

            text(
                f"WRECK CLEANUP: "
                f"{WRECK_SECONDS:g} sim seconds",
                968,
                622,
                MUTED,
                small
            )

            # =================================================
            # RACE EVENTS
            # ========================================================

            pygame.draw.line(
                screen,
                (67, 79, 89),
                (968, 648),
                (1260, 648)
            )

            text(
                "RACE EVENTS",
                968,
                660
            )

            for i, message in enumerate(
                sim.events[:5]
            ):

                text(
                    message[:40],
                    968,
                    686 + i * 20,
                    MUTED,
                    small
                )

            pygame.display.flip()

    finally:

        sim.close()

        pygame.quit()


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--headless",
        action="store_true"
    )

    parser.add_argument(
        "--races",
        type=int,
        default=1
    )

    parser.add_argument(
        "--laps",
        type=int,
        default=DEFAULT_LAPS
    )

    parser.add_argument(
        "--no-auto-crashes",
        action="store_true",
        help="Disable scheduled incidents"
    )

    args = parser.parse_args()

    if args.races < 1 or args.laps < 1:

        parser.error(
            "--races and --laps must be positive"
        )

    sim = RaceSimulator(
        laps=args.laps,
        auto_incidents=(
            not args.no_auto_crashes
        )
    )

    # ========================================================
    # GRAPHICAL MODE
    # ========================================================

    if not args.headless:

        run_graphical(sim)
        return

    # ========================================================
    # HEADLESS MODE
    # ========================================================

    try:

        for i in range(args.races):

            if i:
                sim.start_new_race()

            while not sim.complete:

                sim.update(0.2)

            finishers = len(
                sim.results
            )

            dnfs = sum(
                car.retired
                for car in sim.cars
            )

            print(
                f"Race {sim.race_number}: "
                f"{finishers} finishers, "
                f"{dnfs} DNFs; "
                f"auto incidents: {sim.auto_crashes}",
                flush=True
            )

    finally:

        sim.close()


if __name__ == "__main__":

    main()