import cv2
import pyttsx3
import threading
import pandas as pd
from collections import defaultdict
from tkinter import Tk, Button, Label, StringVar, Entry, filedialog, messagebox
import time

# ==========================
# Sesli bildirim motoru
# ==========================
engine = pyttsx3.init()
engine.setProperty('rate', 150)

def say_text(text):
    """Sesli uyarıyı ayrı thread ile çalıştır"""
    engine.say(text)
    engine.runAndWait()

# ==========================
# YOLOv8 Mini (Ultralytics) ile örnek
# ==========================
from ultralytics import YOLO
model = YOLO("yolov8n.pt")  # küçük model, ~6 MB

# ==========================
# Nesne sayacı
# ==========================
object_counter = defaultdict(int)

# ==========================
# Tkinter GUI
# ==========================
root = Tk()
root.title("Thread-Safe Nesne Tanıma")
root.geometry("500x200")

filter_var = StringVar()
filter_var.set("tümü")

# ==========================
# Kamera ile nesne tanıma fonksiyonu
# ==========================
def run_detection():
    global object_counter
    object_counter = defaultdict(int)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        messagebox.showerror("Hata", "Kamera açılamadı!")
        return

    save_folder = filedialog.askdirectory(title="Sonuçların Kaydedileceği Klasör")
    if not save_folder:
        messagebox.showwarning("Uyarı", "Klasör seçilmedi!")
        cap.release()
        return

    try:
        frame_id = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # YOLO ile nesne tespiti
            results = model(frame)

            current_objects = []
            for r in results:
                boxes = r.boxes
                for box in boxes:
                    cls_id = int(box.cls[0])
                    label = model.names[cls_id]
                    if filter_var.get().lower() != "tümü" and label.lower() != filter_var.get().lower():
                        continue

                    object_counter[label] += 1
                    current_objects.append(label)

                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(frame, label, (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

            # Sesli uyarı (thread ile)
            for obj in set(current_objects):
                threading.Thread(target=say_text, args=(f"{obj} tespit edildi",), daemon=True).start()

            # Ekranda göster
            cv2.imshow("Nesne Tanıma", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

            frame_id += 1
            time.sleep(0.05)  # CPU yükünü azaltmak için küçük gecikme

    finally:
        cap.release()
        cv2.destroyAllWindows()

        # CSV kaydı
        df = pd.DataFrame(list(object_counter.items()), columns=['Nesne', 'Adet'])
        csv_path = f"{save_folder}/nesne_istatistikleri.csv"
        df.to_csv(csv_path, index=False)
        messagebox.showinfo("Tamamlandı", f"İşlem bitti.\nİstatistikler kaydedildi:\n{csv_path}")

# ==========================
# GUI Öğeleri
# ==========================
Label(root, text="Nesne Filtreleme (örn: person, car) veya 'tümü' yazın:").pack(pady=5)
Entry(root, textvariable=filter_var, width=30).pack(pady=5)
Button(root, text="Kameradan Nesne Tanıma Başlat", command=lambda: threading.Thread(target=run_detection, daemon=True).start(),
       width=40, height=2).pack(pady=20)

root.mainloop()
