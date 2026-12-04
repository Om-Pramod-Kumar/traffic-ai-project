import sys, os, cv2

out = sys.argv[1]
os.makedirs(out + "/images", exist_ok=True)
os.makedirs(out + "/labels", exist_ok=True)
for path in sys.argv[2:]:
    name = os.path.splitext(os.path.basename(path))[0]
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(1, int(fps * 0.5))          # one frame every 0.5 s
    i = k = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if i % step == 0:
            s = 640 / max(fr.shape[:2])
            if s < 1:
                fr = cv2.resize(fr, None, fx=s, fy=s)
            cv2.imwrite(f"{out}/images/neg_{name}_{k:04d}.jpg", fr)
            open(f"{out}/labels/neg_{name}_{k:04d}.txt", "w").close()   # empty = no objects
            k += 1
        i += 1
    cap.release()
    print(name, k, "frames")