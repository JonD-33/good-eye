"""What the Learn tab says about each way of framing a photo, with the points Good Eye gives for it."""
from .grading import COMPOSITION_FINDS, PLACEMENT

TOPICS = [
    dict(key="golden-spiral", tab="Golden spiral", title="Golden spiral", also="Also called the Fibonacci spiral",
         points=PLACEMENT["golden"][1],
         text=["The golden spiral comes from the Fibonacci numbers: 1, 1, 2, 3, 5, 8, 13. Each number is the two "
               "before it added up, and squares that size fit together, and the curve that joins them winds into one point.",
               "Put your subject on that point, like the palm tree here, and the eye follows the curve straight to it. "
               "Many photographers frame this way."],
         tip="Place the subject a little off center, about where the curve ends, with open space on the other side."),
    dict(key="rule-of-thirds", tab="Rule of thirds", title="Rule of thirds", also="The easiest framing rule to start with",
         points=PLACEMENT["thirds"][1],
         text=["Picture two lines across the photo and two lines down, cutting it into nine equal boxes. The four "
               "spots where the lines cross are where the eye looks first.",
               "Put your subject on one of those spots, like the balloon here, and a horizon on one of the lines, "
               "not across the middle."],
         tip="Turn on the grid in your phone camera, then line the subject up with a crossing point."),
    dict(key="leading-lines", tab="Leading lines", title="Leading lines", also="Lines that walk the eye into the photo",
         points=COMPOSITION_FINDS["Leading lines"],
         text=["Roads, rails, fences, rivers and paths all make lines. When they run from the front of the photo "
               "toward the back, the eye follows them, and the photo feels deep instead of flat.",
               "The best spot is where the lines meet, so put something worth seeing there, like the mountains here."],
         tip="Stand in the middle of a path or road and hold the camera low, so the lines start at the bottom corners."),
    dict(key="symmetry", tab="Symmetry", title="Symmetry", also="Both halves match like a mirror",
         points=COMPOSITION_FINDS["Symmetry"],
         text=["A photo is symmetric when its left half and right half match, like a building seen straight on or "
               "a scene reflected in still water.",
               "Symmetry is the one time the subject belongs right in the middle. It feels calm, neat and strong."],
         tip="Stand right in front of the center and keep the camera straight, so the middle line runs down the photo."),
    dict(key="diagonals", tab="Diagonals", title="Diagonal lines", also="Lines that run corner to corner",
         points=COMPOSITION_FINDS["Diagonal lines"],
         text=["Straight up and across lines feel still. Lines that slant from one corner toward the other feel like "
               "they're moving, so they add energy to a photo.",
               "Stairs, hillsides, roofs, bridges and shadows all make good diagonals."],
         tip="Tilt your body, not the horizon: step to one side until a line runs from a bottom corner to a top corner."),
    dict(key="level-horizon", tab="Level horizon", title="Level horizon", also="A straight line where land or sea meets the sky",
         points=COMPOSITION_FINDS["Level horizon"],
         text=["A tilted horizon makes a photo look like it's sliding downhill. Even a small tilt is easy to notice "
               "over the sea or a flat field.",
               "Keep it level, and place it on the top or bottom third line instead of across the middle."],
         tip="Turn on your camera's level or grid, and line the horizon up with one of the lines before you shoot. "
             "Good Eye also straightens small tilts for you."),
    dict(key="frame-in-a-frame", tab="Frame in a frame", title="Frame within a frame",
         also="Shoot through a doorway, window or arch",
         points=COMPOSITION_FINDS["Natural frame"],
         text=["Something close to you, like an arch, a window, trees or a doorway, can make a second frame around "
               "the scene inside the photo.",
               "It points the eye at what's inside and adds depth, because the frame is near and the view is far."],
         tip="Step back until the opening is inside your photo, with a little of the frame showing on each side."),
    dict(key="fill-the-frame", tab="Fill the frame", title="Fill the frame", also="Get close, so the subject is the whole photo",
         points=COMPOSITION_FINDS["Subject fills the frame"],
         text=["When the subject fills the photo, there's nothing else to look at, and you see details you'd miss "
               "from far away.",
               "It works well for flowers, food, faces and anything with a pattern or texture."],
         tip="Walk closer before you zoom. Zooming in on a phone often makes the photo less sharp."),
]
