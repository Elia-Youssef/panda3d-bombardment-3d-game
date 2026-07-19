"""Pure launch, trajectory, and swept-collision helpers."""

from panda3d.core import Point3, Vec3


def clamp(value, lower, upper):
    if value < lower:
        return lower
    if value > upper:
        return upper
    return value


def launch_speed(power, speed_minimum, speed_maximum, charge_maximum=1.0):
    bounded_power = clamp(power, 0.0, charge_maximum)
    return speed_minimum + (speed_maximum - speed_minimum) * bounded_power


def point_aabb_distance_squared(point, center, half):
    """Return squared distance from a point to an axis-aligned cube."""

    dx = max(abs(point.x - center.x) - half, 0.0)
    dy = max(abs(point.y - center.y) - half, 0.0)
    dz = max(abs(point.z - center.z) - half, 0.0)
    return dx * dx + dy * dy + dz * dz


def segment_expanded_aabb_interval(p0, p1, center, half, padding):
    """Return the segment interval inside a padded cube, or None when disjoint."""

    direction = p1 - p0
    enter = 0.0
    leave = 1.0
    extent = half + padding
    for origin, delta, middle in (
        (p0.x, direction.x, center.x),
        (p0.y, direction.y, center.y),
        (p0.z, direction.z, center.z),
    ):
        low = middle - extent
        high = middle + extent
        if abs(delta) < 1e-12:
            if origin < low or origin > high:
                return None
            continue
        first = (low - origin) / delta
        second = (high - origin) / delta
        if first > second:
            first, second = second, first
        enter = max(enter, first)
        leave = min(leave, second)
        if enter > leave:
            return None
    return enter, leave


def swept_sphere_aabb_fraction(p0, p1, center, half, radius):
    """Return the earliest segment fraction where a moving sphere touches a cube."""

    segment = p1 - p0
    radius_squared = radius * radius

    def separation(fraction):
        point = p0 + segment * fraction
        return point_aabb_distance_squared(point, center, half) - radius_squared

    if separation(0.0) <= 0.0:
        return 0.0

    interval = segment_expanded_aabb_interval(p0, p1, center, half, radius)
    if interval is None:
        return None

    lo, hi = interval
    search_start = lo
    for _ in range(32):
        left = (2.0 * lo + hi) / 3.0
        right = (lo + 2.0 * hi) / 3.0
        if separation(left) <= separation(right):
            hi = right
        else:
            lo = left
    minimum = (lo + hi) * 0.5
    tolerance = 1e-8
    if separation(minimum) > tolerance:
        return None

    lo = search_start
    hi = minimum
    for _ in range(32):
        middle = (lo + hi) * 0.5
        if separation(middle) <= tolerance:
            hi = middle
        else:
            lo = middle
    return hi


def build_trajectory_points(
    start,
    direction,
    speed,
    gravity,
    physics_step,
    maximum_time,
    draw_interval,
    ground_height,
):
    """Preview free flight with the supplied fixed physics step."""

    points = [Point3(start)]
    point = Point3(start)
    velocity = Vec3(direction) * speed
    elapsed = 0.0
    since_draw = 0.0
    while elapsed < maximum_time:
        dt = min(physics_step, maximum_time - elapsed)
        velocity.z -= gravity * dt
        point += velocity * dt
        elapsed += dt
        since_draw += dt
        if point.z <= ground_height:
            points.append(Point3(point.x, point.y, ground_height))
            break
        if since_draw + 1e-9 >= draw_interval:
            points.append(Point3(point))
            since_draw = 0.0
    if points[-1] != point and point.z > ground_height:
        points.append(Point3(point))
    return points
