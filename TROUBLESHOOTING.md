# Hướng dẫn khắc phục sự cố kết nối API

## Vấn đề: Không thể kết nối đến API

### Bước 1: Kiểm tra API server có đang chạy không

1. Mở terminal/command prompt
2. Chạy lệnh:
```bash
python face_recognition_api.py
```

3. Bạn sẽ thấy thông báo:
```
✓ Đã load X nhân viên
🌐 Server đang chạy tại:
   - Local:  http://localhost:5000
   - LAN:    http://192.168.1.XXX:5000
```

**Nếu không thấy thông báo này, API chưa chạy!**

### Bước 2: Kiểm tra kết nối từ trình duyệt

1. Mở trình duyệt (Chrome, Firefox, Edge)
2. Truy cập: `http://localhost:5000/api/test`
3. Nếu thấy JSON response như:
```json
{
  "success": true,
  "message": "API đang hoạt động bình thường!",
  "timestamp": "..."
}
```
→ API đang chạy tốt!

### Bước 3: Kiểm tra IP máy tính

#### Windows:
```bash
ipconfig
```
Tìm dòng **"IPv4 Address"** (ví dụ: 192.168.1.100)

#### Mac/Linux:
```bash
ifconfig
```
hoặc
```bash
ip addr
```

### Bước 4: Kiểm tra Firewall

#### Windows:
1. Mở **Windows Defender Firewall**
2. Chọn **Allow an app through firewall**
3. Tìm **Python** và đảm bảo cả **Private** và **Public** đều được check
4. Nếu không có, nhấn **Allow another app** → chọn Python

Hoặc tạm thời tắt Firewall để test:
1. Settings → Update & Security → Windows Security
2. Firewall & network protection
3. Tắt Firewall (chỉ để test!)

#### Mac:
1. System Preferences → Security & Privacy → Firewall
2. Nhấn **Firewall Options**
3. Thêm Python vào danh sách cho phép

### Bước 5: Kiểm tra cùng mạng WiFi

**Quan trọng:** Điện thoại và máy tính phải cùng mạng WiFi!

1. Trên máy tính: Kiểm tra tên WiFi
2. Trên điện thoại: Kết nối cùng WiFi đó
3. Đảm bảo không dùng Guest Network (thường bị chặn)

### Bước 6: Test từ điện thoại

1. Mở trình duyệt trên điện thoại
2. Truy cập: `http://[IP_MÁY_TÍNH]:5000/api/test`
   - Ví dụ: `http://192.168.1.100:5000/api/test`
3. Nếu thấy JSON response → Kết nối thành công!

### Bước 7: Kiểm tra Port 5000 có bị chiếm không

#### Windows:
```bash
netstat -ano | findstr :5000
```

#### Mac/Linux:
```bash
lsof -i :5000
```

Nếu có process đang dùng port 5000:
- Đóng process đó
- Hoặc đổi port trong `face_recognition_api.py`:
  ```python
  app.run(host='0.0.0.0', port=5001, debug=True)  # Đổi sang 5001
  ```

## Các lỗi thường gặp

### Lỗi: "Failed to fetch" hoặc "NetworkError"
**Nguyên nhân:**
- API server chưa chạy
- URL sai
- Firewall chặn
- Không cùng mạng

**Giải pháp:**
1. Kiểm tra API đang chạy
2. Kiểm tra URL đúng chưa
3. Tắt Firewall tạm thời để test
4. Đảm bảo cùng WiFi

### Lỗi: "Address already in use"
**Nguyên nhân:** Port 5000 đã được sử dụng

**Giải pháp:**
1. Tìm và đóng process đang dùng port 5000
2. Hoặc đổi port trong code

### Lỗi: "Connection refused"
**Nguyên nhân:**
- API server chưa chạy
- Firewall chặn
- URL sai

**Giải pháp:**
1. Khởi động lại API server
2. Kiểm tra Firewall
3. Kiểm tra URL

## Test nhanh

### Từ máy tính:
```bash
# Test endpoint
curl http://localhost:5000/api/test

# Test status
curl http://localhost:5000/api/status
```

### Từ điện thoại (dùng trình duyệt):
- Mở: `http://[IP]:5000/api/test`
- Nếu thấy JSON → OK!

## Checklist

- [ ] API server đang chạy (`python face_recognition_api.py`)
- [ ] Có thể truy cập `http://localhost:5000/api/test` từ máy tính
- [ ] Đã biết IP máy tính
- [ ] Điện thoại và máy tính cùng WiFi
- [ ] Firewall cho phép Python
- [ ] Port 5000 không bị chiếm
- [ ] URL trong HTML đúng IP máy tính

## Vẫn không được?

1. **Thử đổi port:**
   - Sửa `port=5000` thành `port=5001` trong `face_recognition_api.py`
   - Cập nhật URL trong HTML: `http://[IP]:5001`

2. **Kiểm tra log API:**
   - Xem terminal chạy API có báo lỗi gì không

3. **Test với Postman/Insomnia:**
   - Tải tool test API
   - Gửi GET request đến `http://[IP]:5000/api/test`

4. **Kiểm tra router:**
   - Một số router chặn kết nối giữa các thiết bị
   - Thử tắt "AP Isolation" hoặc "Client Isolation" trong cài đặt router

