"""
Face Recognition API Server
API để kết nối từ điện thoại và thực hiện quét khuôn mặt
Sử dụng OpenCV và NumPy - không cần dlib hay face_recognition
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import cv2
import numpy as np
import base64
from PIL import Image
import io
import os
from datetime import datetime
from face_recognition_app import FaceRecognition

app = Flask(__name__)
CORS(app)  # Cho phép kết nối từ mọi nguồn

# Khởi tạo Face Recognition
face_rec = FaceRecognition()

# Thư mục lưu ảnh upload
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


def base64_to_image(base64_string):
    """
    Chuyển đổi base64 string thành OpenCV image
    """
    try:
        # Loại bỏ phần header nếu có (data:image/jpeg;base64,...)
        if ',' in base64_string:
            base64_string = base64_string.split(',')[1]
        
        # Decode base64
        image_data = base64.b64decode(base64_string)
        
        # Chuyển thành PIL Image
        image = Image.open(io.BytesIO(image_data))
        
        # Chuyển sang RGB nếu cần
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Chuyển sang numpy array
        image_array = np.array(image)
        
        # Chuyển RGB sang BGR (OpenCV dùng BGR)
        image_bgr = cv2.cvtColor(image_array, cv2.COLOR_RGB2BGR)
        
        return image_bgr
    except Exception as e:
        print(f"Lỗi chuyển đổi ảnh: {str(e)}")
        return None


def image_to_base64(image):
    """
    Chuyển đổi OpenCV image thành base64 string
    """
    try:
        # Chuyển BGR sang RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Chuyển sang PIL Image
        pil_image = Image.fromarray(image_rgb)
        
        # Lưu vào buffer
        buffer = io.BytesIO()
        pil_image.save(buffer, format='JPEG')
        
        # Encode base64
        image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        return image_base64
    except Exception as e:
        print(f"Lỗi chuyển đổi ảnh: {str(e)}")
        return None


@app.route('/api/status', methods=['GET'])
def status():
    """
    Kiểm tra trạng thái API và số lượng nhân viên đã train
    """
    return jsonify({
        'status': 'ok',
        'message': 'Face Recognition API đang hoạt động',
        'employees_count': len(face_rec.known_face_names),
        'employees': face_rec.known_face_names
    })


@app.route('/api/employees', methods=['GET'])
def get_employees():
    """
    Lấy danh sách nhân viên đã train
    """
    return jsonify({
        'success': True,
        'count': len(face_rec.known_face_names),
        'employees': face_rec.known_face_names
    })


@app.route('/api/recognize', methods=['POST'])
def recognize():
    """
    Nhận diện khuôn mặt từ ảnh
    Nhận: JSON với field 'image' (base64 string)
    Optional: 'return_immediately' (bool) - Trả về ngay khi nhận diện được (mặc định: True)
    Trả về: Kết quả nhận diện
    """
    try:
        data = request.get_json()
        
        if not data or 'image' not in data:
            return jsonify({
                'success': False,
                'error': 'Thiếu dữ liệu ảnh. Vui lòng gửi JSON với field "image" (base64 string)'
            }), 400
        
        # Kiểm tra có muốn trả về ngay không
        return_immediately = data.get('return_immediately', True)
        
        # Chuyển đổi base64 thành image
        image = base64_to_image(data['image'])
        
        if image is None:
            return jsonify({
                'success': False,
                'error': 'Không thể đọc ảnh. Vui lòng kiểm tra định dạng base64'
            }), 400
        
        # Lưu ảnh tạm để debug (tùy chọn)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_path = os.path.join(UPLOAD_FOLDER, f"recognize_{timestamp}.jpg")
        cv2.imwrite(temp_path, image)
        
        # Nhận diện khuôn mặt
        result_image, results = face_rec.recognize_face_in_image(temp_path)
        
        # Xóa ảnh tạm
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        if result_image is None:
            return jsonify({
                'success': False,
                'error': 'Không tìm thấy khuôn mặt trong ảnh'
            }), 400
        
        # Chuẩn bị kết quả
        recognition_results = []
        recognized_faces = []  # Khuôn mặt đã nhận diện được (không phải Unknown)
        unknown_faces = []      # Khuôn mặt chưa nhận diện được
        
        for r in results:
            result_item = {
                'name': r['name'],
                'confidence': round(r['confidence'], 2),
                'location': {
                    'x': int(r['location'][0]),
                    'y': int(r['location'][1]),
                    'width': int(r['location'][2]),
                    'height': int(r['location'][3])
                }
            }
            recognition_results.append(result_item)
            
            # Phân loại: đã nhận diện được hay chưa
            if r['name'] != 'Unknown' and r['confidence'] > 0:
                recognized_faces.append(result_item)
            else:
                unknown_faces.append(result_item)
        
        # Nếu có yêu cầu trả về ngay và đã nhận diện được ít nhất 1 người
        if return_immediately and len(recognized_faces) > 0:
            # Trả về ngay với kết quả đã nhận diện được
            result_base64 = image_to_base64(result_image) if result_image is not None else None
            
            return jsonify({
                'success': True,
                'recognized': True,  # Đã nhận diện được
                'faces_found': len(results),
                'recognized_count': len(recognized_faces),
                'results': recognized_faces,  # Chỉ trả về những người đã nhận diện được
                'unknown_faces': unknown_faces,  # Thông tin về khuôn mặt chưa nhận diện được (nếu có)
                'result_image': result_base64,
                'timestamp': timestamp,
                'message': f'Đã nhận diện được {len(recognized_faces)} người'
            })
        
        # Trả về tất cả kết quả (bao gồm cả Unknown)
        result_base64 = image_to_base64(result_image) if result_image is not None else None
        
        return jsonify({
            'success': True,
            'recognized': len(recognized_faces) > 0,  # Có nhận diện được không
            'faces_found': len(results),
            'recognized_count': len(recognized_faces),
            'results': recognition_results,  # Tất cả kết quả
            'result_image': result_base64,
            'timestamp': timestamp
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Lỗi xử lý: {str(e)}'
        }), 500


@app.route('/api/detect', methods=['POST'])
def detect():
    """
    Chỉ phát hiện khuôn mặt (không nhận diện)
    """
    try:
        data = request.get_json()
        
        if not data or 'image' not in data:
            return jsonify({
                'success': False,
                'error': 'Thiếu dữ liệu ảnh'
            }), 400
        
        image = base64_to_image(data['image'])
        
        if image is None:
            return jsonify({
                'success': False,
                'error': 'Không thể đọc ảnh'
            }), 400
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_path = os.path.join(UPLOAD_FOLDER, f"detect_{timestamp}.jpg")
        cv2.imwrite(temp_path, image)
        
        result_image, count = face_rec.detect_faces_in_image(temp_path)
        
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        if result_image is None:
            return jsonify({
                'success': False,
                'error': 'Lỗi xử lý ảnh'
            }), 400
        
        result_base64 = image_to_base64(result_image)
        
        return jsonify({
            'success': True,
            'faces_count': count,
            'result_image': result_base64,
            'timestamp': timestamp
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Lỗi xử lý: {str(e)}'
        }), 500


@app.route('/api/train', methods=['POST'])
def train():
    """
    Train thêm nhân viên từ ảnh upload
    Nhận: JSON với 'image' (base64) và 'name' (tên nhân viên)
    """
    try:
        data = request.get_json()
        
        if not data or 'image' not in data or 'name' not in data:
            return jsonify({
                'success': False,
                'error': 'Thiếu dữ liệu. Cần có "image" (base64) và "name" (tên nhân viên)'
            }), 400
        
        name = data['name'].strip()
        if not name:
            return jsonify({
                'success': False,
                'error': 'Tên nhân viên không hợp lệ'
            }), 400
        
        image = base64_to_image(data['image'])
        
        if image is None:
            return jsonify({
                'success': False,
                'error': 'Không thể đọc ảnh'
            }), 400
        
        # Lưu ảnh vào thư mục faces
        faces_folder = "faces"
        if not os.path.exists(faces_folder):
            os.makedirs(faces_folder)
        
        # Đếm số ảnh hiện có của người này
        existing_images = [f for f in os.listdir(faces_folder) 
                          if f.startswith(f"{name}_") and f.endswith(('.jpg', '.jpeg', '.png'))]
        next_number = len(existing_images) + 1
        
        # Lưu ảnh
        image_filename = f"{name}_{next_number}.jpg"
        image_path = os.path.join(faces_folder, image_filename)
        cv2.imwrite(image_path, image)
        
        # Train lại từ thư mục
        success = face_rec.train_from_folder(faces_folder)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Đã train thành công cho {name}',
                'image_saved': image_filename,
                'total_employees': len(face_rec.known_face_names)
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Không tìm thấy khuôn mặt trong ảnh hoặc lỗi train'
            }), 400
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Lỗi xử lý: {str(e)}'
        }), 500


@app.route('/api/register', methods=['POST'])
def register():
    """
    Đăng ký khuôn mặt mới từ app điện thoại
    Nhận: JSON với 'images' (array of base64) và 'name'
    Tự động loại bỏ ảnh trùng lặp và train với nhiều góc khác nhau
    """
    try:
        data = request.get_json()
        
        if not data or 'images' not in data or 'name' not in data:
            return jsonify({
                'success': False,
                'error': 'Thiếu dữ liệu. Cần có "images" (array) và "name"'
            }), 400
        
        name = data['name'].strip()
        if not name:
            return jsonify({
                'success': False,
                'error': 'Tên không hợp lệ'
            }), 400
        
        images_base64 = data['images']
        
        if not isinstance(images_base64, list) or len(images_base64) == 0:
            return jsonify({
                'success': False,
                'error': 'images phải là array không rỗng'
            }), 400
        
        if len(images_base64) < 3:
            return jsonify({
                'success': False,
                'error': 'Cần ít nhất 3 ảnh để đăng ký (khuyến nghị 10-20 ảnh với nhiều góc khác nhau)'
            }), 400
        
        # Chuyển đổi tất cả ảnh base64 thành numpy arrays
        images = []
        errors = []
        
        for idx, img_base64 in enumerate(images_base64):
            try:
                image = base64_to_image(img_base64)
                if image is None:
                    errors.append(f"Ảnh {idx+1}: Không thể đọc")
                    continue
                images.append(image)
            except Exception as e:
                errors.append(f"Ảnh {idx+1}: {str(e)}")
        
        if len(images) == 0:
            return jsonify({
                'success': False,
                'error': 'Không có ảnh nào hợp lệ',
                'errors': errors
            }), 400
        
        # Sử dụng method train_from_images với khả năng loại bỏ trùng lặp
        similarity_threshold = data.get('similarity_threshold', 0.95)
        result = face_rec.train_from_images(
            images=images,
            name=name,
            similarity_threshold=similarity_threshold,
            save_to_folder="faces"
        )
        
        if result['success']:
            return jsonify({
                'success': True,
                'message': f'Đã đăng ký thành công cho {name}',
                'processed': result['processed'],
                'unique_faces': result['unique_faces'],
                'saved_images': result['saved_images'],
                'skipped_duplicates': result['skipped_duplicates'],
                'no_face_count': result['no_face_count'],
                'total_employees': result['total_employees'],
                'errors': errors if errors else None
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Lỗi không xác định'),
                'processed': result.get('processed', 0),
                'unique_faces': result.get('unique_faces', 0),
                'no_face_count': result.get('no_face_count', 0),
                'skipped_duplicates': result.get('skipped_duplicates', 0),
                'errors': errors if errors else None
            }), 400
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Lỗi xử lý: {str(e)}'
        }), 500


@app.route('/api/train/batch', methods=['POST'])
def train_batch():
    """
    Train nhiều ảnh cùng lúc cho một người (API cũ, giữ lại để tương thích)
    Nhận: JSON với 'images' (array of base64) và 'name'
    """
    try:
        data = request.get_json()
        
        if not data or 'images' not in data or 'name' not in data:
            return jsonify({
                'success': False,
                'error': 'Thiếu dữ liệu. Cần có "images" (array) và "name"'
            }), 400
        
        name = data['name'].strip()
        images_base64 = data['images']
        
        if not isinstance(images_base64, list) or len(images_base64) == 0:
            return jsonify({
                'success': False,
                'error': 'images phải là array không rỗng'
            }), 400
        
        # Chuyển đổi tất cả ảnh
        images = []
        errors = []
        
        for idx, img_base64 in enumerate(images_base64):
            try:
                image = base64_to_image(img_base64)
                if image is None:
                    errors.append(f"Ảnh {idx+1}: Không thể đọc")
                    continue
                images.append(image)
            except Exception as e:
                errors.append(f"Ảnh {idx+1}: {str(e)}")
        
        if len(images) == 0:
            return jsonify({
                'success': False,
                'error': 'Không có ảnh nào hợp lệ',
                'errors': errors
            }), 400
        
        # Sử dụng method train_from_images
        result = face_rec.train_from_images(
            images=images,
            name=name,
            similarity_threshold=0.95,
            save_to_folder="faces"
        )
        
        if result['success']:
            return jsonify({
                'success': True,
                'message': f'Đã train thành công cho {name}',
                'processed': result['processed'],
                'unique_faces': result['unique_faces'],
                'saved_images': result['saved_images'],
                'skipped_duplicates': result['skipped_duplicates'],
                'no_face_count': result['no_face_count'],
                'total_employees': result['total_employees'],
                'errors': errors if errors else None
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Lỗi không xác định'),
                'errors': errors if errors else None
            }), 400
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Lỗi xử lý: {str(e)}'
        }), 500


@app.route('/api/employee/<name>', methods=['DELETE'])
def delete_employee(name):
    """
    Xóa nhân viên khỏi hệ thống
    """
    try:
        if name not in face_rec.known_face_names:
            return jsonify({
                'success': False,
                'error': f'Không tìm thấy nhân viên: {name}'
            }), 404
        
        # Xóa ảnh trong thư mục faces
        faces_folder = "faces"
        if os.path.exists(faces_folder):
            import glob
            pattern = os.path.join(faces_folder, f"{name}_*")
            deleted_files = []
            for file_path in glob.glob(pattern):
                try:
                    os.remove(file_path)
                    deleted_files.append(os.path.basename(file_path))
                except Exception as e:
                    print(f"Không thể xóa {file_path}: {e}")
        
        # Train lại từ thư mục (sẽ tự động loại bỏ nhân viên đã xóa)
        face_rec.train_from_folder(faces_folder)
        
        return jsonify({
            'success': True,
            'message': f'Đã xóa nhân viên: {name}',
            'deleted_files': deleted_files,
            'total_employees': len(face_rec.known_face_names)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Lỗi xử lý: {str(e)}'
        }), 500


@app.route('/api/checkin', methods=['POST'])
def checkin():
    """
    Check-in bằng khuôn mặt
    Nhận: JSON với 'image' (base64) và optional 'employee_name'
    """
    try:
        data = request.get_json()
        
        if not data or 'image' not in data:
            return jsonify({
                'success': False,
                'error': 'Thiếu dữ liệu ảnh. Cần có "image" (base64 string)'
            }), 400
        
        # Chuyển đổi base64 thành image
        image = base64_to_image(data['image'])
        
        if image is None:
            return jsonify({
                'success': False,
                'error': 'Không thể đọc ảnh. Vui lòng kiểm tra định dạng base64'
            }), 400
        
        # Lấy tham số optional
        employee_name = data.get('employee_name', None)  # Nếu có thì kiểm tra khớp
        confidence_threshold = data.get('confidence_threshold', 60)
        min_confidence_percent = data.get('min_confidence_percent', 60)
        check_duplicate = data.get('check_duplicate', True)  # Mặc định kiểm tra trùng
        
        # Thực hiện check-in
        result = face_rec.checkin_face(
            image=image,
            employee_name=employee_name,
            confidence_threshold=confidence_threshold,
            min_confidence_percent=min_confidence_percent,
            check_duplicate=check_duplicate
        )
        
        if result['success']:
            return jsonify({
                'success': True,
                'message': result['message'],
                'employee_name': result['employee_name'],
                'confidence': result['confidence'],
                'date': result['date'],
                'time': result['time'],
                'checkin_record': result['checkin_record']
            })
        else:
            status_code = 400
            if result.get('already_checked_in'):
                status_code = 409  # Conflict - đã check-in rồi
            
            return jsonify({
                'success': False,
                'error': result['error'],
                'employee_name': result.get('employee_name'),
                'confidence': result.get('confidence', 0),
                'already_checked_in': result.get('already_checked_in', False),
                'previous_checkin': result.get('previous_checkin')
            }), status_code
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Lỗi xử lý: {str(e)}'
        }), 500


@app.route('/api/checkin/status', methods=['GET'])
def checkin_status():
    """
    Kiểm tra trạng thái check-in của nhân viên
    Query params: employee_name (required), date (optional, format: YYYY-MM-DD)
    """
    try:
        employee_name = request.args.get('employee_name')
        date = request.args.get('date', None)
        
        if not employee_name:
            return jsonify({
                'success': False,
                'error': 'Thiếu tham số employee_name'
            }), 400
        
        result = face_rec.get_checkin_status(employee_name, date)
        
        return jsonify({
            'success': True,
            **result
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Lỗi xử lý: {str(e)}'
        }), 500


@app.route('/api/checkin/history', methods=['GET'])
def checkin_history():
    """
    Lấy lịch sử check-in
    Query params: date (optional, format: YYYY-MM-DD), employee_name (optional)
    """
    try:
        date = request.args.get('date', None)
        employee_name = request.args.get('employee_name', None)
        
        history = face_rec.load_checkin_history(date)
        
        # Lọc theo nhân viên nếu có
        if employee_name:
            history = [record for record in history if record.get('employee_name') == employee_name]
        
        return jsonify({
            'success': True,
            'count': len(history),
            'history': history
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Lỗi xử lý: {str(e)}'
        }), 500


@app.route('/api/health', methods=['GET'])
def health():
    """
    Health check endpoint
    """
    return jsonify({
        'status': 'healthy',
        'service': 'Face Recognition API'
    })


@app.route('/', methods=['GET'])
def index():
    """
    Trang chủ - test kết nối đơn giản
    """
    return jsonify({
        'message': 'Face Recognition API đang chạy!',
        'endpoints': {
            'GET /api/status': 'Kiểm tra trạng thái và danh sách nhân viên',
            'GET /api/employees': 'Lấy danh sách nhân viên',
            'GET /api/health': 'Health check',
            'POST /api/recognize': 'Nhận diện khuôn mặt từ ảnh',
            'POST /api/detect': 'Chỉ phát hiện khuôn mặt (không nhận diện)',
            'POST /api/train': 'Train từ 1 ảnh',
            'POST /api/train/batch': 'Train nhiều ảnh (API cũ)',
            'POST /api/register': 'Đăng ký khuôn mặt mới từ app (khuyến nghị)',
            'POST /api/checkin': 'Check-in bằng khuôn mặt',
            'GET /api/checkin/status': 'Kiểm tra trạng thái check-in',
            'GET /api/checkin/history': 'Lấy lịch sử check-in',
            'DELETE /api/employee/<name>': 'Xóa nhân viên'
        },
        'employees_count': len(face_rec.known_face_names)
    })


@app.route('/api/test', methods=['GET'])
def test():
    """
    Endpoint test đơn giản
    """
    return jsonify({
        'success': True,
        'message': 'API đang hoạt động bình thường!',
        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })


if __name__ == '__main__':
    import socket
    
    def get_local_ip():
        """Lấy IP local của máy tính"""
        try:
            # Kết nối tạm thời để lấy IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "localhost"
    
    local_ip = get_local_ip()
    
    print("\n" + "="*60)
    print("Face Recognition API Server")
    print("="*60)
    print(f"\n✓ Đã load {len(face_rec.known_face_names)} nhân viên")
    print("\n📡 API Endpoints:")
    print("  GET  /                        - Trang chủ")
    print("  GET  /api/test                - Test kết nối")
    print("  GET  /api/status              - Kiểm tra trạng thái")
    print("  GET  /api/employees           - Danh sách nhân viên")
    print("  GET  /api/health              - Health check")
    print("  POST /api/recognize           - Nhận diện khuôn mặt")
    print("  POST /api/detect              - Chỉ phát hiện khuôn mặt")
    print("  POST /api/train               - Train từ 1 ảnh")
    print("  POST /api/train/batch         - Train nhiều ảnh (API cũ)")
    print("  POST /api/register            - Đăng ký khuôn mặt mới (khuyến nghị)")
    print("  POST /api/checkin             - Check-in bằng khuôn mặt")
    print("  GET  /api/checkin/status      - Kiểm tra trạng thái check-in")
    print("  GET  /api/checkin/history     - Lấy lịch sử check-in")
    print("  DELETE /api/employee/<name>   - Xóa nhân viên")
    print("\n🌐 Server đang chạy tại:")
    print(f"   - Local:  http://localhost:5000")
    print(f"   - LAN:    http://{local_ip}:5000")
    print(f"\n📱 Để truy cập từ điện thoại:")
    print(f"   Sử dụng URL: http://{local_ip}:5000")
    print(f"\n⚠️  Lưu ý:")
    print("   - Đảm bảo điện thoại và máy tính cùng mạng WiFi")
    print("   - Nếu không kết nối được, kiểm tra Firewall")
    print("   - Test kết nối: http://" + local_ip + ":5000/api/test")
    print("\n🛑 Nhấn Ctrl+C để dừng server")
    print("="*60 + "\n")
    
    try:
        # Chạy server (0.0.0.0 để có thể truy cập từ mạng LAN)
        app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
    except OSError as e:
        if "Address already in use" in str(e):
            print("\n❌ Lỗi: Port 5000 đã được sử dụng!")
            print("   Giải pháp:")
            print("   1. Đóng ứng dụng khác đang dùng port 5000")
            print("   2. Hoặc thay đổi port trong code (port=5001)")
        else:
            print(f"\n❌ Lỗi: {e}")
