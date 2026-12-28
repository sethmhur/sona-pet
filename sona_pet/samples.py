"""Sample lessons for Sona Pet, all new content written for this project.

The sounds are tones made with the wave module and the pictures are
hand-written SVG drawings. Nothing here comes from APH lessons.
"""

import math
import os
import struct
import wave

from .models import DEFAULT_PROMPTS

SAMPLE_IDS = ("sample-spelling", "sample-listening",
              "sample-shapes", "sample-computer")


def _tone_bytes(freq, seconds=1.0, rate=22050):
    frames = []
    count = int(seconds * rate)
    for pos in range(count):
        env = min(pos, count - pos) / (rate * 0.05)
        env = min(1.0, env)
        value = math.sin(2 * math.pi * freq * pos / rate) * env
        frames.append(struct.pack("<h", int(value * 16000)))
    return b"".join(frames)


def write_tone(path, freq):
    """Write a one second sine tone WAV file. Returns the file name."""
    data = _tone_bytes(freq)
    with wave.open(path, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(22050)
        handle.writeframes(data)
    return os.path.basename(path)


CIRCLE_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240">
<rect width="240" height="240" fill="white"/>
<circle cx="120" cy="120" r="90" fill="none" stroke="black" stroke-width="10"/>
</svg>
"""

SQUARE_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240">
<rect width="240" height="240" fill="white"/>
<rect x="30" y="30" width="180" height="180" fill="none" stroke="black" stroke-width="10"/>
</svg>
"""

TRIANGLE_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240">
<rect width="240" height="240" fill="white"/>
<polygon points="120,25 215,205 25,205" fill="none" stroke="black" stroke-width="10"/>
</svg>
"""


def write_svg(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return os.path.basename(path)


def _base(test_id, title, description, presentation, sequence, **extra):
    test = {
        "id": test_id,
        "title": title,
        "description": description,
        "presentation": presentation,
        "sequence": sequence,
        "pool_count": None,
        "time_limit": None,
        "tries": 3,
        "repeat_seconds": 40,
        "prompts": dict(DEFAULT_PROMPTS),
        "teacher_email": "",
        "password_hash": "",
        "questions": [],
    }
    test.update(extra)
    return test


def spelling_sample():
    test = _base(
        "sample-spelling", "First Spelling Practice",
        "Type the missing word in each sentence. Spelling counts, "
        "but big or small letters do not matter.",
        "drill", "normal")
    words = [
        ("The ___ is hot in the sky.", ["sun"]),
        ("The ___ says meow.", ["cat"]),
        ("A ___ can swim.", ["fish"]),
        ("The little ___ can fly.", ["bird"]),
        ("I read a ___ at bedtime.", ["book"]),
    ]
    for sentence, accepted in words:
        test["questions"].append({
            "text": sentence, "type": "fill_blank", "weight": 1,
            "accepted": accepted, "explanation": "",
            "image": "", "image_alt": "", "audio": "",
        })
    return test


def listening_sample(media):
    test = _base(
        "sample-listening", "Listening: High or Low",
        "Play each tone, then answer. A high tone sounds thin and "
        "squeaky. A low tone sounds deep and rumbly.",
        "drill", "normal")
    high = media("high-tone.wav")
    low = media("low-tone.wav")
    test["questions"].append({
        "text": "This is a high tone. Play it and remember the sound.",
        "type": "information", "weight": 1, "explanation": "",
        "image": "", "image_alt": "", "audio": high,
    })
    test["questions"].append({
        "text": "This is a low tone. Play it and compare.",
        "type": "information", "weight": 1, "explanation": "",
        "image": "", "image_alt": "", "audio": low,
    })
    for number, (name, is_high) in enumerate(
            [("first", True), ("second", False), ("third", True),
             ("fourth", False)], start=1):
        test["questions"].append({
            "text": "Play the %s tone. Is it high?" % name,
            "type": "true_false", "weight": 1, "correct_bool": is_high,
            "explanation": "The %s tone is %s." % (
                name, "high" if is_high else "low"),
            "image": "", "image_alt": "",
            "audio": high if is_high else low,
        })
    return test


def shapes_sample(media):
    test = _base(
        "sample-shapes", "Shapes",
        "Look at each picture and pick its name. This is a test, so "
        "you get no feedback until you grade it.",
        "test", "normal")
    circle = media("circle.svg")
    square = media("square.svg")
    triangle = media("triangle.svg")
    names = ["Circle", "Square", "Triangle"]
    for pos, (name, picture) in enumerate(
            [("Circle", circle), ("Square", square),
             ("Triangle", triangle)]):
        test["questions"].append({
            "text": "Which shape is shown in the picture?",
            "type": "choice_letter", "weight": 1,
            "choices": list(names), "correct_index": pos,
            "explanation": "The picture shows a %s." % name.lower(),
            "image": picture, "image_alt": "A black %s on white." % name,
            "audio": "",
        })
    test["questions"].append({
        "text": "A triangle has three sides.",
        "type": "true_false", "weight": 1, "correct_bool": True,
        "explanation": "Tri means three.",
        "image": triangle, "image_alt": "A black triangle on white.",
        "audio": "",
    })
    return test


def computer_sample():
    test = _base(
        "sample-computer", "Computer Basics",
        "A practice quiz about using a computer. Questions come in "
        "random order, four out of six each time.",
        "drill", "random", pool_count=4)
    test["questions"].append({
        "text": "The keyboard is used to type words.",
        "type": "true_false", "weight": 1, "correct_bool": True,
        "explanation": "Keys type letters, numbers, and symbols.",
        "image": "", "image_alt": "", "audio": "",
    })
    test["questions"].append({
        "text": "Which key usually confirms what you typed?",
        "type": "choice_number", "weight": 1,
        "choices": ["Enter", "Shift", "Caps Lock"],
        "correct_index": 0,
        "explanation": "Enter sends or confirms.",
        "image": "", "image_alt": "", "audio": "",
    })
    test["questions"].append({
        "text": "Match each key with what it does.",
        "type": "matching_letter", "weight": 2,
        "prompts": ["Escape", "Tab", "Backspace"],
        "match_choices": ["Moves to the next field",
                          "Erases left", "Cancels or closes"],
        "correct_map": [2, 0, 1],
        "explanation": "Escape cancels, Tab moves on, Backspace erases.",
        "image": "", "image_alt": "", "audio": "",
    })
    test["questions"].append({
        "text": "A screen reader ___ what is on the screen.",
        "type": "fill_blank", "weight": 1,
        "accepted": ["reads", "speaks", "says", "reads aloud"],
        "explanation": "It reads the screen aloud.",
        "image": "", "image_alt": "", "audio": "",
    })
    test["questions"].append({
        "text": "Headphones make the computer faster.",
        "type": "true_false", "weight": 1, "correct_bool": False,
        "explanation": "Headphones only change how you hear it.",
        "image": "", "image_alt": "", "audio": "",
    })
    test["questions"].append({
        "text": "What do you like to do on a computer? Write a sentence.",
        "type": "essay", "weight": 1,
        "explanation": "Your teacher reads this answer.",
        "image": "", "image_alt": "", "audio": "",
    })
    return test


def ensure_samples(store):
    """Create missing sample lessons and their media files."""
    existing = {t.get("id") for t in store.list_tests()}
    if "sample-spelling" not in existing:
        store.save_test(spelling_sample())
    if "sample-listening" not in existing:
        folder = store.media_folder("sample-listening")
        def media(name):
            return name
        write_tone(os.path.join(folder, "high-tone.wav"), 880.0)
        write_tone(os.path.join(folder, "low-tone.wav"), 220.0)
        store.save_test(listening_sample(media))
    if "sample-shapes" not in existing:
        folder = store.media_folder("sample-shapes")
        def media(name):
            return name
        write_svg(os.path.join(folder, "circle.svg"), CIRCLE_SVG)
        write_svg(os.path.join(folder, "square.svg"), SQUARE_SVG)
        write_svg(os.path.join(folder, "triangle.svg"), TRIANGLE_SVG)
        store.save_test(shapes_sample(media))
    if "sample-computer" not in existing:
        store.save_test(computer_sample())
