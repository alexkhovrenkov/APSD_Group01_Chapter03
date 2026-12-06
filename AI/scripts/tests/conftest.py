import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def box(x0, y0, z0, x1, y1, z1):
    """Closed, outward-wound axis-aligned box as (12, 3, 3) triangles."""
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
         (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return v[np.array(f)]


def wedge(angle_from_vertical_deg, w=10.0, h=10.0):
    """Prism whose sloped face leans `angle` from vertical and faces DOWN.
    Cross-section in XZ: (0,0) (b,0)... built as an overhanging ramp standing
    on a vertical wall at x = 0: points (0,0), (0,h), (d,h) with d = h*tan(angle)."""
    d = h * np.tan(np.radians(angle_from_vertical_deg))
    p = np.array([[0, 0], [0, h], [d, h]], float)  # x, z (counter-clockwise seen from -y)
    tri = []
    a = [np.array([x, 0.0, z]) for x, z in p]
    b = [np.array([x, w, z]) for x, z in p]
    tri.append([a[0], a[2], a[1]])        # y = 0 face, normal -y
    tri.append([b[0], b[1], b[2]])        # y = w face, normal +y
    for i in range(3):
        j = (i + 1) % 3
        tri.append([a[i], a[j], b[j]])
        tri.append([a[i], b[j], b[i]])
    t = np.array(tri)
    import geom_core as gc
    if gc.signed_volume(t) < 0:
        t = t[:, ::-1]
    return t


@pytest.fixture
def cube():
    return box(0, 0, 0, 10, 10, 10)
