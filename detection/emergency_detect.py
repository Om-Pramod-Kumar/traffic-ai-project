import argparse, csv, os
from collections import defaultdict
import cv2
from ultralytics import YOLO

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--weights", default="detection/weights/emergency.pt")
ap.add_argument("--conf", type=float, default=0.5)
ap.add_argument("--confirm", type=int, default=3, help="consecutive sampled frames needed")
ap.add_argument("--stride", type=int, default=2)
ap.add_argument("--show", action="store_true")
ap.add_argument("--out", default="detection/emergency_events.csv")
args = ap.parse_args()

cap = cv2.VideoCapture(args.video)
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
cap.release()

model = YOLO(args.weights)
streak = defaultdict(int)
reported = set()
events = []
n = 0

for r in model.track(source=args.video, stream=True, persist=True, tracker="bytetrack.yaml",
                     conf=args.conf, vid_stride=args.stride, verbose=False):
    t = n * args.stride / fps
    n += 1
    hit = set()
    if r.boxes.id is not None:
        for tid, cls, cf in zip(r.boxes.id.int().tolist(), r.boxes.cls.int().tolist(),
                                r.boxes.conf.tolist()):
            name = r.names[cls]
            if name.endswith("_on"):
                hit.add(tid)
                streak[tid] += 1
                if streak[tid] >= args.confirm and tid not in reported:
                    reported.add(tid)
                    events.append((round(t, 2), tid, name, round(cf, 2)))
                    print(f"t={t:.1f}s  EMERGENCY confirmed: {name} (track {tid}, conf {cf:.2f})")
    for tid in list(streak):
        if tid not in hit:
            streak[tid] = 0
    if args.show:
        cv2.imshow("emergency", r.plot())
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
cv2.destroyAllWindows()

os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
with open(args.out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["confirmed_at_s", "track_id", "class", "conf"])
    w.writerows(events)
print(f"{len(events)} emergency event(s) -> {args.out}")