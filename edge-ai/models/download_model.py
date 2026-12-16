import os
import urllib.request

MODEL_URLS = [
    "https://huggingface.co/Kalray/yolov8/resolve/main/yolov8n.onnx",
    "https://huggingface.co/undeadrewrite/tessera-models/resolve/main/yolov8n.onnx",
]
OUT_PATH = os.path.join(os.path.dirname(__file__), "yolov8n.onnx")


def main():
    if os.path.isfile(OUT_PATH) and os.path.getsize(OUT_PATH) > 1_000_000:
        print(f"Model sudah tersedia: {OUT_PATH} ({os.path.getsize(OUT_PATH):,} bytes)")
        return
    last_err = None
    for url in MODEL_URLS:
        try:
            print(f"Mengunduh YOLOv8n ONNX dari {url} ...")
            urllib.request.urlretrieve(url, OUT_PATH)
            print(f"Selesai: {OUT_PATH} ({os.path.getsize(OUT_PATH):,} bytes)")
            return
        except Exception as exc:
            last_err = exc
            print(f"Gagal dari {url}: {exc}")
    raise RuntimeError(f"Gagal mengunduh model YOLOv8n ONNX: {last_err}")


if __name__ == "__main__":
    main()
