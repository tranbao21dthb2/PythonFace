# Face Recognition Application - Tự build từ đầu

Ứng dụng nhận diện khuôn mặt được xây dựng hoàn toàn từ đầu, chỉ sử dụng OpenCV và NumPy.
**KHÔNG cần dlib hay face_recognition** - dễ cài đặt hơn nhiều!

## Cài đặt

1. Cài đặt các thư viện cần thiết (rất đơn giản):
```bash
pip install -r requirements.txt
```

Chỉ cần 2 thư viện:
- `opencv-python` và `opencv-contrib-python` (cho face recognition)
- `numpy` (thường đã có sẵn)

**Không cần Visual C++ Build Tools!**

## Sử dụng

1. Chạy ứng dụng:
```bash
python face_recognition_app.py
```

2. **Bước đầu tiên - Train model:**
   - Chọn chức năng `1` để train model
   - Tạo thư mục `faces/` trong cùng thư mục với file Python
   - Đặt ảnh khuôn mặt vào thư mục `faces/`
   - Tên file ảnh = tên người (ví dụ: `Nguyen_Van_A.jpg`, `Tran_Thi_B.jpg`)
   - Mỗi ảnh nên chỉ chứa 1 khuôn mặt để kết quả tốt nhất
   - Có thể thêm nhiều ảnh của cùng 1 người để tăng độ chính xác

3. Sau khi train xong, bạn có thể:
   - Nhận diện khuôn mặt trong ảnh (chức năng 2)
   - Nhận diện khuôn mặt real-time từ webcam (chức năng 3)
   - Chỉ phát hiện khuôn mặt (chức năng 4)

## Chức năng

1. **Train model từ thư mục faces/**: Huấn luyện model với ảnh khuôn mặt của bạn
2. **Nhận diện khuôn mặt trong ảnh**: So sánh khuôn mặt trong ảnh với các khuôn mặt đã train
3. **Nhận diện khuôn mặt trong video/webcam**: Nhận diện real-time từ camera hoặc video file
4. **Chỉ phát hiện khuôn mặt**: Chỉ vẽ khung quanh khuôn mặt, không nhận diện

## Cách hoạt động

- **Phát hiện khuôn mặt**: Sử dụng Haar Cascade (có sẵn trong OpenCV)
- **Nhận diện khuôn mặt**: Sử dụng LBPH (Local Binary Patterns Histograms) - thuật toán có sẵn trong OpenCV
- **Tất cả đều tự build**, không phụ thuộc vào thư viện bên ngoài phức tạp

## Ví dụ sử dụng trong code

```python
from face_recognition_app import FaceRecognition

# Khởi tạo
face_rec = FaceRecognition()

# Train model từ thư mục faces/
face_rec.train_from_folder("faces")

# Nhận diện trong ảnh
result_image, results = face_rec.recognize_face_in_image("test_image.jpg")
cv2.imshow('Result', result_image)
cv2.waitKey(0)

# Nhận diện trong webcam
face_rec.recognize_face_in_video(0)  # 0 = webcam mặc định

# Chỉ phát hiện khuôn mặt
result_image, count = face_rec.detect_faces_in_image("test_image.jpg")
```

## Yêu cầu hệ thống

- Python 3.7+
- Webcam (cho chức năng video)
- RAM: Tối thiểu 2GB (khuyến nghị 4GB+)

## Lưu ý

- Dữ liệu đã train sẽ được lưu vào `face_trained_data.yml` và `face_labels.pkl`
- Có thể train lại bất cứ lúc nào bằng cách thêm ảnh mới vào thư mục `faces/` và chọn chức năng 1

