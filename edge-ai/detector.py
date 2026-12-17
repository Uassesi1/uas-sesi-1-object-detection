import os
import time
import cv2
import numpy as np
import onnxruntime as ort

COCO_CLASSES = [
    "person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat",
    "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat",
    "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack",
    "umbrella", "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball",
    "kite", "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket",
    "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple",
    "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair",
    "couch", "potted plant", "bed", "dining table", "toilet", "tv", "laptop", "mouse",
    "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink",
    "refrigerator", "book", "clock", "vase", "scissors", "teddy bear", "hair drier",
    "toothbrush",
]


class ObjectDetector:
    """YOLOv8n ONNX Object Detector (CPU / ONNX Runtime, kompatibel aarch64 & x86_64)."""

    def __init__(self, model_path: str, input_size: int = 640, conf_thresh: float = 0.35, iou_thresh: float = 0.45):
        if not os.path.isfile(model_path):
            raise FileNotFoundError(
                f"Model ONNX tidak ditemukan di '{model_path}'. "
                "Jalankan 'python models/download_model.py' terlebih dahulu."
            )
        self.model_path = model_path
        self.input_size = input_size
        self.conf_thresh = conf_thresh
        self.iou_thresh = iou_thresh

        sess_opts = ort.SessionOptions()
        sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.session = ort.InferenceSession(
            model_path,
            sess_options=sess_opts,
            providers=["CPUExecutionProvider"],
        )
        self.input_name = self.session.get_inputs()[0].name

    def _letterbox(self, image: np.ndarray):
        h, w = image.shape[:2]
        scale = min(self.input_size / w, self.input_size / h)
        nw, nh = int(round(w * scale)), int(round(h * scale))
        resized = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_LINEAR)
        canvas = np.full((self.input_size, self.input_size, 3), 114, dtype=np.uint8)
        dw = (self.input_size - nw) // 2
        dh = (self.input_size - nh) // 2
        canvas[dh : dh + nh, dw : dw + nw] = resized
        return canvas, scale, dw, dh

    def detect(self, image_bgr: np.ndarray, conf_thresh: float = None):
        thresh = float(conf_thresh) if conf_thresh is not None else self.conf_thresh
        orig_h, orig_w = image_bgr.shape[:2]
        padded, scale, dw, dh = self._letterbox(image_bgr)

        blob = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        blob = np.transpose(blob, (2, 0, 1))[None, ...]  # (1, 3, H, W)

        t0 = time.perf_counter()
        outputs = self.session.run(None, {self.input_name: blob})
        inference_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        # Output YOLOv8: (1, 84, 8400) -> transpose ke (8400, 84)
        preds = outputs[0]
        if preds.ndim == 3 and preds.shape[1] < preds.shape[2]:
            preds = np.transpose(preds, (0, 2, 1))
        preds = preds[0]

        boxes_xywh = preds[:, :4]
        class_scores = preds[:, 4:]
        class_ids = np.argmax(class_scores, axis=1)
        confidences = class_scores[np.arange(len(preds)), class_ids]

        mask = confidences >= thresh
        boxes_xywh = boxes_xywh[mask]
        confidences = confidences[mask]
        class_ids = class_ids[mask]

        boxes_xyxy = []
        nms_boxes = []
        for (cx, cy, bw, bh) in boxes_xywh:
            x1 = (cx - bw / 2.0 - dw) / scale
            y1 = (cy - bh / 2.0 - dh) / scale
            x2 = (cx + bw / 2.0 - dw) / scale
            y2 = (cy + bh / 2.0 - dh) / scale
            x1 = max(0, min(orig_w - 1, int(round(x1))))
            y1 = max(0, min(orig_h - 1, int(round(y1))))
            x2 = max(0, min(orig_w - 1, int(round(x2))))
            y2 = max(0, min(orig_h - 1, int(round(y2))))
            boxes_xyxy.append((x1, y1, x2, y2))
            nms_boxes.append([x1, y1, max(1, x2 - x1), max(1, y2 - y1)])

        detections = []
        annotated = image_bgr.copy()

        if nms_boxes:
            indices = cv2.dnn.NMSBoxes(
                nms_boxes,
                confidences.tolist(),
                thresh,
                self.iou_thresh,
            )
            if len(indices) > 0:
                for idx in np.array(indices).flatten():
                    x1, y1, x2, y2 = boxes_xyxy[idx]
                    cid = int(class_ids[idx])
                    conf = round(float(confidences[idx]), 4)
                    label = COCO_CLASSES[cid] if cid < len(COCO_CLASSES) else f"class_{cid}"
                    detections.append({
                        "label": label,
                        "confidence": conf,
                        "bbox": [x1, y1, x2, y2],
                    })
                    color = ((cid * 67) % 200 + 30, (cid * 131) % 200 + 30, (cid * 197) % 200 + 30)
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
                    text = f"{label} {conf * 100:.1f}%"
                    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
                    ty = max(th + 6, y1)
                    cv2.rectangle(annotated, (x1, ty - th - 6), (x1 + tw + 6, ty), color, -1)
                    cv2.putText(
                        annotated,
                        text,
                        (x1 + 3, ty - 4),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        (255, 255, 255),
                        2,
                        cv2.LINE_AA,
                    )

        return detections, inference_ms, annotated
