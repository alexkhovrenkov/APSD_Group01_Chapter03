import geom_core as gc


def test_yaw_only_difference_is_duplicate():
    a = gc.compose_rotation([("x", 90)])
    b = gc.compose_rotation([("x", 90), ("z", 90)])
    c = gc.compose_rotation([("x", 90), ("z", 270)])
    assert gc.yaw_equivalent(a, b) and gc.yaw_equivalent(a, c)


def test_different_up_vectors_are_not_duplicates():
    assert not gc.yaw_equivalent(gc.compose_rotation([("x", 90)]), gc.compose_rotation([("y", 90)]))
    assert not gc.yaw_equivalent(gc.compose_rotation([("x", 90), ("y", 90)]),
                                 gc.compose_rotation([("y", 90), ("x", 90)]))


def test_same_orientation_from_different_sequences():
    # Rotate X twice == Rotate Y twice then Z twice (both flip the part upside down, yaw differs)
    a = gc.compose_rotation([("x", 180)])
    b = gc.compose_rotation([("y", 180)])
    assert gc.yaw_equivalent(a, b)


def test_mirror_equivalence_requires_symmetry_plane():
    a = gc.compose_rotation([("x", 90)])
    b = gc.compose_rotation([("x", -90)])
    assert not gc.yaw_equivalent(a, b)
    assert gc.mirror_equivalent(a, b, [[0, 1, 0]]) == [[0.0, 1.0, 0.0]]
    assert gc.mirror_equivalent(a, b, [[1, 0, 0]]) == []
    assert gc.mirror_equivalent(a, b, []) == []
