# 🐈‍⬛ Cute 3D Cat Cursor & Desktop Companion (Windows)

Bộ **Mèo 3D Chạy Theo Chuột** (lấy cảm hứng từ clip mèo đen 3D trên Threads) + **Bộ Con Trỏ Chuột Mèo Cute** cho Windows 10/11 — chạy mượt 40 FPS, xuyên click 100%, không hiện cửa sổ Terminal và không cần cài thêm phần mềm.

![5 Giống Mèo 3D](assets/preview-4skins.png)

## ✨ Tính năng nổi bật

- **5 giống mèo 3D cao cấp (xoay 360° — 12 hướng, 2.040 khung hình render 3D có mảng màu thật)**:
  - **Mèo Đen** (đen nhung lì + mắt vàng hổ phách)
  - **Mèo Xiêm / Siamese** (kem ngà chuyển màu mặt nạ socola, tai, chân & đuôi + mắt xanh băng)
  - **Mèo Cam Mướp** (vằn mướp cam mật ong + yếm trắng, mõm trắng, 4 tất chân trắng + mắt xanh lá)
  - **Mèo Tam Thể Kem** (trắng sữa + mảng cam/nâu kiểu mèo Nhật, tai hồng, mũi hồng + mắt xanh biển)
  - **Mèo Xám Anh** (xám xanh bạc + yếm trắng, 4 bàn chân trắng + mắt vàng đồng)
- **Tương tác thông minh & tự nhiên**:
  - **Đuổi theo chuột 360°** (góc quay lưng, chính diện, nghiêng 3/4 mượt mà, chống cà giật khi nhích chuột nhẹ).
  - **Click gần**: vung chân trước đánh trọn từng phát vào chấm chuột (có xếp hàng đòn khi click liên tục).
  - **Click xa / vẩy chuột nhanh**: phóng người nhảy vồ (`Pounce`).
  - **Xoa đầu bắn tim (`♥`)**: rê chuột lắc nhẹ trên người bé mèo để thả trái tim hồng bay lên.
  - **Hành động tự động khi để yên chuột**: ngồi chớp mắt, cuộn tròn ngủ (`Loaf`), thỉnh thoảng tự vươn vai duỗi lưng, liếm chân rửa mặt, hoặc đi dạo sang góc khác quanh chuột.
- **Tùy chỉnh trực tiếp trên khay hệ thống (chuột phải icon đầu mèo góc phải Taskbar)**:
  - **Chế độ Tập trung**: cho bé mèo chạy xuống góc dưới màn hình nằm ngủ và tạm trả về mũi tên mặc định.
  - **Đổi đồ chơi con trỏ**: Chấm Đen tối giản / Chấm Laser Đỏ / Con Cá Nhỏ / Cuộn Len Hồng / Mũi tên Windows.
  - **5 mức kích thước** (tự lưu): `48px` / `64px` / `84px` / `108px` / `140px`.
  - **Tự khởi động cùng Windows** (1 click bật/tắt).

## 🚀 Cách dùng nhanh trên Windows

1. Tải repo về (bấm **Code → Download ZIP** và giải nén, hoặc `git clone`).
2. Bấm đúp **`Bat-Meo-Chay-Theo-Chuot.vbs`** để bật bé mèo 3D + con trỏ chấm đen ngay lập tức (không hiện Terminal).
3. Bấm đúp **`Quan-Ly-Con-Tro-Meo.vbs`** để mở Bảng Điều Khiển tiếng Việt đầy đủ (có cả bộ con trỏ tĩnh/động 15 trạng thái & hiệu ứng click dấu chân mèo).
4. Bấm đúp **`Khoi-Phuc-Mac-Dinh.vbs`** bất cứ lúc nào để tắt bé mèo và quay về con trỏ mặc định Windows.

> **Lưu ý:** Nếu Windows Defender SmartScreen hiện cảnh báo khi chạy file tải từ mạng, bấm **More info → Run anyway**.

## 📁 Cấu trúc thư mục

```text
cute-cat-cursor/
├── Bat-Meo-Chay-Theo-Chuot.vbs   # Bật nhanh Mèo 3D + đồ chơi con trỏ (ẩn Terminal)
├── Quan-Ly-Con-Tro-Meo.vbs       # Bảng Điều Khiển tiếng Việt
├── Khoi-Phuc-Mac-Dinh.vbs        # Tắt bé mèo & khôi phục chuột mặc định Windows
├── HUONG-DAN.txt                 # Hướng dẫn nhanh tiếng Việt
├── data/                         # Script PowerShell, 4 bộ sprite 3D & các file .cur/.ani/.inf
├── src/                          # Mã nguồn Python 3D SDF renderer & cursor generator
└── assets/                       # Ảnh xem trước
```

## 🛠️ Render lại sprite 3D (tuỳ chọn cho dev)

Yêu cầu Python 3.10+, `numpy`, `Pillow`:

```bash
pip install numpy pillow
python src/render_4skins_3d.py
python src/generate_toy_cursors.py
```
