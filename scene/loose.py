"""Which objects can be moved by hand. They are left out of the saved picture and drawn live."""
import layout as L

NAMES = ("mug", "pen", "calculator", "pad_pink", "pad_yellow", "pad_blue", "eraser", "beads", "glasses", "notebook", "tablet", "robot")


def part_of(o):
    """The movable thing this Blender object belongs to, or None."""
    n = o.name.split(".")[0]
    head = n.split("_")[0]
    if head in ("mug", "tea") and n != "tea_glass":
        return "mug"
    if head in ("pen", "calculator", "eraser", "glasses", "robot"):
        return head
    if head in ("leather", "fountain") and n != "leather":
        return "notebook"
    if head in ("bead", "tassel"):
        return "beads"
    if head in ("tablet", "stylus"):
        return "tablet"
    if head == "pad":
        return o.data.materials[0].name
    if n == "digit" and o.data.materials[0].name == "ink":  # the numbers on the calculator, not those of the multimeter
        (cx, cy, _), (sx, sy, _) = L.ITEMS["calculator"].center, L.ITEMS["calculator"].size
        v = o.data.vertices[0].co
        if abs(v.x - cx) < sx * 0.7 and abs(v.y - cy) < sy * 0.7:
            return "calculator"
    return None
