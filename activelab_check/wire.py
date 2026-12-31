"""In-memory frame codec for the offline ActiveLab checker.

One frame = !II lengths + strict UTF-8 JSON + fixed-layout binary payload.
The protocol version fixes the camera order, history order and array dtypes.
No arbitrary objects or implicit casts cross the policy boundary.
"""

import json
import math
import struct

import numpy as np


VERSION = "activelab-check/1-proposed"
PREFIX = struct.Struct("!II")
MAX_HEADER = 16 * 1024
MAX_HORIZON = 50
CAMERAS = ("head.active_view", "left.wrist", "right.wrist")
IMAGE_SHAPE = (2, 480, 640, 3)  # historical, current
IMAGE_BYTES = math.prod(IMAGE_SHAPE)
F32 = np.dtype("<f4")
DIM = 20
STEP_BYTES = F32.itemsize * DIM
OBSERVATION_BYTES = len(CAMERAS) * IMAGE_BYTES + STEP_BYTES
ID_KEYS = ("request_id", "episode_id", "decision_id")


def _check_json(value, depth=0):
    if depth > 32:
        raise ValueError("Header nesting too deep")
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise ValueError("JSON keys must be strings")
            key.encode("utf-8")
            _check_json(item, depth + 1)
    elif type(value) is list:
        for item in value:
            _check_json(item, depth + 1)
    elif type(value) is str:
        value.encode("utf-8")
    elif type(value) is float:
        if not math.isfinite(value):
            raise ValueError("Nonfinite header number")
    elif value is not None and type(value) not in (int, bool):
        raise ValueError("Unsupported header type")


def _unique_keys(pairs):
    obj = {}
    for key, val in pairs:
        if key in obj:
            raise ValueError("Duplicate JSON key")
        obj[key] = val
    return obj


def _encode(header, *parts):
    _check_json(header)
    raw = json.dumps(header, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    if len(raw) > MAX_HEADER:
        raise ValueError("Header exceeds 16 KiB")
    return b"".join((PREFIX.pack(len(raw), sum(map(len, parts))), raw, *parts))


def _decode(data, expected_size, kind, fields):
    if type(data) is not bytes or len(data) < PREFIX.size:
        raise ValueError("Expected one complete binary frame")
    head_len, body_len = PREFIX.unpack_from(data)
    start = PREFIX.size + head_len
    if not 1 <= head_len <= MAX_HEADER or body_len != expected_size or len(data) != start + body_len:
        raise ValueError("Invalid header or payload length")
    try:
        header = json.loads(data[PREFIX.size:start].decode("utf-8"), object_pairs_hook=_unique_keys)
    except RecursionError as exc:
        raise ValueError("Header nesting too deep") from exc
    _check_json(header)
    if (type(header) is not dict or set(header) != {"version", "kind", *fields}
            or header["version"] != VERSION or header["kind"] != kind):
        raise ValueError("Unexpected frame type, version or header keys")
    return header, memoryview(data)[start:]


def _identity(obj):
    if type(obj) is not dict:
        raise ValueError("Request must be a dictionary")
    for key, minimum in (("request_id", 1), ("decision_id", 0)):
        if type(obj.get(key)) is not int or obj[key] < minimum:
            raise ValueError("Invalid " + key)
    if type(obj.get("episode_id")) is not str or not obj["episode_id"].strip():
        raise ValueError("Invalid episode_id")
    return {k: obj[k] for k in ID_KEYS}


def _horizon(obj):
    if type(obj) is not dict or type(obj.get("horizon")) is not int or not 1 <= obj["horizon"] <= MAX_HORIZON:
        raise ValueError("Invalid horizon")
    return obj["horizon"]


def _check_metadata(meta):
    _identity(meta)
    _horizon(meta)
    if type(meta.get("prompt")) is not str or not meta["prompt"].strip():
        raise ValueError("Missing prompt")
    if "images" in meta or "state" in meta:
        raise ValueError("Binary fields cannot be duplicated in metadata")


def _check_float_array(value, shape, name):
    if not isinstance(value, np.ndarray) or value.dtype != F32 or value.shape != shape:
        raise ValueError(f"Expected {name} of shape {shape} and dtype <f4")
    if not np.isfinite(value).all():
        raise ValueError("Nonfinite " + name)


def encode_observation(obs: dict) -> bytes:
    """Encode three named RGB pairs and measured state, preserving JSON metadata."""
    if type(obs) is not dict:
        raise ValueError("Observation must be a dictionary")
    meta = obs.copy()
    images = meta.pop("images", None)
    state = meta.pop("state", None)
    _check_metadata(meta)
    _check_float_array(state, (DIM,), "state")
    if type(images) is not dict or set(images) != set(CAMERAS):
        raise ValueError("Expected the three registered cameras")
    frames = [images[key] for key in CAMERAS]
    if any(not isinstance(x, np.ndarray) or x.dtype != np.uint8 or x.shape != IMAGE_SHAPE for x in frames):
        raise ValueError("Expected two 480x640 RGB uint8 frames per camera")
    header = {"version": VERSION, "kind": "observation", "metadata": meta}
    return _encode(header, *(x.tobytes() for x in frames), state.tobytes())


def decode_observation(data: bytes) -> dict:
    """Decode a single observation into independently owned arrays."""
    header, payload = _decode(data, OBSERVATION_BYTES, "observation", ("metadata",))
    meta = header["metadata"]
    _check_metadata(meta)
    state = np.frombuffer(payload, F32, DIM, len(CAMERAS) * IMAGE_BYTES).copy()
    _check_float_array(state, (DIM,), "state")
    views = {name: np.frombuffer(payload, np.uint8, IMAGE_BYTES, i * IMAGE_BYTES).reshape(IMAGE_SHAPE).copy()
             for i, name in enumerate(CAMERAS)}
    return dict(meta, images=views, state=state)


def encode_reply(actions: np.ndarray, request: dict) -> bytes:
    """Encode only the requested action block and the three correlation IDs."""
    _check_float_array(actions, (_horizon(request), DIM), "actions")
    return _encode({"version": VERSION, "kind": "reply", **_identity(request)}, actions.tobytes())


def decode_reply(data: bytes, request: dict) -> np.ndarray:
    """Validate the reply against the original host request before using it."""
    steps = _horizon(request)
    header, payload = _decode(data, steps * STEP_BYTES, "reply", ID_KEYS)
    if _identity(header) != _identity(request):
        raise ValueError("Reply IDs do not match the active request")
    actions = np.frombuffer(payload, F32).reshape(steps, DIM).copy()
    _check_float_array(actions, (steps, DIM), "actions")
    return actions
