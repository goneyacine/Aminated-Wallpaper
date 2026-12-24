"""Collects thousands of small pieces per material, so a detailed town stays a handful of objects."""
import math

from mathutils import Vector

from shapes import add


class Builder:
    def __init__(self, name):
        self.name, self.bags = name, {}

    def push(self, mat, points, faces, uvs=None):
        verts, polys, coords = self.bags.setdefault(mat, ([], [], []))
        k = len(verts)
        verts.extend(tuple(p) for p in points)
        polys.extend(tuple(i + k for i in f) for f in faces)
        coords.extend(uvs or [(0.0, 0.0)] * len(points))

    def quad(self, mat, points, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        self.push(mat, points, [(0, 1, 2, 3)], list(uv))

    def poly(self, mat, points):
        self.push(mat, points, [tuple(range(len(points)))])

    def box(self, mat, at, lo, hi):
        p = [at(a, b, c) for c in (lo[2], hi[2]) for a, b in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]
        self.push(mat, p, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)])

    def rod(self, mat, a, b, r, r2=None, sides=8):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))).normalized()
        v, r2 = d.cross(u), r if r2 is None else r2
        ring = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)) for i in range(sides)]
        p = [a + (u * c + v * s) * r for c, s in ring] + [b + (u * c + v * s) * r2 for c, s in ring]
        self.push(mat, p, [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)] + [tuple(range(sides))[::-1], tuple(range(sides, 2 * sides))])

    def ball(self, mat, c, r, squash=1.0, n=8):
        c, p, f = Vector(c), [], []
        for j in range(n + 1):
            e = math.pi * j / n - math.pi / 2
            for i in range(n):
                a = 2 * math.pi * i / n
                p.append(c + Vector((r * math.cos(e) * math.cos(a), r * math.cos(e) * math.sin(a), r * squash * math.sin(e))))
        for j in range(n):
            for i in range(n):
                f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
        self.push(mat, p, f)

    def leaves(self, mat, rng, where, count, size, squash=0.8):
        """A cloud of leaf shapes. `where` returns a random point."""
        one = [(0.5, 0), (1, 0.4), (0.5, 1), (0, 0.4)]
        for _ in range(count):
            p = Vector(where())
            o = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(-0.3, squash))).normalized()
            a = o.cross(Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))).normalized()
            s = size * rng.uniform(0.7, 1.35)
            self.push(mat, [p - o * s, p + a * s * 0.6, p + o * s, p - a * s * 0.6], [(0, 1, 2, 3)], one)

    def finish(self, smooth=()):
        made = []
        for mat, (verts, polys, coords) in self.bags.items():
            made.append(add(f"{self.name}_{mat}", verts, polys, mat, uvs=coords, smooth=mat in smooth))
        self.bags = {}
        return made
