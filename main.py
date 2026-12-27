import pygame
import random
import math
import csv

from pathlib import Path
from dataclasses import dataclass


# ============================================================
# RACEVISION CONFIGURATION
# ============================================================

WIDTH = 1280
HEIGHT = 800
FPS = 60

CENTER_X = 490
CENTER_Y = 390

TRACK_A = 385
TRACK_B = 238

LANES = [-38, 0, 38]
PIT_OFFSET = -112

TOTAL_LAPS = 6

CAR_NUMBERS = [
    5, 9, 11, 12, 18, 20,
    22, 24, 31, 42, 48, 88
]

CAR_COLORS = [
    (246, 80, 73),
    (82, 173, 250),
    (253, 208, 73),
    (163, 117, 253),
    (70, 215, 155),
    (255, 133, 65),
    (225, 98, 179),
    (93, 214, 226),
    (239, 230, 206),
    (124, 195, 76),
    (251, 162, 193),
    (188, 195, 205)
]

BACKGROUND = (13, 19, 25)
GRASS = (20, 68, 51)
TRACK_COLOR = (58, 66, 73)

WHITE = (232, 238, 240)
YELLOW = (252, 204, 79)

PANEL = (23, 32, 41)
MUTED = (151, 167, 177)

RED = (240, 80, 80)
GREEN = (70, 215, 155)

PIT_ENTRY = math.pi * 0.16
PIT_BOX = math.pi * 0.50
PIT_EXIT = math.pi * 0.85


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def clamp(value, minimum, maximum):

    return max(
        minimum,
        min(maximum, value)
    )


def smoothstep(value):

    value = clamp(value, 0, 1)

    return value * value * (3 - 2 * value)


def track_position(theta, offset=0):

    x = CENTER_X + (
        TRACK_A + offset
    ) * math.cos(theta)

    y = CENTER_Y + (
        TRACK_B + offset
    ) * math.sin(theta)

    return x, y


def track_points(
    offset,
    start=0,
    end=math.tau,
    steps=180
):

    points = []

    for i in range(steps + 1):

        theta = (
            start
            + (end - start) * i / steps
        )

        points.append(
            track_position(theta, offset)
        )

    return points


def draw_text(
    screen,
    font,
    text,
    x,
    y,
    color=WHITE
):

    rendered = font.render(
        str(text),
        True,
        color
    )

    screen.blit(
        rendered,
        (x, y)
    )


def draw_bar(
    screen,
    x,
    y,
    width,
    percentage,
    color
):

    pygame.draw.rect(
        screen,
        (57, 67, 76),
        (x, y, width, 9),
        border_radius=4
    )

    fill = int(
        width * clamp(
            percentage / 100,
            0,
            1
        )
    )

    if fill > 0:

        pygame.draw.rect(
            screen,
            color,
            (x, y, fill, 9),
            border_radius=4
        )


def condition_color(value):

    if value > 60:
        return GREEN

    if value > 30:
        return YELLOW

    return RED


# ============================================================
# CAR CLASS
# ============================================================

@dataclass
class Car:

    number: int
    color: tuple
    theta: float

    personality: str
    skill: float
    aggression: float

    lane: int
    fuel: float

    tires: float = 100.0

    laps: int = 0
    speed: float = 0.0

    action: str = "START"

    pit_state: str = "track"
    pit_timer: float = 0.0
    pit_stops: int = 0

    lane_cooldown: float = 0.0
    decision_cooldown: float = 0.0

    # ========================================================
    # SMOOTH LANE CHANGE VARIABLES
    # ========================================================

    visual_lane: float = 0.0

    lane_start: float = 0.0
    lane_target: float = 0.0

    lane_progress: float = 1.0
    lane_duration: float = 1.0

    lateral_velocity: float = 0.0

    # ========================================================
    # RACE RESULTS
    # ========================================================

    finished: bool = False
    finish_position: int = 0

    # --------------------------------------------------------
    # PIT / TRACK OFFSET
    # --------------------------------------------------------

    def get_offset(self):

        if self.pit_state == "entry":

            progress = (
                self.theta - PIT_ENTRY
            ) / 0.20

            blend = smoothstep(progress)

            return (
                LANES[0] * (1 - blend)
                + PIT_OFFSET * blend
            )

        if self.pit_state == "servicing":

            return PIT_OFFSET

        if self.pit_state == "exit":

            progress = (
                self.theta
                - (PIT_EXIT - 0.18)
            ) / 0.18

            blend = smoothstep(progress)

            return (
                PIT_OFFSET * (1 - blend)
                + LANES[0] * blend
            )

        return self.visual_lane

    # --------------------------------------------------------
    # VEHICLE POSITION
    # --------------------------------------------------------

    def get_position(self):

        return track_position(
            self.theta,
            self.get_offset()
        )

    # --------------------------------------------------------
    # RACE PROGRESS
    # --------------------------------------------------------

    def race_progress(self):

        if self.finished:

            return TOTAL_LAPS

        return (
            self.laps
            + self.theta / math.tau
        )

    # --------------------------------------------------------
    # PIT STATUS
    # --------------------------------------------------------

    def is_pitting(self):

        return self.pit_state != "track"

    # --------------------------------------------------------
    # BEGIN LANE CHANGE
    # --------------------------------------------------------

    def begin_lane_change(self, new_lane):

        if new_lane == self.lane:
            return

        self.lane_start = self.visual_lane
        self.lane_target = LANES[new_lane]

        self.lane = new_lane

        self.lane_progress = 0.0

        # Aggressive drivers make faster transitions.

        base_duration = (
            1.55 - self.aggression * 0.55
        )

        if self.personality == "CAUTIOUS":

            base_duration += 0.25

        elif self.personality == "AGGRESSIVE":

            base_duration -= 0.15

        self.lane_duration = clamp(
            base_duration,
            0.75,
            1.8
        )

        self.lane_cooldown = (
            self.lane_duration + 1.2
        )

    # --------------------------------------------------------
    # UPDATE SMOOTH STEERING
    # --------------------------------------------------------

    def update_steering(self, dt):

        previous_offset = self.visual_lane

        if self.lane_progress < 1.0:

            self.lane_progress = min(
                1.0,
                self.lane_progress
                + dt / self.lane_duration
            )

            interpolation = smoothstep(
                self.lane_progress
            )

            self.visual_lane = (
                self.lane_start
                + (
                    self.lane_target
                    - self.lane_start
                ) * interpolation
            )

        else:

            self.visual_lane = LANES[self.lane]

        if dt > 0:

            self.lateral_velocity = (
                self.visual_lane
                - previous_offset
            ) / dt

        else:

            self.lateral_velocity = 0.0

    # --------------------------------------------------------
    # IS CURRENTLY CHANGING LANES
    # --------------------------------------------------------

    def changing_lanes(self):

        return self.lane_progress < 1.0


# ============================================================
# RACING SIMULATOR
# ============================================================

class RaceSimulator:

    def __init__(self):

        self.race_number = 0

        self.sim_time = 0.0
        self.time_scale = 1

        self.paused = False
        self.complete = False

        self.transition_timer = 0.0
        self.record_timer = 0.0

        self.cars = []
        self.results = []

        self.selected_car = 24

        self.events = []

        self.telemetry_file = None
        self.telemetry_writer = None

        self.start_new_race()

    # --------------------------------------------------------
    # EVENT LOGGING
    # --------------------------------------------------------

    def log(self, message):

        entry = (
            f"{self.sim_time:05.1f}s  "
            f"{message}"
        )

        self.events.insert(
            0,
            entry
        )

        self.events = self.events[:7]

    # --------------------------------------------------------
    # START NEW RACE
    # --------------------------------------------------------

    def start_new_race(self):

        if self.telemetry_file:

            self.telemetry_file.close()

        self.race_number += 1

        self.sim_time = 0.0
        self.record_timer = 0.0

        self.complete = False
        self.transition_timer = 0.0

        self.cars = []
        self.results = []
        self.events = []

        personalities = [
            "AGGRESSIVE",
            "DEFENSIVE",
            "BALANCED",
            "CAUTIOUS"
        ]

        for i, number in enumerate(CAR_NUMBERS):

            assigned_lane = i % 3

            # Start behind the start/finish line.

            starting_theta = -i * 0.105

            car = Car(
                number=number,
                color=CAR_COLORS[i],
                theta=starting_theta,
                personality=personalities[i % 4],
                skill=random.uniform(
                    0.91,
                    1.09
                ),
                aggression=random.uniform(
                    0.35,
                    0.95
                ),
                lane=assigned_lane,
                fuel=random.uniform(
                    62,
                    87
                )
            )

            car.visual_lane = LANES[assigned_lane]

            car.lane_start = car.visual_lane
            car.lane_target = car.visual_lane

            self.cars.append(car)

        # ====================================================
        # TELEMETRY FILE
        # ====================================================

        directory = Path("data/raw")

        directory.mkdir(
            parents=True,
            exist_ok=True
        )

        filename = directory / (
            f"race_{self.race_number:03d}.csv"
        )

        self.telemetry_file = open(
            filename,
            "w",
            newline="",
            encoding="utf-8"
        )

        self.telemetry_writer = csv.writer(
            self.telemetry_file
        )

        self.telemetry_writer.writerow([
            "race",
            "time",
            "car_number",
            "lap",
            "theta",
            "x",
            "y",
            "lane",
            "visual_lane",
            "changing_lanes",
            "speed",
            "fuel",
            "tires",
            "pit_state",
            "action",
            "personality"
        ])

        self.log(
            f"RACE {self.race_number} GREEN FLAG"
        )

    # --------------------------------------------------------
    # DETECT VEHICLE AHEAD
    # --------------------------------------------------------

    def car_ahead(self, target, lane):

        nearest = None
        smallest_gap = 1.0

        for other in self.cars:

            if other is target:
                continue

            if other.is_pitting():
                continue

            if other.finished:
                continue

            # Consider both destination and physical lane.

            lane_distance = abs(
                other.visual_lane - LANES[lane]
            )

            if lane_distance > 22:
                continue

            gap = (
                other.theta - target.theta
            ) % math.tau

            if 0.001 < gap < smallest_gap:

                smallest_gap = gap
                nearest = other

        return nearest, smallest_gap

    # --------------------------------------------------------
    # LANE SAFETY
    # --------------------------------------------------------

    def lane_clear(self, car, lane):

        target_offset = LANES[lane]

        for other in self.cars:

            if other is car:
                continue

            if other.is_pitting():
                continue

            if other.finished:
                continue

            # Check cars physically occupying
            # or moving toward the destination lane.

            physically_near = (
                abs(
                    other.visual_lane - target_offset
                ) < 25
            )

            moving_into_lane = (
                other.changing_lanes()
                and abs(
                    other.lane_target - target_offset
                ) < 1
            )

            if not (
                physically_near
                or moving_into_lane
            ):
                continue

            angular_distance = (
                (
                    other.theta
                    - car.theta
                    + math.pi
                ) % math.tau
                - math.pi
            )

            if abs(angular_distance) < 0.105:

                return False

        return True

    # --------------------------------------------------------
    # HANDLE PIT ENTRY
    # --------------------------------------------------------

    def should_enter_pit(self, car):

        needs_pit = (
            car.fuel < 28
            or car.tires < 42
        )

        if not needs_pit:
            return False

        # Car enters the pit lane when it
        # reaches the pit-entry section.

        return (
            PIT_ENTRY - 0.06
            <= car.theta
            <= PIT_ENTRY + 0.02
        )

    # --------------------------------------------------------
    # UPDATE PIT OPERATIONS
    # --------------------------------------------------------

    def update_pit(self, car, dt):

        # ====================================================
        # PIT SERVICE
        # ====================================================

        if car.pit_state == "servicing":

            car.speed = 0

            car.pit_timer -= dt

            car.action = "PIT SERVICE"

            if car.pit_timer <= 0:

                car.fuel = 100
                car.tires = 100

                car.pit_state = "exit"
                car.pit_stops += 1

                self.log(
                    f"#{car.number} "
                    f"FRESH TIRES + FULL TANK"
                )

            return

        # ====================================================
        # PIT ENTRY
        # ====================================================

        if car.pit_state == "entry":

            car.action = "PIT ENTRY"

            car.speed = 0.155

            car.theta += car.speed * dt

            if car.theta >= PIT_BOX:

                car.theta = PIT_BOX
                car.speed = 0

                car.pit_state = "servicing"

                car.pit_timer = random.uniform(
                    3.0,
                    5.0
                )

                car.action = "PIT SERVICE"

            return

        # ====================================================
        # PIT EXIT
        # ====================================================

        if car.pit_state == "exit":

            car.action = "PIT EXIT"

            car.speed = 0.155

            car.theta += car.speed * dt

            if car.theta >= PIT_EXIT:

                car.theta = PIT_EXIT

                car.pit_state = "track"

                car.lane = 0

                car.visual_lane = LANES[0]
                car.lane_start = LANES[0]
                car.lane_target = LANES[0]

                car.lane_progress = 1.0
                car.lateral_velocity = 0.0

                car.lane_cooldown = 2.5

                car.action = "REJOIN"

                self.log(
                    f"#{car.number} REJOINS TRACK"
                )

            return

    # --------------------------------------------------------
    # CAR DECISION SYSTEM
    # --------------------------------------------------------

    def update_car(self, car, dt):

        if car.finished:
            return

        car.lane_cooldown = max(
            0,
            car.lane_cooldown - dt
        )

        car.decision_cooldown = max(
            0,
            car.decision_cooldown - dt
        )

        # ====================================================
        # SMOOTH STEERING UPDATE
        # ====================================================

        if car.pit_state == "track":

            car.update_steering(dt)

        # ====================================================
        # PIT STRATEGY
        # ====================================================

        if (
            car.pit_state == "track"
            and self.should_enter_pit(car)
        ):

            car.pit_state = "entry"

            car.lane = 0

            car.lane_progress = 1.0
            car.lateral_velocity = 0.0

            car.action = "PIT ENTRY"

            self.log(
                f"#{car.number} ENTERS PIT LANE"
            )

        # ====================================================
        # PIT OPERATIONS
        # ====================================================

        if car.pit_state != "track":

            self.update_pit(
                car,
                dt
            )

        # ====================================================
        # NORMAL RACING
        # ====================================================

        else:

            # Tire condition affects speed.

            tire_factor = (
                0.75
                + 0.25 * (
                    car.tires / 100
                )
            )

            # Low fuel affects speed.

            fuel_factor = 1.0

            if car.fuel < 8:

                fuel_factor = 0.82

            # Base vehicle performance.

            desired_speed = (
                0.325
                * car.skill
                * tire_factor
                * fuel_factor
                + 0.009 * car.aggression
            )

            car.speed = desired_speed

            # =================================================
            # DETECT TRAFFIC
            # =================================================

            ahead, gap = self.car_ahead(
                car,
                car.lane
            )

            # =================================================
            # FOLLOWING / OVERTAKING
            # =================================================

            if (
                ahead is not None
                and gap < 0.18
            ):

                following_speed = ahead.speed

                if gap < 0.075:

                    following_speed *= 0.93

                else:

                    following_speed *= 1.01

                car.speed = min(
                    car.speed,
                    following_speed
                )

                if not car.changing_lanes():

                    car.action = "FOLLOW"

                # Decide whether to attempt a pass.

                can_decide = (
                    car.lane_cooldown <= 0
                    and car.decision_cooldown <= 0
                    and not car.changing_lanes()
                )

                if can_decide:

                    chance = (
                        car.aggression
                        * car.tires / 100
                    )

                    if random.random() < chance:

                        # Only change one lane at a time.

                        alternatives = []

                        if car.lane > 0:

                            alternatives.append(
                                car.lane - 1
                            )

                        if car.lane < 2:

                            alternatives.append(
                                car.lane + 1
                            )

                        available = [
                            lane
                            for lane in alternatives
                            if self.lane_clear(
                                car,
                                lane
                            )
                        ]

                        if available:

                            # Prefer the inside lane,
                            # unless another lane is necessary.

                            new_lane = min(available)

                            old_lane = car.lane

                            car.begin_lane_change(
                                new_lane
                            )

                            if new_lane < old_lane:

                                car.action = "INSIDE PASS"

                            else:

                                car.action = "OUTSIDE PASS"

                            self.log(
                                f"#{car.number} "
                                f"{car.action}"
                            )

                    car.decision_cooldown = 0.75

            # =================================================
            # NORMAL LANE SELECTION
            # =================================================

            else:

                if not car.changing_lanes():

                    car.action = "CRUISE"

                can_decide = (
                    car.lane_cooldown <= 0
                    and car.decision_cooldown <= 0
                    and not car.changing_lanes()
                )

                if can_decide:

                    if car.lane > 0:

                        inside_lane = car.lane - 1

                        if (
                            self.lane_clear(
                                car,
                                inside_lane
                            )
                            and random.random() < 0.08
                        ):

                            car.begin_lane_change(
                                inside_lane
                            )

                            car.action = "MOVE INSIDE"

                    car.decision_cooldown = 1.0

            # =================================================
            # ADVANCE VEHICLE
            # =================================================

            car.theta += car.speed * dt

            # =================================================
            # FUEL CONSUMPTION
            # =================================================

            car.fuel = max(
                0,
                car.fuel
                - car.speed * dt * 3.0
            )

            # =================================================
            # TIRE DEGRADATION
            # =================================================

            car.tires = max(
                0,
                car.tires
                - car.speed * dt * 2.25
            )

        # ====================================================
        # LAP COUNTER
        # ====================================================

        if car.theta >= math.tau:

            car.theta -= math.tau

            car.laps += 1

            if car.laps >= TOTAL_LAPS:

                car.finished = True

                car.action = "FINISHED"

                car.finish_position = (
                    len(self.results) + 1
                )

                self.results.append(car)

                self.log(
                    f"P{car.finish_position} "
                    f"#{car.number} FINISHED"
                )

    # --------------------------------------------------------
    # RECORD TELEMETRY
    # --------------------------------------------------------

    def record_telemetry(self):

        for car in self.cars:

            x, y = car.get_position()

            self.telemetry_writer.writerow([
                self.race_number,
                round(self.sim_time, 2),
                car.number,
                car.laps,
                round(car.theta, 5),
                round(x, 2),
                round(y, 2),
                car.lane,
                round(car.visual_lane, 2),
                int(car.changing_lanes()),
                round(car.speed, 4),
                round(car.fuel, 2),
                round(car.tires, 2),
                car.pit_state,
                car.action,
                car.personality
            ])

    # --------------------------------------------------------
    # UPDATE ENTIRE SIMULATION
    # --------------------------------------------------------

    def update(self, dt):

        if self.paused:
            return

        dt *= self.time_scale

        if self.complete:

            self.transition_timer -= dt

            if self.transition_timer <= 0:

                self.start_new_race()

            return

        steps = max(
            1,
            math.ceil(dt / 0.03)
        )

        for _ in range(steps):

            step = dt / steps

            self.sim_time += step

            for car in self.cars:

                self.update_car(
                    car,
                    step
                )

        self.record_timer += dt

        if self.record_timer >= 0.2:

            self.record_timer %= 0.2

            self.record_telemetry()

        if len(self.results) == len(self.cars):

            self.complete = True

            self.transition_timer = 7

            winner = self.results[0]

            self.log(
                f"RACE COMPLETE - "
                f"WINNER #{winner.number}"
            )

            self.telemetry_file.flush()


# ============================================================
# TRACK RENDERING
# ============================================================

def draw_track(screen, small_font):

    # ========================================================
    # MAIN RACING SURFACE
    # ========================================================

    pygame.draw.ellipse(
        screen,
        TRACK_COLOR,
        (
            CENTER_X - TRACK_A - 67,
            CENTER_Y - TRACK_B - 67,
            2 * (TRACK_A + 67),
            2 * (TRACK_B + 67)
        )
    )

    # ========================================================
    # INFIELD
    # ========================================================

    pygame.draw.ellipse(
        screen,
        GRASS,
        (
            CENTER_X - TRACK_A + 67,
            CENTER_Y - TRACK_B + 67,
            2 * (TRACK_A - 67),
            2 * (TRACK_B - 67)
        )
    )

    # ========================================================
    # TRACK BOUNDARIES
    # ========================================================

    for offset in [-67, 67]:

        pygame.draw.lines(
            screen,
            WHITE,
            True,
            track_points(offset)[:-1],
            3
        )

    # ========================================================
    # LANE DIVIDERS
    # ========================================================

    for offset in [-20, 20]:

        pygame.draw.lines(
            screen,
            (114, 124, 129),
            True,
            track_points(offset)[:-1],
            1
        )

    # ========================================================
    # PIT LANE
    # ========================================================

    pit_points = track_points(
        PIT_OFFSET,
        PIT_ENTRY,
        PIT_EXIT
    )

    pygame.draw.lines(
        screen,
        (97, 106, 112),
        False,
        pit_points,
        31
    )

    pygame.draw.lines(
        screen,
        YELLOW,
        False,
        pit_points,
        2
    )

    # ========================================================
    # PIT ENTRY CONNECTION
    # ========================================================

    pygame.draw.line(
        screen,
        WHITE,
        track_position(
            PIT_ENTRY,
            -43
        ),
        track_position(
            PIT_ENTRY,
            PIT_OFFSET
        ),
        22
    )

    # ========================================================
    # PIT EXIT CONNECTION
    # ========================================================

    pygame.draw.line(
        screen,
        WHITE,
        track_position(
            PIT_EXIT,
            -43
        ),
        track_position(
            PIT_EXIT,
            PIT_OFFSET
        ),
        22
    )

    # ========================================================
    # PIT BOX
    # ========================================================

    bx, by = track_position(
        PIT_BOX,
        PIT_OFFSET
    )

    pygame.draw.rect(
        screen,
        YELLOW,
        (
            bx - 24,
            by - 18,
            48,
            36
        ),
        2
    )

    draw_text(
        screen,
        small_font,
        "PIT BOX",
        bx - 29,
        by - 48,
        YELLOW
    )

    # ========================================================
    # START / FINISH LINE
    # ========================================================

    x0, y0 = track_position(
        0,
        -65
    )

    x1, y1 = track_position(
        0,
        65
    )

    pygame.draw.line(
        screen,
        WHITE,
        (x0, y0),
        (x1, y1),
        8
    )

    # ========================================================
    # INFIELD BRANDING
    # ========================================================

    branding_font = pygame.font.SysFont(
        "arial",
        34,
        bold=True
    )

    draw_text(
        screen,
        branding_font,
        "RACEVISION",
        CENTER_X - 120,
        CENTER_Y - 30,
        (65, 119, 94)
    )

    draw_text(
        screen,
        small_font,
        "AI RACING SIMULATION",
        CENTER_X - 90,
        CENTER_Y + 15,
        (87, 143, 113)
    )


# ============================================================
# CAR RENDERING
# ============================================================

def draw_car(
    screen,
    car,
    font,
    selected=False
):

    x, y = car.get_position()

    offset = car.get_offset()

    # ========================================================
    # CALCULATE VEHICLE HEADING
    # ========================================================

    dx = (
        -(TRACK_A + offset)
        * math.sin(car.theta)
    )

    dy = (
        (TRACK_B + offset)
        * math.cos(car.theta)
    )

    # Add lateral motion to the heading.
    # This makes cars visibly steer into lane changes.

    if (
        car.pit_state == "track"
        and car.changing_lanes()
    ):

        dx += (
            math.cos(car.theta)
            * car.lateral_velocity
        )

        dy += (
            math.sin(car.theta)
            * car.lateral_velocity
        )

    angle = math.atan2(
        dy,
        dx
    )

    forward = pygame.Vector2(
        math.cos(angle),
        math.sin(angle)
    )

    sideways = pygame.Vector2(
        -forward.y,
        forward.x
    )

    center = pygame.Vector2(
        x,
        y
    )

    # ========================================================
    # LOCAL VEHICLE COORDINATES
    # ========================================================

    def point(longitudinal, lateral):

        position = (
            center
            + forward * longitudinal
            + sideways * lateral
        )

        return (
            int(position.x),
            int(position.y)
        )

    # ========================================================
    # VEHICLE SHADOW
    # ========================================================

    shadow = [
        point(17, -7),
        point(17, 7),
        point(-17, 7),
        point(-17, -7)
    ]

    shifted_shadow = [
        (px + 2, py + 3)
        for px, py in shadow
    ]

    pygame.draw.polygon(
        screen,
        (8, 12, 15),
        shifted_shadow
    )

    # ========================================================
    # FOUR TIRES
    # ========================================================

    tire_positions = [
        (9, -9),
        (9, 9),
        (-10, -9),
        (-10, 9)
    ]

    for longitudinal, lateral in tire_positions:

        tire = [
            point(
                longitudinal + 4,
                lateral - 2.5
            ),
            point(
                longitudinal + 4,
                lateral + 2.5
            ),
            point(
                longitudinal - 4,
                lateral + 2.5
            ),
            point(
                longitudinal - 4,
                lateral - 2.5
            )
        ]

        pygame.draw.polygon(
            screen,
            (7, 9, 12),
            tire
        )

    # ========================================================
    # STOCK CAR BODY
    # ========================================================

    body = [
        point(17, 0),
        point(15, -5),
        point(10, -7),
        point(3, -8),
        point(-10, -8),
        point(-16, -6),
        point(-17, 0),
        point(-16, 6),
        point(-10, 8),
        point(3, 8),
        point(10, 7),
        point(15, 5)
    ]

    pygame.draw.polygon(
        screen,
        car.color,
        body
    )

    pygame.draw.polygon(
        screen,
        (12, 17, 22),
        body,
        2
    )

    # ========================================================
    # FRONT HOOD
    # ========================================================

    hood = [
        point(14, -4),
        point(14, 4),
        point(7, 5),
        point(7, -5)
    ]

    pygame.draw.polygon(
        screen,
        car.color,
        hood
    )

    pygame.draw.line(
        screen,
        (225, 225, 225),
        point(7, -5),
        point(7, 5),
        1
    )

    # ========================================================
    # WINDSHIELD
    # ========================================================

    windshield = [
        point(5, -5),
        point(5, 5),
        point(1, 5),
        point(1, -5)
    ]

    pygame.draw.polygon(
        screen,
        (51, 90, 112),
        windshield
    )

    # ========================================================
    # SIDE WINDOWS
    # ========================================================

    left_window = [
        point(0, -6),
        point(-7, -6),
        point(-5, -3),
        point(0, -3)
    ]

    right_window = [
        point(0, 6),
        point(-7, 6),
        point(-5, 3),
        point(0, 3)
    ]

    pygame.draw.polygon(
        screen,
        (39, 72, 91),
        left_window
    )

    pygame.draw.polygon(
        screen,
        (39, 72, 91),
        right_window
    )

    # ========================================================
    # REAR WINDOW
    # ========================================================

    rear_window = [
        point(-8, -5),
        point(-8, 5),
        point(-12, 4),
        point(-12, -4)
    ]

    pygame.draw.polygon(
        screen,
        (38, 69, 88),
        rear_window
    )

    # ========================================================
    # REAR SPOILER
    # ========================================================

    pygame.draw.line(
        screen,
        (17, 20, 25),
        point(-16, -8),
        point(-16, 8),
        3
    )

    # ========================================================
    # FRONT SPLITTER
    # ========================================================

    pygame.draw.line(
        screen,
        (15, 18, 22),
        point(16, -4),
        point(16, 4),
        2
    )

    # ========================================================
    # VEHICLE NUMBER
    # ========================================================

    number_label = font.render(
        str(car.number),
        True,
        WHITE
    )

    number_background = pygame.Rect(
        0,
        0,
        number_label.get_width() + 3,
        number_label.get_height() + 1
    )

    number_background.center = (
        int(x),
        int(y)
    )

    pygame.draw.rect(
        screen,
        (14, 18, 24),
        number_background,
        border_radius=2
    )

    screen.blit(
        number_label,
        number_label.get_rect(
            center=(
                int(x),
                int(y)
            )
        )
    )

    # ========================================================
    # SELECTED VEHICLE
    # ========================================================

    if selected:

        pygame.draw.circle(
            screen,
            YELLOW,
            (
                int(x),
                int(y)
            ),
            26,
            2
        )

        # Direction indicator

        front_point = point(
            29,
            0
        )

        pygame.draw.line(
            screen,
            YELLOW,
            point(20, 0),
            front_point,
            2
        )

    # ========================================================
    # PIT SERVICE HIGHLIGHT
    # ========================================================

    if car.pit_state == "servicing":

        pygame.draw.circle(
            screen,
            YELLOW,
            (
                int(x),
                int(y)
            ),
            30,
            2
        )


# ============================================================
# MAIN APPLICATION
# ============================================================

def main():

    pygame.init()

    screen = pygame.display.set_mode(
        (WIDTH, HEIGHT)
    )

    pygame.display.set_caption(
        "RaceVision | Racing Simulator V1.2"
    )

    clock = pygame.time.Clock()

    font = pygame.font.SysFont(
        "arial",
        17,
        bold=True
    )

    small = pygame.font.SysFont(
        "arial",
        14
    )

    tiny = pygame.font.SysFont(
        "arial",
        12,
        bold=True
    )

    big = pygame.font.SysFont(
        "arial",
        28,
        bold=True
    )

    simulator = RaceSimulator()

    running = True

    try:

        while running:

            dt = min(
                clock.tick(FPS) / 1000,
                0.08
            )

            # =================================================
            # USER INPUT
            # =================================================

            for event in pygame.event.get():

                if event.type == pygame.QUIT:

                    running = False

                elif event.type == pygame.KEYDOWN:

                    if event.key == pygame.K_ESCAPE:

                        running = False

                    elif event.key == pygame.K_SPACE:

                        simulator.paused = (
                            not simulator.paused
                        )

                    elif event.key == pygame.K_n:

                        simulator.start_new_race()

                    elif event.key == pygame.K_1:

                        simulator.time_scale = 1

                    elif event.key == pygame.K_2:

                        simulator.time_scale = 2

                    elif event.key == pygame.K_4:

                        simulator.time_scale = 4

                elif event.type == pygame.MOUSEBUTTONDOWN:

                    if event.button == 1:

                        mx, my = event.pos

                        if mx < 940:

                            closest = min(
                                simulator.cars,
                                key=lambda car: math.dist(
                                    car.get_position(),
                                    (mx, my)
                                )
                            )

                            distance = math.dist(
                                closest.get_position(),
                                (mx, my)
                            )

                            if distance < 35:

                                simulator.selected_car = (
                                    closest.number
                                )

            # =================================================
            # UPDATE SIMULATION
            # =================================================

            simulator.update(dt)

            screen.fill(BACKGROUND)

            draw_track(
                screen,
                small
            )

            # =================================================
            # DRAW VEHICLES
            # =================================================

            for car in simulator.cars:

                draw_car(
                    screen,
                    car,
                    tiny,
                    car.number == simulator.selected_car
                )

            # =================================================
            # HEADER
            # =================================================

            draw_text(
                screen,
                big,
                "RACEVISION",
                24,
                20
            )

            draw_text(
                screen,
                font,
                f"RACE {simulator.race_number:03d}",
                25,
                61,
                YELLOW
            )

            draw_text(
                screen,
                small,
                f"TIME: {simulator.sim_time:.1f}s",
                25,
                87,
                MUTED
            )

            draw_text(
                screen,
                small,
                f"SIM SPEED: {simulator.time_scale}x",
                25,
                110,
                MUTED
            )

            # =================================================
            # CONTROLS
            # =================================================

            draw_text(
                screen,
                small,
                (
                    "SPACE: Pause  |  "
                    "1/2/4: Speed  |  "
                    "N: Next Race  |  "
                    "ESC: Exit"
                ),
                25,
                755,
                MUTED
            )

            # =================================================
            # PAUSE DISPLAY
            # =================================================

            if simulator.paused:

                draw_text(
                    screen,
                    big,
                    "PAUSED",
                    390,
                    335,
                    YELLOW
                )

            # =================================================
            # RACE COMPLETE
            # =================================================

            if simulator.complete:

                winner = simulator.results[0]

                draw_text(
                    screen,
                    big,
                    f"WINNER: #{winner.number}",
                    340,
                    325,
                    YELLOW
                )

            # =================================================
            # LEADERBOARD PANEL
            # =================================================

            pygame.draw.rect(
                screen,
                PANEL,
                (
                    955,
                    0,
                    325,
                    HEIGHT
                )
            )

            draw_text(
                screen,
                big,
                "LIVE TIMING",
                975,
                20
            )

            draw_text(
                screen,
                small,
                f"SESSION {simulator.race_number:03d}",
                975,
                58,
                MUTED
            )

            draw_text(
                screen,
                small,
                "POS    CAR    LAP    FUEL    TIRES",
                975,
                117,
                MUTED
            )

            # =================================================
            # SORT LEADERBOARD
            # =================================================

            leaderboard = sorted(
                simulator.cars,
                key=lambda car: (
                    car.race_progress()
                ),
                reverse=True
            )

            for rank, car in enumerate(leaderboard):

                y = 150 + rank * 27

                if car.number == simulator.selected_car:

                    pygame.draw.rect(
                        screen,
                        (54, 66, 76),
                        (
                            966,
                            y - 4,
                            306,
                            25
                        ),
                        border_radius=3
                    )

                draw_text(
                    screen,
                    small,
                    f"{rank + 1:02d}",
                    976,
                    y,
                    YELLOW if rank == 0 else WHITE
                )

                pygame.draw.rect(
                    screen,
                    car.color,
                    (
                        1010,
                        y + 4,
                        10,
                        10
                    )
                )

                draw_text(
                    screen,
                    small,
                    f"#{car.number}",
                    1027,
                    y
                )

                draw_text(
                    screen,
                    small,
                    f"{car.laps}/{TOTAL_LAPS}",
                    1073,
                    y
                )

                draw_text(
                    screen,
                    small,
                    f"{car.fuel:.0f}%",
                    1135,
                    y,
                    condition_color(car.fuel)
                )

                draw_text(
                    screen,
                    small,
                    f"{car.tires:.0f}%",
                    1202,
                    y,
                    condition_color(car.tires)
                )

            # =================================================
            # SELECTED CAR
            # =================================================

            selected = next(
                car
                for car in simulator.cars
                if car.number == simulator.selected_car
            )

            pygame.draw.line(
                screen,
                (65, 79, 89),
                (975, 491),
                (1260, 491),
                1
            )

            draw_text(
                screen,
                font,
                f"CAR #{selected.number}",
                975,
                505,
                selected.color
            )

            draw_text(
                screen,
                small,
                f"DRIVER: {selected.personality}",
                975,
                530
            )

            draw_text(
                screen,
                small,
                f"ACTION: {selected.action}",
                975,
                555
            )

            draw_text(
                screen,
                small,
                f"PIT: {selected.pit_state.upper()}",
                975,
                580
            )

            draw_text(
                screen,
                small,
                f"PIT STOPS: {selected.pit_stops}",
                975,
                605
            )

            # =================================================
            # CONDITION BARS
            # =================================================

            draw_text(
                screen,
                small,
                "FUEL",
                975,
                629,
                MUTED
            )

            draw_bar(
                screen,
                1028,
                634,
                95,
                selected.fuel,
                condition_color(selected.fuel)
            )

            draw_text(
                screen,
                small,
                "TIRES",
                1140,
                629,
                MUTED
            )

            draw_bar(
                screen,
                1190,
                634,
                70,
                selected.tires,
                condition_color(selected.tires)
            )

            # =================================================
            # RACE EVENTS
            # =================================================

            pygame.draw.line(
                screen,
                (65, 79, 89),
                (975, 655),
                (1260, 655),
                1
            )

            draw_text(
                screen,
                font,
                "RACE EVENTS",
                975,
                665
            )

            for i, message in enumerate(
                simulator.events[:5]
            ):

                draw_text(
                    screen,
                    small,
                    message[:39],
                    975,
                    690 + i * 21,
                    MUTED
                )

            pygame.display.flip()

    finally:

        if simulator.telemetry_file:

            simulator.telemetry_file.close()

        pygame.quit()


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()