# 📱 Tài liệu tích hợp API - Hệ thống Check-in bằng khuôn mặt

## 📋 Mục lục
1. [Tổng quan](#tổng-quan)
2. [Cấu hình cơ bản](#cấu-hình-cơ-bản)
3. [API Endpoints](#api-endpoints)
4. [Flow tích hợp](#flow-tích-hợp)
5. [Ví dụ code](#ví-dụ-code)
6. [Error Handling](#error-handling)
7. [Best Practices](#best-practices)

---

## 🎯 Tổng quan

Hệ thống Face Recognition API cho phép:
- ✅ Nhận diện khuôn mặt nhân viên
- ✅ Check-in bằng khuôn mặt
- ✅ Kiểm tra trạng thái check-in
- ✅ Lấy lịch sử check-in

**Base URL**: 
- Development: `http://localhost:5000`
- Production: `http://your-server-ip:5000`

**Format**: Tất cả API trả về JSON

---

## ⚙️ Cấu hình cơ bản

### 1. Kiểm tra kết nối

Trước khi tích hợp, kiểm tra API có hoạt động không:

```javascript
// Test kết nối
fetch('http://your-server:5000/api/health')
  .then(res => res.json())
  .then(data => console.log('API Status:', data));
```

### 2. Format ảnh

- **Format**: Base64 string
- **Có thể có hoặc không có header**: `data:image/jpeg;base64,`
- **Khuyến nghị**: Loại bỏ header trước khi gửi để giảm kích thước

```javascript
// Chuyển đổi ảnh sang base64
function imageToBase64(imageFile) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      // Loại bỏ header nếu có
      const base64 = reader.result.includes(',') 
        ? reader.result.split(',')[1] 
        : reader.result;
      resolve(base64);
    };
    reader.onerror = reject;
    reader.readAsDataURL(imageFile);
  });
}
```

---

## 🔌 API Endpoints

### 1. Check-in bằng khuôn mặt

**Endpoint**: `POST /api/checkin`

**Mô tả**: Xác thực khuôn mặt và thực hiện check-in cho nhân viên

**Request Body**:
```json
{
  "image": "base64_string_here",
  "employee_name": "EMP5252",  // Optional: nếu có thì kiểm tra khớp
  "confidence_threshold": 60,   // Optional: mặc định 60
  "min_confidence_percent": 60, // Optional: mặc định 60
  "check_duplicate": true       // Optional: kiểm tra trùng (mặc định: true)
}
```

**Response thành công (200)**:
```json
{
  "success": true,
  "message": "Check-in thành công cho EMP5252",
  "employee_name": "EMP5252",
  "confidence": 85.5,
  "date": "2024-01-15",
  "time": "2024-01-15 08:30:45",
  "checkin_record": {
    "employee_name": "EMP5252",
    "date": "2024-01-15",
    "time": "2024-01-15 08:30:45",
    "confidence": 85.5,
    "timestamp": "2024-01-15T08:30:45.123456"
  }
}
```

**Response lỗi - Đã check-in rồi (409)**:
```json
{
  "success": false,
  "error": "Nhân viên EMP5252 đã check-in vào ngày hôm nay",
  "employee_name": "EMP5252",
  "confidence": 85.5,
  "already_checked_in": true,
  "previous_checkin": "2024-01-15 08:30:45"
}
```

**Response lỗi - Không nhận diện được (400)**:
```json
{
  "success": false,
  "error": "Không nhận diện được khuôn mặt hoặc không phải nhân viên đã đăng ký",
  "employee_name": null,
  "confidence": 0,
  "already_checked_in": false
}
```

**Response lỗi - Khuôn mặt không khớp (400)**:
```json
{
  "success": false,
  "error": "Khuôn mặt không khớp với nhân viên EMP5252",
  "employee_name": "EMP5253",
  "confidence": 75.2,
  "expected_name": "EMP5252",
  "already_checked_in": false
}
```

---

### 2. Kiểm tra trạng thái check-in

**Endpoint**: `GET /api/checkin/status`

**Mô tả**: Kiểm tra xem nhân viên đã check-in trong ngày chưa

**Query Parameters**:
- `employee_name` (required): Tên nhân viên
- `date` (optional): Ngày cần kiểm tra (format: YYYY-MM-DD), mặc định: hôm nay

**Ví dụ**:
```
GET /api/checkin/status?employee_name=EMP5252
GET /api/checkin/status?employee_name=EMP5252&date=2024-01-15
```

**Response**:
```json
{
  "success": true,
  "checked_in": true,
  "employee_name": "EMP5252",
  "date": "2024-01-15",
  "time": "2024-01-15 08:30:45",
  "confidence": 85.5
}
```

**Nếu chưa check-in**:
```json
{
  "success": true,
  "checked_in": false,
  "employee_name": "EMP5252",
  "date": "2024-01-15"
}
```

---

### 3. Lấy lịch sử check-in

**Endpoint**: `GET /api/checkin/history`

**Mô tả**: Lấy lịch sử check-in (có thể lọc theo ngày hoặc nhân viên)

**Query Parameters**:
- `date` (optional): Ngày cần lấy (format: YYYY-MM-DD)
- `employee_name` (optional): Tên nhân viên

**Ví dụ**:
```
GET /api/checkin/history
GET /api/checkin/history?date=2024-01-15
GET /api/checkin/history?employee_name=EMP5252
GET /api/checkin/history?date=2024-01-15&employee_name=EMP5252
```

**Response**:
```json
{
  "success": true,
  "count": 5,
  "history": [
    {
      "employee_name": "EMP5252",
      "date": "2024-01-15",
      "time": "2024-01-15 08:30:45",
      "confidence": 85.5,
      "timestamp": "2024-01-15T08:30:45.123456"
    },
    {
      "employee_name": "EMP5253",
      "date": "2024-01-15",
      "time": "2024-01-15 08:32:10",
      "confidence": 90.2,
      "timestamp": "2024-01-15T08:32:10.789012"
    }
  ]
}
```

---

### 4. Lấy danh sách nhân viên

**Endpoint**: `GET /api/employees`

**Mô tả**: Lấy danh sách tất cả nhân viên đã đăng ký

**Response**:
```json
{
  "success": true,
  "count": 10,
  "employees": ["EMP5252", "EMP5253", "EMP5254", ...]
}
```

---

## 🔄 Flow tích hợp

### Flow Check-in cơ bản:

```
1. Nhân viên đăng nhập vào app
   ↓
2. App lấy thông tin nhân viên (employee_name) từ session/login
   ↓
3. Nhân viên nhấn nút "Check-in"
   ↓
4. App mở camera để chụp ảnh khuôn mặt
   ↓
5. App chuyển ảnh sang base64
   ↓
6. App gửi request đến POST /api/checkin với:
   - image: base64_string
   - employee_name: "EMP5252" (từ session)
   ↓
7. API xử lý:
   - Nhận diện khuôn mặt
   - Kiểm tra khớp với employee_name
   - Kiểm tra đã check-in trong ngày chưa
   - Lưu lịch sử check-in
   ↓
8. App nhận response và hiển thị kết quả:
   - Thành công: "Check-in thành công!"
   - Đã check-in: "Bạn đã check-in vào lúc 08:30:45"
   - Lỗi: "Không nhận diện được khuôn mặt"
```

### Flow kiểm tra trạng thái (trước khi check-in):

```
1. Nhân viên mở màn hình check-in
   ↓
2. App gọi GET /api/checkin/status?employee_name=EMP5252
   ↓
3. Nếu đã check-in:
   - Hiển thị: "Đã check-in vào lúc 08:30:45"
   - Disable nút check-in hoặc hiển thị "Check-out"
   ↓
4. Nếu chưa check-in:
   - Hiển thị nút "Check-in" bình thường
```

---

## 💻 Ví dụ code

### React Native / Expo

```javascript
import * as ImagePicker from 'expo-image-picker';
import { Camera } from 'expo-camera';

const API_BASE_URL = 'http://your-server:5000';

// 1. Chụp ảnh từ camera
async function captureFaceImage() {
  const { status } = await Camera.requestCameraPermissionsAsync();
  if (status !== 'granted') {
    throw new Error('Camera permission denied');
  }

  const result = await ImagePicker.launchCameraAsync({
    mediaTypes: ImagePicker.MediaTypeOptions.Images,
    allowsEditing: true,
    quality: 0.8,
    base64: true,
  });

  if (!result.canceled && result.assets[0]) {
    return result.assets[0].base64;
  }
  throw new Error('No image captured');
}

// 2. Check-in bằng khuôn mặt
async function checkinFace(employeeName, imageBase64) {
  try {
    // Loại bỏ header nếu có
    const base64 = imageBase64.includes(',') 
      ? imageBase64.split(',')[1] 
      : imageBase64;

    const response = await fetch(`${API_BASE_URL}/api/checkin`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        image: base64,
        employee_name: employeeName,
        min_confidence_percent: 60,
        check_duplicate: true
      }),
    });

    const data = await response.json();

    if (data.success) {
      return {
        success: true,
        message: data.message,
        employeeName: data.employee_name,
        time: data.time,
        confidence: data.confidence
      };
    } else {
      if (data.already_checked_in) {
        return {
          success: false,
          error: 'ALREADY_CHECKED_IN',
          message: data.error,
          previousCheckin: data.previous_checkin
        };
      } else {
        return {
          success: false,
          error: 'RECOGNITION_FAILED',
          message: data.error
        };
      }
    }
  } catch (error) {
    return {
      success: false,
      error: 'NETWORK_ERROR',
      message: error.message
    };
  }
}

// 3. Kiểm tra trạng thái check-in
async function getCheckinStatus(employeeName, date = null) {
  try {
    let url = `${API_BASE_URL}/api/checkin/status?employee_name=${employeeName}`;
    if (date) {
      url += `&date=${date}`;
    }

    const response = await fetch(url);
    const data = await response.json();

    return {
      checkedIn: data.checked_in,
      time: data.time,
      date: data.date
    };
  } catch (error) {
    console.error('Error checking status:', error);
    return null;
  }
}

// 4. Component sử dụng
function CheckinScreen({ employeeName }) {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Kiểm tra trạng thái khi mở màn hình
    checkStatus();
  }, []);

  const checkStatus = async () => {
    const result = await getCheckinStatus(employeeName);
    setStatus(result);
  };

  const handleCheckin = async () => {
    try {
      setLoading(true);
      
      // Chụp ảnh
      const imageBase64 = await captureFaceImage();
      
      // Check-in
      const result = await checkinFace(employeeName, imageBase64);
      
      if (result.success) {
        Alert.alert('Thành công', `Check-in thành công!\nThời gian: ${result.time}`);
        await checkStatus(); // Refresh status
      } else {
        if (result.error === 'ALREADY_CHECKED_IN') {
          Alert.alert('Thông báo', `Bạn đã check-in vào lúc ${result.previousCheckin}`);
        } else {
          Alert.alert('Lỗi', result.message || 'Không thể check-in');
        }
      }
    } catch (error) {
      Alert.alert('Lỗi', error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <View>
      {status?.checkedIn ? (
        <Text>Đã check-in vào: {status.time}</Text>
      ) : (
        <Button 
          title="Check-in" 
          onPress={handleCheckin}
          disabled={loading}
        />
      )}
    </View>
  );
}
```

---

### Flutter / Dart

```dart
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:image_picker/image_picker.dart';
import 'dart:io';

class FaceCheckinService {
  final String baseUrl = 'http://your-server:5000';

  // 1. Chụp ảnh từ camera
  Future<String?> captureFaceImage() async {
    final ImagePicker picker = ImagePicker();
    final XFile? image = await picker.pickImage(
      source: ImageSource.camera,
      imageQuality: 80,
    );

    if (image != null) {
      final bytes = await image.readAsBytes();
      return base64Encode(bytes);
    }
    return null;
  }

  // 2. Check-in bằng khuôn mặt
  Future<Map<String, dynamic>> checkinFace(
    String employeeName,
    String imageBase64,
  ) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/api/checkin'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'image': imageBase64,
          'employee_name': employeeName,
          'min_confidence_percent': 60,
          'check_duplicate': true,
        }),
      );

      final data = jsonDecode(response.body);

      if (data['success'] == true) {
        return {
          'success': true,
          'message': data['message'],
          'employeeName': data['employee_name'],
          'time': data['time'],
          'confidence': data['confidence'],
        };
      } else {
        if (data['already_checked_in'] == true) {
          return {
            'success': false,
            'error': 'ALREADY_CHECKED_IN',
            'message': data['error'],
            'previousCheckin': data['previous_checkin'],
          };
        } else {
          return {
            'success': false,
            'error': 'RECOGNITION_FAILED',
            'message': data['error'],
          };
        }
      }
    } catch (e) {
      return {
        'success': false,
        'error': 'NETWORK_ERROR',
        'message': e.toString(),
      };
    }
  }

  // 3. Kiểm tra trạng thái check-in
  Future<Map<String, dynamic>?> getCheckinStatus(
    String employeeName, {
    String? date,
  }) async {
    try {
      String url = '$baseUrl/api/checkin/status?employee_name=$employeeName';
      if (date != null) {
        url += '&date=$date';
      }

      final response = await http.get(Uri.parse(url));
      final data = jsonDecode(response.body);

      return {
        'checkedIn': data['checked_in'],
        'time': data['time'],
        'date': data['date'],
      };
    } catch (e) {
      print('Error checking status: $e');
      return null;
    }
  }
}

// Sử dụng trong Widget
class CheckinScreen extends StatefulWidget {
  final String employeeName;

  const CheckinScreen({required this.employeeName});

  @override
  _CheckinScreenState createState() => _CheckinScreenState();
}

class _CheckinScreenState extends State<CheckinScreen> {
  final FaceCheckinService _service = FaceCheckinService();
  Map<String, dynamic>? _status;
  bool _loading = false;

  @override
  void initState() {
    super.initState();
    _checkStatus();
  }

  Future<void> _checkStatus() async {
    final status = await _service.getCheckinStatus(widget.employeeName);
    setState(() => _status = status);
  }

  Future<void> _handleCheckin() async {
    setState(() => _loading = true);

    try {
      final imageBase64 = await _service.captureFaceImage();
      if (imageBase64 == null) {
        throw Exception('Không thể chụp ảnh');
      }

      final result = await _service.checkinFace(
        widget.employeeName,
        imageBase64,
      );

      if (result['success'] == true) {
        showDialog(
          context: context,
          builder: (context) => AlertDialog(
            title: Text('Thành công'),
            content: Text('Check-in thành công!\nThời gian: ${result['time']}'),
            actions: [
              TextButton(
                onPressed: () {
                  Navigator.pop(context);
                  _checkStatus();
                },
                child: Text('OK'),
              ),
            ],
          ),
        );
      } else {
        String message = result['message'] ?? 'Không thể check-in';
        if (result['error'] == 'ALREADY_CHECKED_IN') {
          message = 'Bạn đã check-in vào lúc ${result['previousCheckin']}';
        }
        showDialog(
          context: context,
          builder: (context) => AlertDialog(
            title: Text('Thông báo'),
            content: Text(message),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(context),
                child: Text('OK'),
              ),
            ],
          ),
        );
      }
    } catch (e) {
      showDialog(
        context: context,
        builder: (context) => AlertDialog(
          title: Text('Lỗi'),
          content: Text(e.toString()),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: Text('OK'),
            ),
          ],
        ),
      );
    } finally {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(
        child: _status?['checkedIn'] == true
            ? Text('Đã check-in vào: ${_status?['time']}')
            : ElevatedButton(
                onPressed: _loading ? null : _handleCheckin,
                child: _loading
                    ? CircularProgressIndicator()
                    : Text('Check-in'),
              ),
      ),
    );
  }
}
```

---

### JavaScript / React Web

```javascript
// API Service
class FaceCheckinAPI {
  constructor(baseUrl = 'http://localhost:5000') {
    this.baseUrl = baseUrl;
  }

  // Chuyển đổi File/Blob sang base64
  async fileToBase64(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => {
        const base64 = reader.result.includes(',') 
          ? reader.result.split(',')[1] 
          : reader.result;
        resolve(base64);
      };
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
  }

  // Check-in
  async checkin(employeeName, imageBase64) {
    const response = await fetch(`${this.baseUrl}/api/checkin`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        image: imageBase64,
        employee_name: employeeName,
        min_confidence_percent: 60,
        check_duplicate: true
      })
    });

    return await response.json();
  }

  // Kiểm tra trạng thái
  async getStatus(employeeName, date = null) {
    let url = `${this.baseUrl}/api/checkin/status?employee_name=${employeeName}`;
    if (date) url += `&date=${date}`;
    
    const response = await fetch(url);
    return await response.json();
  }

  // Lấy lịch sử
  async getHistory(date = null, employeeName = null) {
    let url = `${this.baseUrl}/api/checkin/history?`;
    if (date) url += `date=${date}&`;
    if (employeeName) url += `employee_name=${employeeName}`;
    
    const response = await fetch(url);
    return await response.json();
  }
}

// React Component
function CheckinComponent({ employeeName }) {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(false);
  const api = new FaceCheckinAPI('http://your-server:5000');

  useEffect(() => {
    checkStatus();
  }, []);

  const checkStatus = async () => {
    const result = await api.getStatus(employeeName);
    setStatus(result);
  };

  const handleCheckin = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    try {
      setLoading(true);
      const imageBase64 = await api.fileToBase64(file);
      const result = await api.checkin(employeeName, imageBase64);

      if (result.success) {
        alert(`Check-in thành công!\nThời gian: ${result.time}`);
        await checkStatus();
      } else {
        if (result.already_checked_in) {
          alert(`Bạn đã check-in vào lúc ${result.previous_checkin}`);
        } else {
          alert(`Lỗi: ${result.error}`);
        }
      }
    } catch (error) {
      alert(`Lỗi: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      {status?.checked_in ? (
        <p>Đã check-in vào: {status.time}</p>
      ) : (
        <div>
          <input
            type="file"
            accept="image/*"
            capture="user"
            onChange={handleCheckin}
            disabled={loading}
          />
          {loading && <p>Đang xử lý...</p>}
        </div>
      )}
    </div>
  );
}
```

---

## ⚠️ Error Handling

### Các loại lỗi thường gặp:

1. **Network Error** (Không kết nối được API)
   ```javascript
   try {
     const response = await fetch(url);
   } catch (error) {
     // Xử lý lỗi mạng
     console.error('Network error:', error);
   }
   ```

2. **HTTP Error** (API trả về lỗi)
   ```javascript
   const response = await fetch(url);
   if (!response.ok) {
     const error = await response.json();
     // Xử lý lỗi từ API
     console.error('API error:', error);
   }
   ```

3. **Recognition Failed** (Không nhận diện được)
   - Kiểm tra: Ảnh có khuôn mặt rõ không?
   - Kiểm tra: Nhân viên đã đăng ký chưa?
   - Kiểm tra: Độ chính xác có đủ không?

4. **Already Checked In** (Đã check-in rồi)
   - Hiển thị thông báo và thời gian check-in trước đó
   - Có thể cho phép check-out nếu cần

### Code xử lý lỗi mẫu:

```javascript
async function checkinWithErrorHandling(employeeName, imageBase64) {
  try {
    const response = await fetch(`${API_URL}/api/checkin`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        image: imageBase64,
        employee_name: employeeName
      })
    });

    if (!response.ok) {
      const error = await response.json();
      
      if (response.status === 409) {
        // Đã check-in rồi
        return {
          success: false,
          type: 'ALREADY_CHECKED_IN',
          message: error.error,
          previousCheckin: error.previous_checkin
        };
      } else if (response.status === 400) {
        // Lỗi nhận diện
        return {
          success: false,
          type: 'RECOGNITION_FAILED',
          message: error.error
        };
      } else {
        // Lỗi khác
        return {
          success: false,
          type: 'API_ERROR',
          message: error.error || 'Lỗi không xác định'
        };
      }
    }

    const data = await response.json();
    return {
      success: true,
      data: data
    };

  } catch (error) {
    // Lỗi mạng
    return {
      success: false,
      type: 'NETWORK_ERROR',
      message: 'Không thể kết nối đến server'
    };
  }
}
```

---

## ✅ Best Practices

### 1. Validation trước khi gửi

```javascript
function validateBeforeCheckin(imageBase64, employeeName) {
  if (!imageBase64) {
    return { valid: false, error: 'Vui lòng chụp ảnh' };
  }
  
  if (!employeeName) {
    return { valid: false, error: 'Thiếu thông tin nhân viên' };
  }
  
  // Kiểm tra kích thước ảnh (khuyến nghị < 2MB)
  const sizeInMB = (imageBase64.length * 3) / 4 / 1024 / 1024;
  if (sizeInMB > 2) {
    return { valid: false, error: 'Ảnh quá lớn, vui lòng chụp lại' };
  }
  
  return { valid: true };
}
```

### 2. Loading states

```javascript
const [loading, setLoading] = useState(false);

async function handleCheckin() {
  setLoading(true);
  try {
    // ... check-in logic
  } finally {
    setLoading(false);
  }
}
```

### 3. Retry mechanism

```javascript
async function checkinWithRetry(employeeName, imageBase64, maxRetries = 3) {
  for (let i = 0; i < maxRetries; i++) {
    try {
      const result = await checkinFace(employeeName, imageBase64);
      if (result.success) {
        return result;
      }
      // Nếu lỗi không phải network, không retry
      if (result.error !== 'NETWORK_ERROR') {
        return result;
      }
    } catch (error) {
      if (i === maxRetries - 1) throw error;
      await new Promise(resolve => setTimeout(resolve, 1000 * (i + 1)));
    }
  }
}
```

### 4. Cache trạng thái check-in

```javascript
// Lưu vào localStorage/cache
function cacheCheckinStatus(employeeName, status) {
  const key = `checkin_status_${employeeName}_${new Date().toDateString()}`;
  localStorage.setItem(key, JSON.stringify(status));
}

// Đọc từ cache
function getCachedCheckinStatus(employeeName) {
  const key = `checkin_status_${employeeName}_${new Date().toDateString()}`;
  const cached = localStorage.getItem(key);
  return cached ? JSON.parse(cached) : null;
}
```

### 5. Optimize ảnh trước khi gửi

```javascript
function compressImage(file, maxWidth = 800, quality = 0.8) {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      const img = new Image();
      img.onload = () => {
        const canvas = document.createElement('canvas');
        let width = img.width;
        let height = img.height;

        if (width > maxWidth) {
          height = (height * maxWidth) / width;
          width = maxWidth;
        }

        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0, width, height);

        canvas.toBlob(
          (blob) => {
            const reader = new FileReader();
            reader.onload = () => {
              const base64 = reader.result.split(',')[1];
              resolve(base64);
            };
            reader.readAsDataURL(blob);
          },
          'image/jpeg',
          quality
        );
      };
      img.src = e.target.result;
    };
    reader.readAsDataURL(file);
  });
}
```

---

## 📞 Hỗ trợ

Nếu gặp vấn đề trong quá trình tích hợp:

1. **Kiểm tra kết nối**: Gọi `GET /api/health` để kiểm tra API có hoạt động không
2. **Kiểm tra format**: Đảm bảo ảnh base64 đúng format
3. **Kiểm tra log**: Xem console/log để biết lỗi chi tiết
4. **Test với Postman**: Test API trước khi tích hợp vào app

**Liên hệ**: [Email/Phone của team backend]

---

**Phiên bản**: 1.0  
**Cập nhật**: 2024-01-15

