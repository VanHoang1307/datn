from ultralytics import YOLO

model = YOLO("yolov8m.pt")

model.predict(
    source="oto.jpg",
    classes=[2],       # chỉ giữ lớp car của bộ COCO
    conf=0.25,
    save=True
)