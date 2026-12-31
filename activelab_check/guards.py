"""Offline checks against the B workstation's action and transition conventions.

The replay state approximates feedback at the start of each proposed chunk.
This module neither imports a driver nor authorizes physical execution.
"""

import math

import numpy as np


JOINTS = np.r_[0:6, 7:13, 14:20]
GRIPPERS = (6, 13)
CHANNELS = tuple(
    name
    for arm in ("left", "right", "head")
    for name in ([f"{arm}.J{i}" for i in range(1, 7)] +
                 ([f"{arm}.gripper"] if arm != "head" else []))
)


def _limits(profile):
    """Invalid host settings are setup errors, never policy failures."""
    k = profile["execution_window"]
    tolerance = profile["gripper_tolerance"]
    maximum = profile["transition_max_deg"]
    step = profile["transition_step_deg"]
    jump = profile["joint_step_deg"]
    if type(k) is not int or k < 1:
        raise ValueError("Expected a positive integer execution_window")
    if not all(type(x) in (float, int) and math.isfinite(x)
               for x in (tolerance, maximum, step, jump)):
        raise ValueError("Expected finite numeric guard settings")
    if not 0 <= tolerance <= .04 or not 0 < step <= jump or maximum < step:
        raise ValueError("Invalid gripper tolerance or transition settings")
    bounds = profile["joint_bounds_mdeg"]
    if bounds is not None:
        bounds = np.asarray(bounds)
        if (bounds.shape != (18, 2) or bounds.dtype.kind not in "iu"
                or np.any(bounds[:, 0] >= bounds[:, 1])):
            raise ValueError("Expected 18 ordered integer millidegree intervals")
        bounds = bounds.tolist()
    return k, tolerance, maximum, step, jump, bounds


def validate_actions(actions, state, profile):
    """Return a JSON-safe result, preserving the raw inputs.

    The first failed guard stops evaluation. Steps index the original proposal,
    starting at zero. A generated transition frame belongs to proposal step 0
    and has a separate transition_index. An unavailable absolute bound leaves
    joint_limits explicitly unchecked, even if the other offline checks pass.
    """
    k, tolerance, maximum, step, jump, bounds = _limits(profile)
    state = np.asarray(state)
    if state.shape != (20,) or state.dtype != "<f4" or not np.isfinite(state).all():
        raise ValueError("Expected finite float32[20] measured state")
    result = {
        "ok": False, "errors": [], "robot_authorized": False,
        "projection_count": 0, "projections": [], "transition_frames": 0,
        "joint_limits": "NOT_RUN" if bounds is not None else "MISSING_BOUNDS",
    }

    def reject(code, actual, limit, row=None, index=None, **details):
        result["errors"].append({
            "code": code, "step": row, "index": index,
            "channel": None if index is None else CHANNELS[index],
            "actual": actual, "limit": limit, **details,
        })
        return result

    if not isinstance(actions, np.ndarray):
        return reject("INVALID_DTYPE", type(actions).__name__, "<f4 ndarray")
    if actions.shape != (k, 20):
        return reject("INVALID_SHAPE", list(actions.shape), [k, 20])
    if actions.dtype != "<f4":
        return reject("INVALID_DTYPE", actions.dtype.str, "<f4")
    invalid = np.argwhere(~np.isfinite(actions))
    if len(invalid):
        t, i = map(int, invalid[0])
        value = float(actions[t, i])
        label = "NaN" if math.isnan(value) else ("+Inf" if value > 0 else "-Inf")
        return reject("NONFINITE_ACTION", label, "finite", t, i)

    # Mirror project_gripper_overshoot(..., model_output=True). No clipping
    # of a hard violation. Only joint columns enter the later movement tests.
    openings = actions[:, GRIPPERS]
    hard = np.argwhere((openings < -tolerance) | (openings > 1 + tolerance))
    if len(hard):
        t, side = map(int, hard[0])
        i = GRIPPERS[side]
        return reject("GRIPPER_LIMIT", float(actions[t, i]),
                      [-tolerance, 1 + tolerance], t, i)
    for row, side in np.argwhere((openings < 0) | (openings > 1)):
        t, i = int(row), GRIPPERS[side]
        value = float(actions[t, i])
        result["projections"].append({
            "step": t, "index": i, "channel": CHANNELS[i],
            "raw": value, "projected": max(0., min(value, 1.)),
        })
    result["projection_count"] = len(result["projections"])

    # Match B's float32 transition_prefix and its subsequent jump check.
    # Extreme finite floats can overflow float32 during conversion to degrees.
    # Compute such deltas in float64 so the failure report remains finite.
    measured = state[JOINTS]
    proposed = actions[:, JOINTS]
    with np.errstate(over="ignore"):
        gaps = np.rad2deg(np.abs(proposed[0] - measured))
    if not np.isfinite(gaps).all():
        gaps = np.rad2deg(np.abs(proposed[0].astype(float) - measured))
    axis = int(gaps.argmax())
    gap = float(gaps[axis])
    result["transition_gap_deg"] = gap
    if gap > maximum:
        return reject("TRANSITION_LIMIT", gap, maximum, 0, int(JOINTS[axis]), unit="deg")

    segments = max(1, math.ceil(gap / step))
    n_prefix = segments - 1
    result["transition_frames"] = n_prefix
    prefix = [measured + (proposed[0] - measured) * (r / segments)
              for r in range(1, segments)]
    path = np.vstack([measured, *prefix, proposed])

    def location(r):
        return {"row": max(0, r - n_prefix),
                "transition_index": r if r < n_prefix else None}

    with np.errstate(over="ignore"):
        deltas = np.rad2deg(np.abs(np.diff(path, axis=0)))
    if not np.isfinite(deltas).all():
        deltas = np.rad2deg(np.abs(np.diff(path.astype(float), axis=0)))
    r, j = map(int, np.unravel_index(deltas.argmax(), deltas.shape))
    peak = float(deltas[r, j])
    result["max_joint_step_deg"] = peak
    if peak > jump:
        return reject("JOINT_STEP_LIMIT", peak, jump, index=int(JOINTS[j]),
                      unit="deg", **location(r))

    if bounds is not None:
        for r, targets in enumerate(path[1:]):
            for j, angle in enumerate(targets):
                # The Piper bus rounds the double-precision angle to millidegrees.
                raw = int(round(math.degrees(float(angle)) * 1000.0))
                lo, hi = bounds[j]
                if not lo <= raw <= hi:
                    result["joint_limits"] = "FAIL"
                    return reject("JOINT_LIMIT", raw, [lo, hi], index=int(JOINTS[j]),
                                  unit="mdeg", **location(r))
        result["joint_limits"] = "PASS"
    result["ok"] = True
    return result
