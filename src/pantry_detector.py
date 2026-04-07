#!/usr/bin/env python3
"""
Pantry People Counting Daemon
Runs YOLOv8s on Hailo AI HAT via GStreamer.
Writes real-time occupancy state to /tmp/pantry_state.json
"""

import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst, GLib

import hailo
import json, threading
from datetime import datetime

Gst.init(None)

# ── Configuration ──────────────────────────────────────────
RTSP_URL      = "rtsp://cam_user:cam_pass@192.168.1.x/stream2"
HEF_PATH      = "/usr/share/hailo-models/yolov8s.hef"
STATE_FILE    = "/tmp/pantry_state.json"
PERSON_CLASS  = 0        # COCO class 0 = person (no custom training needed)
MIN_CONF      = 0.50     # Confidence threshold — tune between 0.4–0.65

# ── Shared state ───────────────────────────────────────────
lock  = threading.Lock()
state = {
    "count":        0,
    "avg_conf":     0.0,
    "last_updated": None,
    "detections":   []
}

def write_state():
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def on_buffer(pad, info):
    buf  = info.get_buffer()
    if buf is None:
        return Gst.PadProbeReturn.OK

    roi         = hailo.get_roi_from_buffer(buf)
    detections  = roi.get_objects_typed(hailo.HAILO_DETECTION)

    persons = [
        {"confidence": round(d.get_confidence(), 3)}
        for d in detections
        if d.get_class_id() == PERSON_CLASS
        and d.get_confidence() >= MIN_CONF
    ]

    count    = len(persons)
    avg_conf = (
        round(sum(p["confidence"] for p in persons) / count, 3)
        if count > 0 else 0.0
    )

    with lock:
        state.update({
            "count":        count,
            "avg_conf":     avg_conf,
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "detections":   persons
        })
        write_state()

    return Gst.PadProbeReturn.OK

def build_pipeline():
    pipe_str = (
        f"rtspsrc location={RTSP_URL} latency=300 ! "
        "rtph264depay ! h264parse ! avdec_h264 ! "
        "videoconvert ! videoscale ! "
        "video/x-raw,format=RGB,width=640,height=640,framerate=8/1 ! "
        f"hailonet hef-path={HEF_PATH} is-active=true ! "
        "hailofilter function-name=yolov8 ! "
        "fakesink name=output sync=false"
    )
    pipeline = Gst.parse_launch(pipe_str)
    sink = pipeline.get_by_name("output")
    sink.get_static_pad("sink").add_probe(Gst.PadProbeType.BUFFER, on_buffer)
    return pipeline

def main():
    print("[detector] 🚀 Pantry people counter starting...")
    write_state()   # Initialise with zeros

    pipeline = build_pipeline()
    pipeline.set_state(Gst.State.PLAYING)

    loop = GLib.MainLoop()
    try:
        loop.run()
    except KeyboardInterrupt:
        pass
    finally:
        pipeline.set_state(Gst.State.NULL)
        print("[detector] Stopped.")

if __name__ == "__main__":
    main()