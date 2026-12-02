import argparse, csv, math, os
from collections import defaultdict
import cv2
from ultralytics import YOLO

NAMES = {1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--line", action="append", required=True,
                help='name:x1,y1,x2,y2 - counts crossings from the left of a->b to its right')
ap.add_argument("--weights", default="yolov8n.pt")
ap.add_argument("--bin", type=int, default=60, help="seconds per time bin")
ap.add_argument("--stride", type=int, default=2)
ap.add_argument("--show", action="store_true")
ap.add_argument("--out", default="detection/counts.csv")
args = ap.parse_args()

lines = {}
for spec in args.line:
    name, coords = spec.split(":")
    x1, y1, x2, y2 = map(float, coords.split(","))
    lines[name] = ((x1, y1), (x2, y2))

def side(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])

def crossed(a, b, p0, p1):
    if not (side(a, b, p0) > 0 >= side(a, b, p1)):
        return False
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = ((p1[0] - a[0]) * dx + (p1[1] - a[1]) * dy) / (dx * dx + dy * dy)
    return 0 <= t <= 1

cap = cv2.VideoCapture(args.video)
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
cap.release()

model = YOLO(args.weights)
prev, counted = {}, {n: set() for n in lines}
counts = defaultdict(int)
n_frames = 0

for r in model.track(source=args.video, stream=True, persist=True, tracker="bytetrack.yaml",
                     classes=list(NAMES), vid_stride=args.stride, conf=0.3, verbose=False):
    t = n_frames * args.stride / fps
    n_frames += 1
    b = int(t // args.bin)
    if r.boxes.id is not None:
        for tid, cls, (x, y, w, h) in zip(r.boxes.id.int().tolist(),
                                          r.boxes.cls.int().tolist(),
                                          r.boxes.xywh.tolist()):
            cur = (x, y + h / 2)                    # bottom-centre: where the vehicle meets the road
            p = prev.get(tid)
            if p is not None:
                for name, (a, bb) in lines.items():
                    if tid not in counted[name] and crossed(a, bb, p, cur):
                        counted[name].add(tid)
                        counts[(b, name, NAMES.get(cls, str(cls)))] += 1
            prev[tid] = cur
    if args.show:
        frame = r.plot()
        for name, (a, bb) in lines.items():
            cv2.line(frame, (int(a[0]), int(a[1])), (int(bb[0]), int(bb[1])), (0, 255, 0), 2)
            cv2.putText(frame, f"{name}: {len(counted[name])}", (int(a[0]), max(20, int(a[1]) - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.imshow("count", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
cv2.destroyAllWindows()

duration = n_frames * args.stride / fps
n_bins = max(1, math.ceil(duration / args.bin))
os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
with open(args.out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["bin_start_s", "bin_len_s", "line", "class", "count"])
    for bi in range(n_bins):
        start = bi * args.bin
        length = min(args.bin, duration - start)
        for name in lines:
            for cname in NAMES.values():
                w.writerow([start, round(length, 1), name, cname, counts[(bi, name, cname)]])
for name in lines:
    print(name, "total crossings:", len(counted[name]))
print(f"video {duration:.0f}s, wrote {args.out}")
if duration < 5 * args.bin:
    print("note: clip is short for flow estimates (fewer than 5 time bins)")