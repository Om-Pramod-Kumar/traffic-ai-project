import sys
import cv2
from ultralytics import YOLO

video = sys.argv[1]
weights = sys.argv[2] if len(sys.argv) > 2 else "yolov8n.pt"
model = YOLO(weights)
seen = set()

# COCO class ids: 1 bicycle, 2 car, 3 motorcycle, 5 bus, 7 truck
for r in model.track(source=video, stream=True, persist=True, tracker="bytetrack.yaml",
                     classes=[1, 2, 3, 5, 7], vid_stride=2, conf=0.3, verbose=False):
    if r.boxes.id is not None:
        seen.update(int(i) for i in r.boxes.id.tolist())
    frame = r.plot()
    cv2.putText(frame, f"unique vehicles tracked: {len(seen)}", (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.imshow("detect", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break
cv2.destroyAllWindows()