import sys
import cv2

video = sys.argv[1]
cap = cv2.VideoCapture(video)
ok, frame = cap.read()
cap.release()
if not ok:
    sys.exit("could not read a frame from " + video)

scale = min(1.0, 1280 / frame.shape[1])
view = cv2.resize(frame, None, fx=scale, fy=scale)
title = "click 2 points per line, q to quit"
points = []

def on_click(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        points.append((x, y))
        cv2.circle(view, (x, y), 5, (0, 0, 255), -1)
        if len(points) % 2 == 0:
            cv2.line(view, points[-2], points[-1], (0, 255, 0), 2)
            (x1, y1), (x2, y2) = points[-2], points[-1]
            print(f"line: {int(x1/scale)},{int(y1/scale)},{int(x2/scale)},{int(y2/scale)}")

cv2.namedWindow(title)
cv2.setMouseCallback(title, on_click)
while True:
    cv2.imshow(title, view)
    if cv2.waitKey(20) & 0xFF == ord("q"):
        break
cv2.destroyAllWindows()