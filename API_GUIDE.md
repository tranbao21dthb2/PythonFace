# Hướng dẫn sử dụng Face Recognition API

API server để kết nối từ điện thoại và thực hiện quét khuôn mặt.

## Cài đặt

1. Cài đặt thư viện:
```bash
pip install -r requirements.txt
```

2. Chạy API server:
```bash
python face_recognition_api.py
```

Server sẽ chạy tại: `http://0.0.0.0:5000`

## Lấy IP máy tính

Để kết nối từ điện thoại, bạn cần biết IP của máy tính:

### Windows:
```bash
ipconfig
```
Tìm dòng "IPv4 Address" (ví dụ: 192.168.1.100)

### Mac/Linux:
```bash
ifconfig
```
hoặc
```bash
ip addr
```

Sau đó truy cập từ điện thoại: `http://[IP_MÁY_TÍNH]:5000`

## API Endpoints

### 1. Kiểm tra trạng thái
```
GET /api/status
```

**Response:**
```json
{
  "status": "ok",
  "message": "Face Recognition API đang hoạt động",
  "employees_count": 5,
  "employees": ["Bao", "Nam", "Lan", ...]
}
```

### 2. Lấy danh sách nhân viên
```
GET /api/employees
```

**Response:**
```json
{
  "success": true,
  "count": 5,
  "employees": ["Bao", "Nam", "Lan", ...]
}
```

### 3. Nhận diện khuôn mặt
```
POST /api/recognize
Content-Type: application/json
```

**Request Body:**
```json
{
  "image": "base64_string_của_ảnh"
}
```

**Response:**
```json
{
  "success": true,
  "faces_found": 1,
  "results": [
    {
      "name": "Bao",
      "confidence": 85.5,
      "location": {
        "x": 100,
        "y": 150,
        "width": 200,
        "height": 200
      }
    }
  ],
  "result_image": "base64_string_ảnh_đã_vẽ_khung",
  "timestamp": "20240101_120000"
}
```

### 4. Chỉ phát hiện khuôn mặt (không nhận diện)
```
POST /api/detect
Content-Type: application/json
```

**Request Body:**
```json
{
  "image": "base64_string_của_ảnh"
}
```

### 5. Train từ ảnh
```
POST /api/train
Content-Type: application/json
```

**Request Body:**
```json
{
  "image": "base64_string_của_ảnh",
  "name": "Tên nhân viên"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Đã train thành công cho Bao",
  "image_saved": "Bao_1.jpg",
  "total_employees": 5
}
```

### 6. Train nhiều ảnh cùng lúc
```
POST /api/train/batch
Content-Type: application/json
```

**Request Body:**
```json
{
  "name": "Bao",
  "images": [
    "base64_string_ảnh_1",
    "base64_string_ảnh_2",
    "base64_string_ảnh_3"
  ]
}
```

## Ví dụ sử dụng từ JavaScript (React Native / Web)

### Nhận diện khuôn mặt:
```javascript
async function recognizeFace(imageBase64) {
  try {
    const response = await fetch('http://192.168.1.100:5000/api/recognize', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        image: imageBase64
      })
    });
    
    const data = await response.json();
    
    if (data.success) {
      console.log('Kết quả:', data.results);
      data.results.forEach(result => {
        console.log(`${result.name}: ${result.confidence}%`);
      });
    } else {
      console.error('Lỗi:', data.error);
    }
  } catch (error) {
    console.error('Lỗi kết nối:', error);
  }
}
```

### Train nhân viên mới:
```javascript
async function trainEmployee(imageBase64, name) {
  try {
    const response = await fetch('http://192.168.1.100:5000/api/train', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        image: imageBase64,
        name: name
      })
    });
    
    const data = await response.json();
    
    if (data.success) {
      console.log('Train thành công:', data.message);
    } else {
      console.error('Lỗi:', data.error);
    }
  } catch (error) {
    console.error('Lỗi kết nối:', error);
  }
}
```

## Ví dụ sử dụng từ Python

```python
import requests
import base64

# Đọc ảnh và chuyển sang base64
with open('test_image.jpg', 'rb') as f:
    image_base64 = base64.b64encode(f.read()).decode('utf-8')

# Nhận diện
response = requests.post('http://localhost:5000/api/recognize', 
                         json={'image': image_base64})
result = response.json()

print(result)
```

## Lưu ý bảo mật

- API hiện tại chạy ở chế độ debug và cho phép CORS từ mọi nguồn
- Để sử dụng trong production, nên:
  - Tắt debug mode
  - Cấu hình CORS chỉ cho phép domain cụ thể
  - Thêm authentication nếu cần
  - Sử dụng HTTPS

## Xử lý lỗi

Tất cả API trả về status code:
- `200`: Thành công
- `400`: Lỗi dữ liệu đầu vào
- `500`: Lỗi server

Response luôn có format:
```json
{
  "success": true/false,
  "error": "Mô tả lỗi" (nếu có),
  ...
}
```

