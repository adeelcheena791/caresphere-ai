"""Exercises the coach may use, and the machines they are done on.

Names, steps and photos come from Free Exercise DB (public domain). This file
only says which of them the coach uses, for what, and who should avoid them.

To add an exercise: put one line in POOL under its movement. `avoid` lists the
strains it causes; CONDITIONS in rules.py says who must avoid each strain."""
import json
from functools import lru_cache
from typing import NamedTuple

from ..config import BACKEND_DIR

SOURCE = {"name": "Free Exercise DB", "url": "https://github.com/yuhonas/free-exercise-db", "licence": "Public domain (Unlicense)"}
# A fixed version, so photos can never change or break under the app.
IMAGES = "https://cdn.jsdelivr.net/gh/yuhonas/free-exercise-db@1970b4a8326c2e2f65d289aca7f9b7420fddf48e/exercises/"


class Move(NamedTuple):
    id: str
    place: str          # gym | dumbbells | bodyweight
    level: int          # 1 beginner, 2 intermediate, 3 experienced
    avoid: tuple = ()   # spine overhead knee supine prone impact brace shoulder wrist balance


def _m(id, place, level, avoid=""):
    return Move(id, place, level, tuple(avoid.split()))


# Best first. The plan takes the first suitable ones and offers the rest as swaps.
POOL: dict[str, list[Move]] = {
    "chest_press": [
        _m("Leverage_Chest_Press", "gym", 1), _m("Machine_Bench_Press", "gym", 1),
        _m("Barbell_Bench_Press_-_Medium_Grip", "gym", 2, "supine brace shoulder"),
        _m("Smith_Machine_Bench_Press", "gym", 2, "supine shoulder"), _m("Dumbbell_Bench_Press", "dumbbells", 1, "supine"),
        _m("Incline_Push-Up", "bodyweight", 1, "wrist"), _m("Pushups", "bodyweight", 2, "wrist prone")],
    "chest_incline": [
        _m("Leverage_Incline_Chest_Press", "gym", 1), _m("Smith_Machine_Incline_Bench_Press", "gym", 2, "shoulder"),
        _m("Incline_Dumbbell_Press", "dumbbells", 1, "shoulder"), _m("Barbell_Incline_Bench_Press_-_Medium_Grip", "gym", 3, "brace shoulder"),
        _m("Incline_Push-Up_Wide", "bodyweight", 1, "wrist"), _m("Decline_Push-Up", "bodyweight", 3, "wrist prone")],
    "chest_fly": [
        _m("Butterfly", "gym", 1), _m("Cable_Crossover", "gym", 2, "shoulder"), _m("Dumbbell_Flyes", "dumbbells", 1, "supine shoulder"),
        _m("Push-Up_Wide", "bodyweight", 2, "wrist prone")],
    "pull_down": [
        _m("Wide-Grip_Lat_Pulldown", "gym", 1), _m("Close-Grip_Front_Lat_Pulldown", "gym", 1), _m("Underhand_Cable_Pulldowns", "gym", 1),
        _m("Straight-Arm_Pulldown", "gym", 2), _m("One-Arm_Dumbbell_Row", "dumbbells", 1),
        _m("Chin-Up", "gym", 3, "shoulder"), _m("Superman", "bodyweight", 1, "prone")],
    "row": [
        _m("Seated_Cable_Rows", "gym", 1), _m("Leverage_Iso_Row", "gym", 1), _m("Leverage_High_Row", "gym", 1),
        _m("Dumbbell_Incline_Row", "dumbbells", 1), _m("Bent_Over_Two-Dumbbell_Row", "dumbbells", 2, "spine"),
        _m("Bent_Over_Barbell_Row", "gym", 3, "spine brace"), _m("Inverted_Row", "gym", 2), _m("Superman", "bodyweight", 1, "prone")],
    "shoulder_press": [
        _m("Machine_Shoulder_Military_Press", "gym", 1, "overhead"), _m("Leverage_Shoulder_Press", "gym", 1, "overhead"),
        _m("Seated_Dumbbell_Press", "dumbbells", 1, "overhead"), _m("Standing_Military_Press", "gym", 3, "overhead spine brace"),
        _m("Front_Dumbbell_Raise", "dumbbells", 1), _m("Arm_Circles", "bodyweight", 1)],
    "shoulder_side": [
        _m("Side_Lateral_Raise", "dumbbells", 1), _m("Cable_Seated_Lateral_Raise", "gym", 1),
        _m("Seated_Side_Lateral_Raise", "dumbbells", 1), _m("Arm_Circles", "bodyweight", 1)],
    "shoulder_rear": [
        _m("Reverse_Machine_Flyes", "gym", 1), _m("Face_Pull", "gym", 1), _m("Reverse_Flyes", "dumbbells", 1, "prone"),
        _m("Shoulder_Circles", "bodyweight", 1)],
    "triceps": [
        _m("Triceps_Pushdown", "gym", 1), _m("Triceps_Pushdown_-_Rope_Attachment", "gym", 1), _m("Machine_Triceps_Extension", "gym", 1),
        _m("Dip_Machine", "gym", 2, "shoulder"), _m("Cable_Rope_Overhead_Triceps_Extension", "gym", 2, "overhead"),
        _m("Tricep_Dumbbell_Kickback", "dumbbells", 1), _m("Standing_Dumbbell_Triceps_Extension", "dumbbells", 2, "overhead"),
        _m("Incline_Push-Up_Close-Grip", "bodyweight", 1, "wrist"), _m("Bench_Dips", "bodyweight", 2, "shoulder wrist")],
    "biceps": [
        _m("Machine_Bicep_Curl", "gym", 1), _m("Standing_Biceps_Cable_Curl", "gym", 1), _m("Machine_Preacher_Curls", "gym", 1),
        _m("Cable_Hammer_Curls_-_Rope_Attachment", "gym", 1), _m("Barbell_Curl", "gym", 2), _m("Dumbbell_Bicep_Curl", "dumbbells", 1),
        _m("Hammer_Curls", "dumbbells", 1), _m("Incline_Dumbbell_Curl", "dumbbells", 2)],
    "squat": [
        _m("Leg_Press", "gym", 1, "knee"), _m("Smith_Machine_Squat", "gym", 2, "knee spine"), _m("Hack_Squat", "gym", 2, "knee"),
        _m("Barbell_Squat", "gym", 3, "knee spine brace"), _m("Dumbbell_Squat", "dumbbells", 1, "knee"),
        _m("Bodyweight_Squat", "bodyweight", 1, "knee"), _m("Butt_Lift_Bridge", "bodyweight", 1, "supine")],
    "lunge": [
        _m("Split_Squat_with_Dumbbells", "dumbbells", 1, "knee balance"), _m("Dumbbell_Lunges", "dumbbells", 2, "knee balance"),
        _m("Smith_Single-Leg_Split_Squat", "gym", 2, "knee"), _m("Bodyweight_Walking_Lunge", "bodyweight", 2, "knee balance"),
        _m("Step-up_with_Knee_Raise", "bodyweight", 1, "knee balance"), _m("Side_Leg_Raises", "bodyweight", 1)],
    "knee_extension": [_m("Leg_Extensions", "gym", 1, "knee"), _m("Single-Leg_Leg_Extension", "gym", 1, "knee")],
    "leg_curl": [
        _m("Seated_Leg_Curl", "gym", 1), _m("Lying_Leg_Curls", "gym", 1, "prone"), _m("Standing_Leg_Curl", "gym", 1),
        _m("Stiff-Legged_Dumbbell_Deadlift", "dumbbells", 2, "spine"), _m("Single_Leg_Glute_Bridge", "bodyweight", 2, "supine"),
        _m("Butt_Lift_Bridge", "bodyweight", 1, "supine")],
    "hip": [
        _m("Pull_Through", "gym", 2, "spine"), _m("Thigh_Abductor", "gym", 1), _m("Thigh_Adductor", "gym", 1),
        _m("Romanian_Deadlift", "gym", 3, "spine brace"), _m("Butt_Lift_Bridge", "bodyweight", 1, "supine"),
        _m("Glute_Kickback", "bodyweight", 1, "wrist"), _m("Rear_Leg_Raises", "bodyweight", 1)],
    "calves": [
        _m("Seated_Calf_Raise", "gym", 1), _m("Standing_Calf_Raises", "gym", 1, "spine"), _m("Calf_Press_On_The_Leg_Press_Machine", "gym", 1),
        _m("Dumbbell_Seated_One-Leg_Calf_Raise", "dumbbells", 1)],
    "abs": [
        _m("Dead_Bug", "bodyweight", 1, "supine"), _m("Plank", "bodyweight", 1, "prone wrist brace"), _m("Pallof_Press", "gym", 1),
        _m("Crunches", "bodyweight", 1, "supine spine"), _m("Cable_Crunch", "gym", 2, "spine"), _m("Reverse_Crunch", "bodyweight", 2, "supine spine"),
        _m("Side_Bridge", "bodyweight", 2, "shoulder"), _m("Ab_Crunch_Machine", "gym", 2, "spine"), _m("Stomach_Vacuum", "bodyweight", 1)],
    "lower_back": [_m("Superman", "bodyweight", 1, "prone"), _m("Hyperextensions_Back_Extensions", "gym", 2, "spine"), _m("Cat_Stretch", "bodyweight", 1)],
    "cardio": [
        _m("Walking_Treadmill", "gym", 1), _m("Bicycling_Stationary", "gym", 1), _m("Recumbent_Bike", "gym", 1),
        _m("Elliptical_Trainer", "gym", 1), _m("Rowing_Stationary", "gym", 2, "spine"), _m("Stairmaster", "gym", 2, "knee"),
        _m("Jogging_Treadmill", "gym", 2, "impact knee"), _m("Trail_Running_Walking", "bodyweight", 1), _m("Trail_Running_Walking", "dumbbells", 1)],
}
TIMED = {"Plank", "Side_Bridge", "Stomach_Vacuum", "Cat_Stretch", "Arm_Circles", "Shoulder_Circles"}
PER_SIDE = {"One-Arm_Dumbbell_Row", "Split_Squat_with_Dumbbells", "Dumbbell_Lunges", "Smith_Single-Leg_Split_Squat", "Single-Leg_Leg_Extension",
            "Standing_Leg_Curl", "Single_Leg_Glute_Bridge", "Side_Leg_Raises", "Rear_Leg_Raises", "Glute_Kickback", "Dumbbell_Seated_One-Leg_Calf_Raise",
            "Side_Bridge", "Step-up_with_Knee_Raise", "Bodyweight_Walking_Lunge", "Pallof_Press", "Dead_Bug"}
STRETCHES = {"chest": "Chest_And_Front_Of_Shoulder_Stretch", "back": "Childs_Pose", "legs": "Seated_Floor_Hamstring_Stretch", "shoulders": "Shoulder_Stretch",
             "arms": "Triceps_Stretch", "abs": "Cat_Stretch", "full": "Worlds_Greatest_Stretch"}
WARMUPS = {"upper": ["Arm_Circles", "Shoulder_Circles"], "lower": ["Standing_Hip_Circles", "Knee_Circles"]}


class Machine(NamedTuple):
    key: str
    name: str
    also: tuple          # what people call it
    trains: str
    why: str
    setup: str
    use: str
    mistake: str
    exercises: tuple


MACHINES = [Machine(*m) for m in (
    ("chest_press", "Chest press machine", ("chest machine", "bench press machine", "hammer strength chest"), "Chest, front shoulders, triceps",
     "The safest way to learn a pressing movement, because the path is fixed and nothing can fall on you.",
     "Set the seat so the handles are level with the middle of your chest. Back and head stay on the pad.",
     "Push out while breathing out, stop just before the elbows lock, come back slowly for 2 to 3 seconds.",
     "Seat too low, which puts the strain on the shoulders.", ("Leverage_Chest_Press", "Machine_Bench_Press", "Leverage_Incline_Chest_Press")),
    ("pec_deck", "Pec deck (butterfly)", ("butterfly machine", "fly machine", "pec fly"), "Chest",
     "Works the chest without tiring the triceps first.", "Set the seat so your elbows are at shoulder height.",
     "Bring the arms together as if hugging a tree, squeeze for one second, open slowly.", "Opening too far behind the body, which strains the shoulder.", ("Butterfly",)),
    ("lat_pulldown", "Lat pulldown", ("pulldown machine", "lat machine", "back machine"), "Back (lats), biceps",
     "Builds a wider back and prepares you for pull-ups.", "Lock your knees under the pad. Hold the bar a little wider than your shoulders.",
     "Pull the bar to the top of your chest, elbows down and back. Let it rise slowly.", "Leaning far back and swinging, or pulling behind the neck.",
     ("Wide-Grip_Lat_Pulldown", "Close-Grip_Front_Lat_Pulldown", "Underhand_Cable_Pulldowns")),
    ("seated_row", "Seated cable row", ("rowing cable", "cable row", "row machine"), "Middle back, biceps",
     "Improves posture and back thickness.", "Feet on the plate, knees slightly bent, back straight.",
     "Pull the handle to your stomach, squeeze the shoulder blades, return slowly.", "Rounding the back or rocking to move the weight.",
     ("Seated_Cable_Rows", "Leverage_Iso_Row", "Leverage_High_Row")),
    ("shoulder_press", "Shoulder press machine", ("military press machine", "overhead press machine"), "Shoulders, triceps",
     "Trains the shoulders with your back supported.", "Set the seat so the handles start at ear height.",
     "Press up without locking the elbows, lower slowly.", "Arching the lower back because the weight is too heavy.",
     ("Machine_Shoulder_Military_Press", "Leverage_Shoulder_Press")),
    ("rear_delt", "Reverse fly machine", ("rear delt machine", "reverse pec deck"), "Rear shoulders, upper back",
     "Balances all the pressing work and helps rounded shoulders.", "Sit facing the pad, handles at shoulder height.",
     "Open the arms wide with soft elbows, pause, return slowly.", "Using too much weight and shrugging.", ("Reverse_Machine_Flyes",)),
    ("cable", "Cable machine (crossover)", ("cable crossover", "pulley machine", "cable pulley"), "Whole body: chest, shoulders, arms, abs",
     "One machine for dozens of exercises. The cable pulls evenly all the way.", "Slide the pulley to the height you need and choose a rope, bar or handle.",
     "Stand steady, move only the working joint, control the way back.", "Standing too close, so the weight rests between repetitions.",
     ("Triceps_Pushdown", "Standing_Biceps_Cable_Curl", "Face_Pull", "Cable_Crossover", "Pallof_Press")),
    ("triceps_machine", "Triceps extension machine", ("tricep machine",), "Triceps", "Isolates the back of the arm with a steady elbow.",
     "Set the seat so your upper arms rest flat on the pad.", "Straighten the arms, pause, bend slowly.", "Lifting the elbows off the pad.", ("Machine_Triceps_Extension",)),
    ("dip", "Assisted dip machine", ("dip machine", "dips"), "Triceps, chest", "Lets you do dips with less than your body weight.",
     "Choose the help weight: more weight means it is easier.", "Lower until the elbows are at 90 degrees, push up.", "Going too low, which strains the shoulder.", ("Dip_Machine",)),
    ("biceps_machine", "Biceps curl machine (preacher)", ("bicep machine", "preacher curl", "curl machine"), "Biceps", "Stops you from swinging the weight.",
     "Arms flat on the pad, elbows in line with the machine's joint.", "Curl up, squeeze, lower fully for 3 seconds.", "Dropping the weight at the bottom.",
     ("Machine_Bicep_Curl", "Machine_Preacher_Curls")),
    ("leg_press", "Leg press", ("leg press machine",), "Thighs, glutes", "Strong leg training without loading the spine.",
     "Back and hips flat on the seat. Feet shoulder-width in the middle of the plate.", "Lower until the knees are near 90 degrees, push through the heels.",
     "Locking the knees, or going so low that the hips lift.", ("Leg_Press", "Calf_Press_On_The_Leg_Press_Machine")),
    ("hack_squat", "Hack squat machine", ("hack squat",), "Thighs, glutes", "A squat with the back supported.", "Shoulders under the pads, feet slightly forward.",
     "Lower slowly, push through the whole foot.", "Knees falling inwards.", ("Hack_Squat",)),
    ("smith", "Smith machine", ("smith",), "Legs, chest, shoulders", "A bar on rails with safety hooks, useful when you train alone.",
     "Set the safety stops just below your lowest position.", "Turn the wrists to unhook, move slowly, hook again at the end.",
     "Forgetting the safety stops.", ("Smith_Machine_Squat", "Smith_Machine_Bench_Press", "Smith_Machine_Incline_Bench_Press")),
    ("leg_extension", "Leg extension", ("leg extension machine", "quad machine"), "Front of the thigh", "Isolates the thigh muscle.",
     "Knee joint in line with the machine's joint, pad just above the ankle.", "Straighten the legs, pause, lower for 3 seconds.", "Kicking the weight up quickly.", ("Leg_Extensions",)),
    ("leg_curl", "Leg curl", ("hamstring machine", "leg curl machine"), "Back of the thigh", "Protects the knee by balancing the front of the thigh.",
     "Pad just above the heel, knees in line with the machine's joint.", "Bend the knees fully, return slowly.", "Lifting the hips.", ("Seated_Leg_Curl", "Lying_Leg_Curls")),
    ("hip", "Hip abductor and adductor", ("thigh machine", "inner thigh machine", "outer thigh machine", "abductor"), "Outer hips, inner thighs", "Supports the knees and hips.",
     "Sit tall with your back on the pad.", "Open or close the legs slowly, pause at the end.", "Bouncing. It also does not remove fat from only the thighs.", ("Thigh_Abductor", "Thigh_Adductor")),
    ("calf", "Calf raise machine", ("calf machine",), "Calves", "Stronger ankles and lower legs.", "Balls of the feet on the edge, pad on the knees or shoulders.",
     "Rise as high as you can, pause, lower until you feel a stretch.", "Small fast bounces.", ("Seated_Calf_Raise", "Standing_Calf_Raises")),
    ("ab_machine", "Ab crunch machine", ("abs machine", "ab machine"), "Abs", "Adds weight to a crunch.", "Choose a light weight and hold the handles loosely.",
     "Curl the ribs towards the hips, return slowly.", "Pulling with the arms.", ("Ab_Crunch_Machine",)),
    ("back_extension", "Back extension bench", ("hyperextension", "roman chair"), "Lower back, glutes", "Strengthens the lower back.", "Hip pad just below the hip bones, heels locked.",
     "Lower with a straight back, rise until the body is in one line.", "Rising too far and arching.", ("Hyperextensions_Back_Extensions",)),
    ("treadmill", "Treadmill", ("running machine", "walking machine"), "Heart and lungs, legs", "Easy to control speed and slope. Walking uphill is kind to the knees.",
     "Clip on the safety key and start at walking speed.", "Walk tall without holding the rails. You should be able to talk in short sentences.", "Holding the rails, which hides how hard it is.",
     ("Walking_Treadmill", "Jogging_Treadmill")),
    ("bike", "Exercise bike", ("stationary bike", "cycling machine", "spin bike", "cycle machine"), "Heart and lungs, thighs", "No impact, good for knee pain or extra weight.",
     "Seat at hip height, so the knee stays slightly bent at the bottom.", "Pedal smoothly, 70 to 90 turns a minute.", "Seat too low, which hurts the knees.", ("Bicycling_Stationary", "Recumbent_Bike")),
    ("elliptical", "Elliptical (cross trainer)", ("cross trainer", "elliptical machine"), "Heart and lungs, whole body", "Like running without the impact.",
     "Stand tall, whole foot on the pedal.", "Push and pull the handles evenly.", "Leaning on the handles.", ("Elliptical_Trainer",)),
    ("rower", "Rowing machine", ("rower", "rowing"), "Back, legs, heart and lungs", "Uses most of the body at once.", "Strap over the widest part of the foot.",
     "Push with the legs first, then lean back, then pull. Return in the opposite order.", "Pulling with a rounded back.", ("Rowing_Stationary",)),
    ("stairs", "Stair climber", ("stairmaster", "stair machine", "step mill"), "Glutes, thighs, heart and lungs", "Burns a lot of energy in a short time.",
     "Start at a slow level, whole foot on the step.", "Stand upright with light hands on the rail.", "Hanging on the rails.", ("Stairmaster",)),
)]


@lru_cache(maxsize=1)
def library() -> dict[str, dict]:
    return {e["id"]: e for e in json.loads((BACKEND_DIR / "data" / "exercises.json").read_text(encoding="utf-8"))}


_MACHINE_OF = {e: m for m in reversed(MACHINES) for e in m.exercises}


def describe(exercise_id: str) -> dict:
    """Everything the app shows about one exercise."""
    e, machine = library()[exercise_id], _MACHINE_OF.get(exercise_id)
    return {"id": e["id"], "name": e["name"], "equipment": e["equipment"], "level": e["level"],
            "muscles": e["primaryMuscles"], "also_works": e["secondaryMuscles"], "steps": e["instructions"],
            "images": [IMAGES + i for i in e["images"]], "machine": machine and machine.key,
            "video_search": "https://www.youtube.com/results?search_query=" + "+".join(f"how to do {e['name']}".replace("&", "and").split())}


def describe_machine(m: Machine) -> dict:
    return {**m._asdict(), "images": describe(m.exercises[0])["images"],
            "exercises": [{"id": e, "name": library()[e]["name"]} for e in m.exercises]}
