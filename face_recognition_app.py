"""
Face Recognition Application - Tự build từ đầu
Ứng dụng nhận diện khuôn mặt chỉ dùng OpenCV và NumPy
Không cần dlib hay face_recognition
"""

import cv2
import numpy as np
import os
import pickle
import time
import json
from pathlib import Path
from datetime import datetime


class FaceRecognition:
    def __init__(self):
        # Sử dụng Haar Cascade để phát hiện khuôn mặt (có sẵn trong OpenCV)
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        # Sử dụng LBPH Face Recognizer với tham số tối ưu để tăng độ chính xác
        # radius=1, neighbors=8, grid_x=8, grid_y=8 - tham số tốt hơn cho độ chính xác
        self.face_recognizer = cv2.face.LBPHFaceRecognizer_create(
            radius=1,
            neighbors=8,
            grid_x=8,
            grid_y=8,
            threshold=80.0  # Ngưỡng mặc định
        )
        
        # Kích thước chuẩn cho ảnh khuôn mặt (càng lớn càng tốt nhưng phải cân bằng tốc độ)
        self.face_size = (200, 200)
        
        self.known_face_names = []
        self.face_labels = {}
        self.label_to_name = {}
        self.next_label_id = 0
        
        # Tải dữ liệu đã train
        self.load_trained_data()
    
    def preprocess_face(self, face_roi):
        """
        Tiền xử lý ảnh khuôn mặt để tăng độ chính xác
        - Resize về kích thước chuẩn
        - Histogram equalization để cải thiện contrast
        """
        # Resize về kích thước chuẩn
        face_resized = cv2.resize(face_roi, self.face_size, interpolation=cv2.INTER_LINEAR)
        
        # Histogram equalization để cải thiện contrast
        face_equalized = cv2.equalizeHist(face_resized)
        
        return face_equalized
    
    def load_trained_data(self):
        """Tải dữ liệu đã train từ file"""
        if os.path.exists("face_trained_data.yml"):
            self.face_recognizer.read("face_trained_data.yml")
            print("Đã tải dữ liệu đã train")
        
        if os.path.exists("face_labels.pkl"):
            with open("face_labels.pkl", "rb") as f:
                self.label_to_name = pickle.load(f)
                # Tạo reverse mapping
                self.known_face_names = list(self.label_to_name.values())
                print(f"Đã tải {len(self.known_face_names)} khuôn mặt đã biết")
    
    def save_trained_data(self):
        """Lưu dữ liệu đã train vào file"""
        self.face_recognizer.save("face_trained_data.yml")
        with open("face_labels.pkl", "wb") as f:
            pickle.dump(self.label_to_name, f)
        print("Đã lưu dữ liệu đã train")
    
    def detect_faces(self, image):
        """
        Phát hiện khuôn mặt trong ảnh
        Returns: list of (x, y, w, h) tuples
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        return faces
    
    def train_from_folder(self, faces_folder="faces"):
        """
        Train model từ thư mục chứa ảnh khuôn mặt
        Mỗi ảnh nên có tên là tên người (ví dụ: Nguyen_Van_A.jpg)
        """
        if not os.path.exists(faces_folder):
            os.makedirs(faces_folder)
            print(f"Đã tạo thư mục {faces_folder}. Vui lòng thêm ảnh khuôn mặt vào đây.")
            return False
        
        faces = []
        labels = []
        self.label_to_name = {}
        self.next_label_id = 0
        
        # Duyệt qua tất cả ảnh trong thư mục
        for image_path in Path(faces_folder).glob("*.*"):
            if image_path.suffix.lower() not in ['.jpg', '.jpeg', '.png', '.bmp']:
                continue
            
            # Đọc ảnh
            image = cv2.imread(str(image_path))
            if image is None:
                continue
            
            # Chuyển sang grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Phát hiện khuôn mặt
            face_rects = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(30, 30)
            )
            
            if len(face_rects) > 0:
                # Lấy khuôn mặt đầu tiên
                (x, y, w, h) = face_rects[0]
                face_roi = gray[y:y+h, x:x+w]
                
                # Tiền xử lý ảnh để tăng độ chính xác
                face_processed = self.preprocess_face(face_roi)
                
                # Lấy tên từ tên file
                # Hỗ trợ đặt tên với số thứ tự: Bao_1.jpg, Bao_2.jpg -> đều là "Bao"
                file_stem = image_path.stem
                # Tách tên và số (nếu có dạng: Tên_Số hoặc Tên-Số)
                if '_' in file_stem:
                    # Lấy phần trước dấu _ cuối cùng làm tên
                    parts = file_stem.rsplit('_', 1)
                    if parts[1].isdigit():  # Nếu phần sau là số
                        name = parts[0]
                    else:
                        name = file_stem
                elif '-' in file_stem:
                    # Lấy phần trước dấu - cuối cùng làm tên
                    parts = file_stem.rsplit('-', 1)
                    if parts[1].isdigit():  # Nếu phần sau là số
                        name = parts[0]
                    else:
                        name = file_stem
                else:
                    name = file_stem
                
                # Gán label cho người này
                if name not in self.label_to_name.values():
                    label_id = self.next_label_id
                    self.label_to_name[label_id] = name
                    self.next_label_id += 1
                else:
                    # Tìm label_id từ name
                    label_id = [k for k, v in self.label_to_name.items() if v == name][0]
                
                faces.append(face_processed)
                labels.append(label_id)
                print(f"Đã train: {name} (Label: {label_id})")
            else:
                print(f"Không tìm thấy khuôn mặt trong: {image_path}")
        
        if len(faces) > 0:
            # Train model
            self.face_recognizer.train(faces, np.array(labels))
            self.known_face_names = list(self.label_to_name.values())
            self.save_trained_data()
            print(f"\nĐã train thành công {len(set(labels))} người với {len(faces)} ảnh!")
            return True
        else:
            print("Không tìm thấy khuôn mặt nào để train!")
            return False
    
    def recognize_face_in_image(self, image_path, confidence_threshold=60, min_confidence_percent=50):
        """
        Nhận diện khuôn mặt trong ảnh
        confidence_threshold: Ngưỡng confidence tối đa (càng thấp càng chặt chẽ, mặc định 60)
        min_confidence_percent: Phần trăm tối thiểu để nhận diện (mặc định 50%)
        """
        if not os.path.exists(image_path):
            print("File không tồn tại!")
            return None, []
        
        # Đọc ảnh
        image = cv2.imread(image_path)
        if image is None:
            print("Không thể đọc ảnh!")
            return None, []
        
        # Chuyển sang grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Phát hiện khuôn mặt
        faces = self.detect_faces(image)
        
        results = []
        
        for (x, y, w, h) in faces:
            # Cắt vùng khuôn mặt
            face_roi = gray[y:y+h, x:x+w]
            
            # Tiền xử lý ảnh (giống như khi train)
            face_processed = self.preprocess_face(face_roi)
            
            # Nhận diện
            if len(self.label_to_name) > 0:
                label_id, confidence = self.face_recognizer.predict(face_processed)
                
                # Confidence càng thấp càng tốt (LBPH)
                # Chỉ nhận diện nếu confidence đủ thấp (đủ tốt)
                if confidence < confidence_threshold:
                    # Chuyển đổi confidence thành phần trăm (0-100)
                    # Confidence thấp = độ chính xác cao
                    conf_percent = max(0, min(100, 100 - confidence * 0.8))
                    
                    # Chỉ nhận diện nếu phần trăm đủ cao
                    if conf_percent >= min_confidence_percent:
                        name = self.label_to_name.get(label_id, "Unknown")
                    else:
                        name = "Unknown"
                        conf_percent = 0
                else:
                    name = "Unknown"
                    conf_percent = 0
            else:
                name = "Unknown"
                conf_percent = 0
            
            # Vẽ khung và tên
            color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
            cv2.rectangle(image, (x, y), (x+w, y+h), color, 2)
            
            # Vẽ background cho text
            cv2.rectangle(image, (x, y-35), (x+w, y), color, cv2.FILLED)
            
            # Hiển thị tên và confidence
            text = f"{name} ({conf_percent:.1f}%)" if name != "Unknown" else "Unknown"
            font = cv2.FONT_HERSHEY_DUPLEX
            cv2.putText(image, text, (x + 6, y - 6), font, 0.6, (255, 255, 255), 1)
            
            results.append({
                'name': name,
                'location': (x, y, w, h),
                'confidence': conf_percent
            })
        
        return image, results
    
    def recognize_face_in_video(self, video_source=0, confidence_threshold=60, min_confidence_percent=50):
        """
        Nhận diện khuôn mặt trong video/webcam
        """
        video_capture = cv2.VideoCapture(video_source)
        
        if not video_capture.isOpened():
            print("Không thể mở camera!")
            return
        
        print("Nhấn 'q' để thoát")
        print("Nhấn 's' để chụp và lưu ảnh")
        
        frame_count = 0
        # Lưu trữ thông tin khung trước đó để làm mượt
        previous_faces = []  # [(x, y, w, h, name, confidence, color)]
        smoothing_factor = 0.7  # Hệ số làm mượt (0-1), càng cao càng mượt
        
        while True:
            ret, frame = video_capture.read()
            
            if not ret:
                break
            
            # Tạo bản sao frame để vẽ lên
            display_frame = frame.copy()
            
            # Xử lý mỗi frame thứ 2 để tăng tốc độ
            if frame_count % 2 == 0:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
                # Phát hiện khuôn mặt
                faces = self.detect_faces(frame)
                
                current_faces = []
                
                for (x, y, w, h) in faces:
                    # Cắt vùng khuôn mặt
                    face_roi = gray[y:y+h, x:x+w]
                    
                    # Tiền xử lý ảnh (giống như khi train)
                    face_processed = self.preprocess_face(face_roi)
                    
                    # Nhận diện
                    if len(self.label_to_name) > 0:
                        label_id, confidence = self.face_recognizer.predict(face_processed)
                        
                        # Confidence càng thấp càng tốt (LBPH)
                        # Chỉ nhận diện nếu confidence đủ thấp (đủ tốt)
                        if confidence < confidence_threshold:
                            # Chuyển đổi confidence thành phần trăm (0-100)
                            # Confidence thấp = độ chính xác cao
                            conf_percent = max(0, min(100, 100 - confidence * 0.8))
                            
                            # Chỉ nhận diện nếu phần trăm đủ cao
                            if conf_percent >= min_confidence_percent:
                                name = self.label_to_name.get(label_id, "Unknown")
                                color = (0, 255, 0)
                            else:
                                name = "Unknown"
                                color = (0, 0, 255)
                                conf_percent = 0
                        else:
                            name = "Unknown"
                            color = (0, 0, 255)
                            conf_percent = 0
                    else:
                        name = "Unknown"
                        color = (0, 0, 255)
                        conf_percent = 0
                    
                    # Tìm khung gần nhất từ frame trước để làm mượt
                    smoothed_x, smoothed_y, smoothed_w, smoothed_h = x, y, w, h
                    smoothed_name = name
                    smoothed_conf = conf_percent
                    smoothed_color = color
                    
                    if len(previous_faces) > 0:
                        # Tìm khung gần nhất (dựa trên khoảng cách tâm)
                        min_distance = float('inf')
                        best_match = None
                        center_x, center_y = x + w//2, y + h//2
                        
                        for prev_x, prev_y, prev_w, prev_h, prev_name, prev_conf, prev_color in previous_faces:
                            prev_center_x, prev_center_y = prev_x + prev_w//2, prev_y + prev_h//2
                            distance = np.sqrt((center_x - prev_center_x)**2 + (center_y - prev_center_y)**2)
                            
                            if distance < min_distance and distance < 100:  # Ngưỡng khoảng cách
                                min_distance = distance
                                best_match = (prev_x, prev_y, prev_w, prev_h, prev_name, prev_conf, prev_color)
                        
                        if best_match:
                            prev_x, prev_y, prev_w, prev_h, prev_name, prev_conf, prev_color = best_match
                            # Làm mượt vị trí và kích thước
                            smoothed_x = int(prev_x * smoothing_factor + x * (1 - smoothing_factor))
                            smoothed_y = int(prev_y * smoothing_factor + y * (1 - smoothing_factor))
                            smoothed_w = int(prev_w * smoothing_factor + w * (1 - smoothing_factor))
                            smoothed_h = int(prev_h * smoothing_factor + h * (1 - smoothing_factor))
                            
                            # Làm mượt confidence (chỉ khi cùng một người)
                            if name == prev_name and name != "Unknown":
                                smoothed_conf = prev_conf * smoothing_factor + conf_percent * (1 - smoothing_factor)
                            else:
                                smoothed_conf = conf_percent
                            
                            # Giữ nguyên tên nếu không thay đổi quá nhiều
                            if name == prev_name:
                                smoothed_name = name
                                smoothed_color = color
                    
                    current_faces.append((smoothed_x, smoothed_y, smoothed_w, smoothed_h, 
                                         smoothed_name, smoothed_conf, smoothed_color))
                
                previous_faces = current_faces
            
            # Vẽ khung từ dữ liệu đã làm mượt (vẽ trên mọi frame)
            for x, y, w, h, name, conf_percent, color in previous_faces:
                # Vẽ khung và tên
                cv2.rectangle(display_frame, (x, y), (x+w, y+h), color, 2)
                cv2.rectangle(display_frame, (x, y-35), (x+w, y), color, cv2.FILLED)
                
                text = f"{name} ({conf_percent:.1f}%)" if name != "Unknown" else "Unknown"
                font = cv2.FONT_HERSHEY_DUPLEX
                cv2.putText(display_frame, text, (x + 6, y - 6), font, 0.6, (255, 255, 255), 1)
            
            frame_count += 1
            
            # Hiển thị kết quả
            cv2.imshow('Face Recognition', display_frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                # Lưu ảnh
                cv2.imwrite(f"captured_frame_{frame_count}.jpg", display_frame)
                print(f"Đã lưu ảnh: captured_frame_{frame_count}.jpg")
        
        video_capture.release()
        cv2.destroyAllWindows()
    
    def detect_faces_in_image(self, image_path):
        """
        Chỉ phát hiện khuôn mặt (không nhận diện)
        """
        if not os.path.exists(image_path):
            print("File không tồn tại!")
            return None, 0
        
        image = cv2.imread(image_path)
        if image is None:
            print("Không thể đọc ảnh!")
            return None, 0
        
        faces = self.detect_faces(image)
        
        for (x, y, w, h) in faces:
            cv2.rectangle(image, (x, y), (x+w, y+h), (0, 255, 0), 2)
        
        return image, len(faces)
    
    def train_from_images(self, images, name, similarity_threshold=0.95, save_to_folder=None):
        """
        Train từ danh sách ảnh (numpy arrays) với khả năng loại bỏ ảnh trùng lặp
        
        Args:
            images: List of numpy arrays (BGR images)
            name: Tên người
            similarity_threshold: Ngưỡng để coi là ảnh trùng lặp (0-1), mặc định 0.95
            save_to_folder: Thư mục để lưu ảnh (optional)
        
        Returns:
            dict với thông tin kết quả
        """
        if len(images) == 0:
            return {
                'success': False,
                'error': 'Không có ảnh nào được cung cấp',
                'processed': 0,
                'unique_faces': 0
            }
        
        faces_processed = []
        labels = []
        saved_count = 0
        skipped_duplicates = 0
        no_face_count = 0
        
        # Gán label cho người này
        if name not in self.label_to_name.values():
            label_id = self.next_label_id
            self.label_to_name[label_id] = name
            self.next_label_id += 1
        else:
            label_id = [k for k, v in self.label_to_name.items() if v == name][0]
        
        # Xử lý từng ảnh
        for idx, image in enumerate(images):
            if image is None:
                no_face_count += 1
                continue
            
            # Chuyển sang grayscale
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
            
            # Phát hiện khuôn mặt
            face_rects = self.detect_faces(image)
            
            if len(face_rects) == 0:
                no_face_count += 1
                continue
            
            # Lấy khuôn mặt đầu tiên
            (x, y, w, h) = face_rects[0]
            face_roi = gray[y:y+h, x:x+w]
            
            # Tiền xử lý
            face_processed = self.preprocess_face(face_roi)
            
            # Kiểm tra xem ảnh này có trùng lặp với ảnh trước không
            is_duplicate = False
            if len(faces_processed) > 0:
                # So sánh với tất cả ảnh đã xử lý
                for prev_face in faces_processed:
                    hist1 = cv2.calcHist([face_processed], [0], None, [256], [0, 256])
                    hist2 = cv2.calcHist([prev_face], [0], None, [256], [0, 256])
                    correlation = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
                    
                    if correlation > similarity_threshold:
                        is_duplicate = True
                        skipped_duplicates += 1
                        break
            
            if not is_duplicate:
                faces_processed.append(face_processed)
                labels.append(label_id)
                
                # Lưu ảnh nếu có yêu cầu
                if save_to_folder:
                    if not os.path.exists(save_to_folder):
                        os.makedirs(save_to_folder)
                    existing_images = [f for f in os.listdir(save_to_folder) 
                                      if f.startswith(f"{name}_") and f.endswith(('.jpg', '.jpeg', '.png'))]
                    next_number = len(existing_images) + saved_count + 1
                    image_filename = f"{name}_{next_number}.jpg"
                    image_path = os.path.join(save_to_folder, image_filename)
                    cv2.imwrite(image_path, image)
                    saved_count += 1
        
        if len(faces_processed) == 0:
            return {
                'success': False,
                'error': 'Không tìm thấy khuôn mặt hợp lệ trong ảnh',
                'processed': len(images),
                'unique_faces': 0,
                'no_face_count': no_face_count,
                'skipped_duplicates': skipped_duplicates
            }
        
        # Load dữ liệu cũ từ thư mục nếu có
        all_faces = []
        all_labels = []
        
        faces_folder = save_to_folder if save_to_folder else "faces"
        
        # Reset labels để load lại từ đầu (tránh trùng label)
        temp_label_to_name = {}
        temp_next_label_id = 0
        
        # Load tất cả ảnh từ thư mục (bao gồm cả ảnh cũ và ảnh mới vừa lưu)
        if os.path.exists(faces_folder):
            # Duyệt qua tất cả ảnh trong thư mục để load lại
            for image_path in Path(faces_folder).glob("*.*"):
                if image_path.suffix.lower() not in ['.jpg', '.jpeg', '.png', '.bmp']:
                    continue
                
                # Đọc ảnh
                img = cv2.imread(str(image_path))
                if img is None:
                    continue
                
                # Chuyển sang grayscale
                img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                
                # Phát hiện khuôn mặt
                face_rects = self.detect_faces(img)
                if len(face_rects) == 0:
                    continue
                
                # Lấy khuôn mặt đầu tiên
                (x, y, w, h) = face_rects[0]
                face_roi = img_gray[y:y+h, x:x+w]
                
                # Tiền xử lý
                face_proc = self.preprocess_face(face_roi)
                
                # Lấy tên từ tên file
                file_stem = image_path.stem
                if '_' in file_stem:
                    parts = file_stem.rsplit('_', 1)
                    if parts[1].isdigit():
                        img_name = parts[0]
                    else:
                        img_name = file_stem
                elif '-' in file_stem:
                    parts = file_stem.rsplit('-', 1)
                    if parts[1].isdigit():
                        img_name = parts[0]
                    else:
                        img_name = file_stem
                else:
                    img_name = file_stem
                
                # Gán label (sử dụng temp để tránh conflict)
                if img_name not in temp_label_to_name.values():
                    label_id = temp_next_label_id
                    temp_label_to_name[label_id] = img_name
                    temp_next_label_id += 1
                else:
                    label_id = [k for k, v in temp_label_to_name.items() if v == img_name][0]
                
                all_faces.append(face_proc)
                all_labels.append(label_id)
            
            # Cập nhật label_to_name và next_label_id
            self.label_to_name = temp_label_to_name
            self.next_label_id = temp_next_label_id
        else:
            # Nếu chưa có folder, chỉ dùng dữ liệu mới (đã được gán label ở trên)
            all_faces = faces_processed
            all_labels = labels
        
        # Train model với tất cả dữ liệu
        if len(all_faces) > 0:
            self.face_recognizer.train(all_faces, np.array(all_labels))
            self.known_face_names = list(self.label_to_name.values())
            self.save_trained_data()
        
        return {
            'success': True,
            'processed': len(images),
            'unique_faces': len(faces_processed),
            'saved_images': saved_count if save_to_folder else 0,
            'skipped_duplicates': skipped_duplicates,
            'no_face_count': no_face_count,
            'total_employees': len(self.known_face_names)
        }
    
    def add_face_from_image(self, image_path, name):
        """
        Thêm khuôn mặt mới từ ảnh
        """
        if not os.path.exists(image_path):
            print("File không tồn tại!")
            return False
        
        image = cv2.imread(image_path)
        if image is None:
            print("Không thể đọc ảnh!")
            return False
        
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.detect_faces(image)
        
        if len(faces) == 0:
            print("Không tìm thấy khuôn mặt trong ảnh!")
            return False
        
        # Lấy khuôn mặt đầu tiên
        (x, y, w, h) = faces[0]
        face_roi = gray[y:y+h, x:x+w]
        
        # Gán label
        if name not in self.label_to_name.values():
            label_id = self.next_label_id
            self.label_to_name[label_id] = name
            self.next_label_id += 1
        else:
            label_id = [k for k, v in self.label_to_name.items() if v == name][0]
        
        # Train lại với khuôn mặt mới
        if hasattr(self, '_training_faces'):
            self._training_faces.append(face_roi)
            self._training_labels.append(label_id)
        else:
            # Nếu chưa có dữ liệu, cần train lại từ đầu
            print("Cần train lại từ thư mục faces/")
            return False
        
        # Train lại
        self.face_recognizer.train(self._training_faces, np.array(self._training_labels))
        self.known_face_names = list(self.label_to_name.values())
        self.save_trained_data()
        
        print(f"Đã thêm khuôn mặt: {name}")
        return True
    
    def train_from_webcam(self, camera_index=0, faces_folder="faces", auto_capture_duration=8, capture_interval=0.3):
        """
        Train trực tiếp từ webcam - tự động quay video và chụp nhiều góc khuôn mặt
        Phù hợp cho hệ thống điểm danh nhân viên
        
        Args:
            auto_capture_duration: Thời gian tự động chụp (giây), mặc định 8 giây
            capture_interval: Khoảng thời gian giữa các lần chụp (giây), mặc định 0.3 giây
        """
        
        video_capture = cv2.VideoCapture(camera_index)
        
        if not video_capture.isOpened():
            print("Không thể mở camera!")
            return False
        
        # Tạo thư mục lưu ảnh nếu chưa có
        if not os.path.exists(faces_folder):
            os.makedirs(faces_folder)
        
        print("\n=== Train từ Webcam - Chế độ tự động ===")
        print("Nhấn 's' để bắt đầu quay video và tự động chụp nhiều góc")
        print("Nhấn 'n' để chuyển sang người tiếp theo")
        print("Nhấn 'q' để kết thúc train")
        print(f"Thời gian quay: {auto_capture_duration} giây, chụp mỗi {capture_interval} giây")
        print("Vui lòng xoay đầu để lấy nhiều góc khác nhau!")
        
        current_name = None
        capture_count = 0
        all_faces = []
        all_labels = []
        is_capturing = False
        capture_start_time = None
        last_capture_time = 0
        
        # Load dữ liệu đã train (nếu có)
        if len(self.label_to_name) > 0:
            print(f"\nĐã có {len(self.known_face_names)} người đã train: {', '.join(self.known_face_names)}")
        
        while True:
            ret, frame = video_capture.read()
            
            if not ret:
                break
            
            current_time = time.time()
            
            # Phát hiện khuôn mặt
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.detect_faces(frame)
            
            display_frame = frame.copy()
            
            # Vẽ khung quanh khuôn mặt
            for (x, y, w, h) in faces:
                color = (0, 255, 0) if not is_capturing else (0, 255, 255)
                cv2.rectangle(display_frame, (x, y), (x+w, y+h), color, 2)
            
            # Hiển thị thông tin
            info_text = []
            if current_name:
                info_text.append(f"Nhan vien: {current_name}")
            info_text.append(f"Da chup: {capture_count} anh")
            
            if is_capturing:
                elapsed = current_time - capture_start_time
                remaining = max(0, auto_capture_duration - elapsed)
                info_text.append(f"Dang quay video... {remaining:.1f}s")
                info_text.append("Vui long xoay dau de lay nhieu goc!")
            else:
                info_text.append("Nhan 's' de bat dau quay | 'n' de nguoi moi | 'q' de ket thuc")
            
            y_offset = 30
            for text in info_text:
                color = (0, 255, 255) if "Dang quay" in text else (0, 255, 0)
                cv2.putText(display_frame, text, (10, y_offset), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                y_offset += 25
            
            # Tự động chụp khi đang trong chế độ quay video
            if is_capturing and len(faces) > 0:
                # Kiểm tra xem đã đủ thời gian chưa
                if current_time - capture_start_time >= auto_capture_duration:
                    is_capturing = False
                    print(f"\n✓ Hoàn thành quay video cho {current_name}")
                    print(f"  Tổng cộng đã chụp: {capture_count} ảnh")
                # Kiểm tra xem đã đến lúc chụp chưa (theo interval)
                elif current_time - last_capture_time >= capture_interval:
                    # Lấy khuôn mặt đầu tiên
                    (x, y, w, h) = faces[0]
                    face_roi = gray[y:y+h, x:x+w]
                    
                    # Tiền xử lý
                    face_processed = self.preprocess_face(face_roi)
                    
                    # Kiểm tra xem ảnh này có khác biệt đáng kể so với ảnh trước không
                    # (để tránh chụp quá nhiều ảnh giống nhau)
                    should_capture = True
                    if len(all_faces) > 0 and current_name:
                        # So sánh với ảnh cuối cùng của cùng một người
                        last_face = all_faces[-1]
                        # Tính độ khác biệt bằng cách so sánh histogram
                        hist1 = cv2.calcHist([face_processed], [0], None, [256], [0, 256])
                        hist2 = cv2.calcHist([last_face], [0], None, [256], [0, 256])
                        correlation = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
                        # Nếu quá giống nhau (correlation > 0.95), bỏ qua
                        if correlation > 0.95:
                            should_capture = False
                    
                    if should_capture:
                        # Lưu ảnh vào thư mục
                        capture_count += 1
                        image_filename = f"{current_name}_{capture_count}.jpg"
                        image_path = os.path.join(faces_folder, image_filename)
                        
                        # Lưu ảnh gốc
                        face_image = frame[y:y+h, x:x+w]
                        cv2.imwrite(image_path, face_image)
                        
                        # Gán label
                        if current_name not in self.label_to_name.values():
                            label_id = self.next_label_id
                            self.label_to_name[label_id] = current_name
                            self.next_label_id += 1
                            if capture_count == 1:
                                print(f"\nTạo nhân viên mới: {current_name} (Label: {label_id})")
                        else:
                            label_id = [k for k, v in self.label_to_name.items() if v == current_name][0]
                        
                        # Thêm vào danh sách train
                        all_faces.append(face_processed)
                        all_labels.append(label_id)
                        
                        # Train ngay
                        if len(all_faces) > 0:
                            self.face_recognizer.train(all_faces, np.array(all_labels))
                            self.known_face_names = list(self.label_to_name.values())
                            self.save_trained_data()
                        
                        last_capture_time = current_time
                        # Hiển thị flash khi chụp
                        cv2.rectangle(display_frame, (0, 0), (display_frame.shape[1], display_frame.shape[0]), (0, 255, 255), 10)
            
            cv2.imshow('Train tu Webcam - Tu dong quay video', display_frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                break
            elif key == ord('n'):
                # Chuyển sang người mới
                if is_capturing:
                    is_capturing = False
                if current_name and capture_count > 0:
                    print(f"\nĐã train {capture_count} ảnh cho {current_name}")
                current_name = input("\nNhập tên nhân viên mới (hoặc Enter để tiếp tục): ").strip()
                if not current_name:
                    current_name = input("Vui lòng nhập tên nhân viên: ").strip()
                capture_count = 0
                print(f"Bắt đầu train cho: {current_name}")
                print("Nhấn 's' để bắt đầu quay video và tự động chụp!")
            elif key == ord('s'):
                if len(faces) == 0:
                    print("Không tìm thấy khuôn mặt! Vui lòng đảm bảo khuôn mặt trong khung.")
                    continue
                
                if not current_name:
                    current_name = input("\nNhập tên nhân viên: ").strip()
                    if not current_name:
                        print("Tên không hợp lệ!")
                        continue
                
                # Bắt đầu chế độ tự động chụp
                if not is_capturing:
                    is_capturing = True
                    capture_start_time = time.time()
                    last_capture_time = time.time()
                    print(f"\n=== Bắt đầu quay video cho {current_name} ===")
                    print(f"Vui lòng xoay đầu để lấy nhiều góc khác nhau trong {auto_capture_duration} giây...")
        
        video_capture.release()
        cv2.destroyAllWindows()
        
        if len(all_faces) > 0:
            print(f"\n=== Hoàn thành train ===")
            print(f"Tổng số người đã train: {len(set(all_labels))}")
            print(f"Tổng số ảnh đã train: {len(all_faces)}")
            print(f"Danh sách nhân viên: {', '.join(self.known_face_names)}")
            return True
        else:
            print("\nChưa có ảnh nào được train!")
            return False
    
    def list_employees(self):
        """
        Hiển thị danh sách nhân viên đã train
        """
        if len(self.known_face_names) == 0:
            print("Chưa có nhân viên nào được train!")
            return
        
        print(f"\n=== Danh sách nhân viên ({len(self.known_face_names)}) ===")
        for i, name in enumerate(self.known_face_names, 1):
            print(f"{i}. {name}")
    
    def checkin_face(self, image, employee_name=None, confidence_threshold=60, min_confidence_percent=60, check_duplicate=True):
        """
        Check-in bằng khuôn mặt
        
        Args:
            image: numpy array (BGR image) hoặc đường dẫn ảnh
            employee_name: Tên nhân viên (optional, nếu None thì sẽ nhận diện tự động)
            confidence_threshold: Ngưỡng confidence tối đa
            min_confidence_percent: Phần trăm tối thiểu để nhận diện
            check_duplicate: Kiểm tra xem đã check-in trong ngày chưa (mặc định: True)
        
        Returns:
            dict với thông tin kết quả check-in
        """
        # Đọc ảnh nếu là đường dẫn
        if isinstance(image, str):
            if not os.path.exists(image):
                return {
                    'success': False,
                    'error': 'File không tồn tại',
                    'employee_name': None
                }
            image = cv2.imread(image)
            if image is None:
                return {
                    'success': False,
                    'error': 'Không thể đọc ảnh',
                    'employee_name': None
                }
        
        # Chuyển sang grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Phát hiện khuôn mặt
        faces = self.detect_faces(image)
        
        if len(faces) == 0:
            return {
                'success': False,
                'error': 'Không tìm thấy khuôn mặt trong ảnh',
                'employee_name': None
            }
        
        # Lấy khuôn mặt đầu tiên
        (x, y, w, h) = faces[0]
        face_roi = gray[y:y+h, x:x+w]
        
        # Tiền xử lý
        face_processed = self.preprocess_face(face_roi)
        
        # Nhận diện
        recognized_name = None
        confidence_percent = 0
        
        if len(self.label_to_name) > 0:
            label_id, confidence = self.face_recognizer.predict(face_processed)
            
            if confidence < confidence_threshold:
                conf_percent = max(0, min(100, 100 - confidence * 0.8))
                
                if conf_percent >= min_confidence_percent:
                    recognized_name = self.label_to_name.get(label_id, "Unknown")
                    confidence_percent = conf_percent
        
        # Nếu có yêu cầu kiểm tra tên cụ thể
        if employee_name:
            if recognized_name != employee_name:
                return {
                    'success': False,
                    'error': f'Khuôn mặt không khớp với nhân viên {employee_name}',
                    'employee_name': recognized_name,
                    'confidence': confidence_percent,
                    'expected_name': employee_name
                }
        
        # Nếu không nhận diện được
        if not recognized_name or recognized_name == "Unknown":
            return {
                'success': False,
                'error': 'Không nhận diện được khuôn mặt hoặc không phải nhân viên đã đăng ký',
                'employee_name': None,
                'confidence': confidence_percent
            }
        
        # Kiểm tra xem đã check-in trong ngày chưa
        if check_duplicate:
            today = datetime.now().strftime("%Y-%m-%d")
            checkin_history = self.load_checkin_history()
            
            # Kiểm tra xem đã check-in chưa
            for record in checkin_history:
                if record.get('employee_name') == recognized_name and record.get('date') == today:
                    return {
                        'success': False,
                        'error': f'Nhân viên {recognized_name} đã check-in vào ngày hôm nay',
                        'employee_name': recognized_name,
                        'confidence': confidence_percent,
                        'previous_checkin': record.get('time'),
                        'already_checked_in': True
                    }
        
        # Lưu lịch sử check-in
        checkin_record = {
            'employee_name': recognized_name,
            'date': datetime.now().strftime("%Y-%m-%d"),
            'time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'confidence': round(confidence_percent, 2),
            'timestamp': datetime.now().isoformat()
        }
        
        self.save_checkin_record(checkin_record)
        
        return {
            'success': True,
            'message': f'Check-in thành công cho {recognized_name}',
            'employee_name': recognized_name,
            'confidence': confidence_percent,
            'date': checkin_record['date'],
            'time': checkin_record['time'],
            'checkin_record': checkin_record
        }
    
    def load_checkin_history(self, date=None):
        """
        Tải lịch sử check-in
        
        Args:
            date: Ngày cần lấy (format: YYYY-MM-DD), nếu None thì lấy tất cả
        
        Returns:
            List các record check-in
        """
        history_file = "checkin_history.json"
        
        if not os.path.exists(history_file):
            return []
        
        try:
            with open(history_file, 'r', encoding='utf-8') as f:
                history = json.load(f)
            
            if date:
                # Lọc theo ngày
                history = [record for record in history if record.get('date') == date]
            
            return history
        except Exception as e:
            print(f"Lỗi đọc lịch sử check-in: {e}")
            return []
    
    def save_checkin_record(self, record):
        """
        Lưu record check-in vào file
        """
        history_file = "checkin_history.json"
        
        # Tải lịch sử hiện có
        history = self.load_checkin_history()
        
        # Thêm record mới
        history.append(record)
        
        # Lưu lại
        try:
            with open(history_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Lỗi lưu lịch sử check-in: {e}")
    
    def get_checkin_status(self, employee_name, date=None):
        """
        Kiểm tra trạng thái check-in của nhân viên
        
        Args:
            employee_name: Tên nhân viên
            date: Ngày cần kiểm tra (format: YYYY-MM-DD), nếu None thì lấy hôm nay
        
        Returns:
            dict với thông tin check-in
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        history = self.load_checkin_history(date)
        
        # Tìm record của nhân viên trong ngày
        for record in history:
            if record.get('employee_name') == employee_name:
                return {
                    'checked_in': True,
                    'employee_name': employee_name,
                    'date': date,
                    'time': record.get('time'),
                    'confidence': record.get('confidence')
                }
        
        return {
            'checked_in': False,
            'employee_name': employee_name,
            'date': date
        }


def main():
    """
    Hàm main để chạy ứng dụng
    """
    face_rec = FaceRecognition()
    
    print("\n=== Face Recognition Application - Hệ thống điểm danh ===")
    print("1. Train từ webcam (Chụp ảnh trực tiếp)")
    print("2. Train model từ thư mục faces/")
    print("3. Nhận diện khuôn mặt trong ảnh")
    print("4. Nhận diện khuôn mặt trong video/webcam (Điểm danh)")
    print("5. Xem danh sách nhân viên")
    print("6. Chỉ phát hiện khuôn mặt trong ảnh")
    print("7. Thoát")
    
    while True:
        choice = input("\nChọn chức năng (1-7): ")
        
        if choice == '1':
            # Train từ webcam
            camera_input = input("Nhập số camera (Enter = 0): ")
            camera_index = 0 if camera_input == "" else int(camera_input)
            face_rec.train_from_webcam(camera_index)
        
        elif choice == '2':
            print("\nĐang train model từ thư mục faces/...")
            face_rec.train_from_folder()
        
        elif choice == '3':
            if len(face_rec.label_to_name) == 0:
                print("Chưa có dữ liệu train! Vui lòng train trước (chọn 1 hoặc 2).")
                continue
            
            image_path = input("Nhập đường dẫn ảnh: ")
            result_image, results = face_rec.recognize_face_in_image(image_path)
            
            if result_image is not None:
                print(f"\nTìm thấy {len(results)} khuôn mặt:")
                for r in results:
                    print(f"  - {r['name']} (Độ chính xác: {r['confidence']:.1f}%)")
                cv2.imshow('Kết quả', result_image)
                cv2.waitKey(0)
                cv2.destroyAllWindows()
        
        elif choice == '4':
            if len(face_rec.label_to_name) == 0:
                print("Chưa có dữ liệu train! Vui lòng train trước (chọn 1 hoặc 2).")
                continue
            
            source = input("Nhập số camera (0, 1, 2...) hoặc đường dẫn video (Enter = 0): ")
            if source == "":
                source = 0
            else:
                try:
                    source = int(source)
                except:
                    pass
            print("\n=== Chế độ điểm danh ===")
            print("Nhấn 'q' để thoát")
            face_rec.recognize_face_in_video(source)
        
        elif choice == '5':
            face_rec.list_employees()
        
        elif choice == '6':
            image_path = input("Nhập đường dẫn ảnh: ")
            result_image, count = face_rec.detect_faces_in_image(image_path)
            
            if result_image is not None:
                print(f"\nTìm thấy {count} khuôn mặt")
                cv2.imshow('Kết quả', result_image)
                cv2.waitKey(0)
                cv2.destroyAllWindows()
        
        elif choice == '7':
            print("Thoát ứng dụng!")
            break
        
        else:
            print("Lựa chọn không hợp lệ!")


if __name__ == "__main__":
    main()
