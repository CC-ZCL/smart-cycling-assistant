"""
yolov8_detector.py — YOLOv8 骑行场景目标检测模块
检测类别: 行人(person)、自行车(bicycle)、汽车(car)、摩托车(motorcycle)
"""
from ultralytics import YOLO
import cv2
from config import YOLO_MODEL_FILENAME, YOLO_CONF, YOLO_IMGSZ


class YOLOv8Detector:
    def __init__(self, model_path: str = YOLO_MODEL_FILENAME):
        self.model = YOLO(model_path)
        self.conf = YOLO_CONF
        self.imgsz = YOLO_IMGSZ
        # 骑行场景关注类别 (COCO数据集索引)
        self.target_classes = {
            0: "person",
            1: "bicycle",
            2: "car",
            3: "motorcycle",
        }

    def detect(self, frame):
        """
        输入: BGR 图像帧 (numpy array)
        输出:
            annotated_frame: 带标注框的图像帧
            detections: [{"class": str, "confidence": float,
                          "bbox": [x1,y1,x2,y2], "distance_est": float}]
        """
        results = self.model.predict(
            source=frame,
            conf=self.conf,
            imgsz=self.imgsz,
            verbose=False,
        )
        detections = []
        annotated_frame = frame.copy()

        if len(results) > 0 and results[0].boxes is not None:
            annotated_frame = results[0].plot()
            for box in results[0].boxes:
                cls_id = int(box.cls[0])
                if cls_id not in self.target_classes:
                    continue
                conf = float(box.conf[0])
                bbox = box.xyxy[0].tolist()
                # 简单距离估算（基于目标框高度占比，越靠近框越大）
                frame_h = frame.shape[0]
                box_h = bbox[3] - bbox[1]
                est_distance = round((frame_h / box_h) * 0.3, 2) if box_h > 0 else -1

                detections.append({
                    "class": self.target_classes[cls_id],
                    "confidence": round(conf, 3),
                    "bbox": [round(v, 1) for v in bbox],
                    "distance_est": est_distance,
                })

        return annotated_frame, detections


if __name__ == "__main__":
    # 快速测试
    cap = cv2.VideoCapture(0)
    detector = YOLOv8Detector()
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        out, dets = detector.detect(frame)
        print("Detections:", dets)
        cv2.imshow("YOLOv8 Detection", out)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cap.release()
    cv2.destroyAllWindows()
