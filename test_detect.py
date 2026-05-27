import sys, os
os.chdir(os.path.join(os.path.dirname(__file__), 'backend'))
sys.path.insert(0, '.')

from detector import get_detector
import cv2

detector = get_detector()
print(f"Model loaded: {detector.model is not None}")
if detector.model:
    print(f"Model names: {detector.model.names}")

# Test on video
video_path = os.path.join('uploads', '952cf96a608044849779e50c35926b3f.mp4')
print(f"Video exists: {os.path.exists(video_path)}")

cap = cv2.VideoCapture(video_path)
print(f"Video opened: {cap.isOpened()}")
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
fps = cap.get(cv2.CAP_PROP_FPS)
print(f"Total frames: {total}, FPS: {fps}")

ret, frame = cap.read()
print(f"Read frame: {ret}, shape: {frame.shape if ret else 'N/A'}")

if ret and detector.model:
    h, w = frame.shape[:2]
    if w > 640:
        scale = 640 / w
        frame = cv2.resize(frame, (640, int(h * scale)))
    
    print("Running inference...")
    results = detector.model(frame, conf=0.15, imgsz=640, verbose=False)
    print(f"Raw results boxes: {len(results[0].boxes) if results else 0}")
    
    detections = detector._parse_results(results, 0, fps)
    print(f"Parsed detections: {len(detections)}")
    for d in detections[:5]:
        print(f"  {d['behavior_type']}: conf={d['confidence']:.3f}")

cap.release()
print("Done!")
