# Cute Cat Cursor (Windows)

Một tiện ích nhỏ cho Windows 10/11 tạo con mèo 3D chạy đuổi theo con trỏ chuột trên màn hình (lấy ý tưởng từ clip mèo đen chạy theo chấm tròn trên Threads), kèm thêm bộ con trỏ chuột mèo làm sẵn.

Chạy trực tiếp bằng PowerShell + WinForms có sẵn trên Windows, không cần cài thêm phần mềm hay thư viện ngoài, không bật cửa sổ terminal và xuyên click nên không cản thao tác.

![Preview 5 mẫu mèo 3D](assets/preview-4skins.png)

## Có gì trong này

- 5 màu mèo 3D xoay 12 hướng (render từ mô hình 3D): Mèo Đen mắt vàng, Mèo Xiêm mắt xanh, Mèo Cam Mướp, Mèo Tam Thể và Mèo Xám Anh.
- Mèo tự chạy theo chuột khi di chuyển, click gần sẽ vung chân đánh vào chấm chuột, click xa sẽ nhảy vồ.
- Rê chuột xoa qua lại trên người mèo sẽ hiện trái tim nhỏ. Để yên chuột một lúc mèo sẽ ngồi chớp mắt, cuộn tròn ngủ, thỉnh thoảng tự duỗi người, rửa mặt hoặc đi quanh chuột.
- Chuột phải vào biểu tượng đầu mèo ở góc phải thanh Taskbar để chỉnh:
  - Chế độ tập trung: cho mèo ra góc dưới màn hình nằm ngủ và trả lại con trỏ mũi tên bình thường.
  - Đổi giống mèo (5 màu) và đổi đồ chơi ở con trỏ (chấm đen, chấm laser đỏ, con cá, cuộn len hoặc mũi tên mặc định).
  - Chỉnh kích thước mèo (48px, 64px, 84px, 108px, 140px), tự nhớ lựa chọn cho lần sau.
  - Bật hoặc tắt tự khởi động cùng Windows.

## Cách dùng

1. Tải mã nguồn về (Code -> Download ZIP rồi giải nén, hoặc `git clone`).
2. Chạy `Bat-Meo-Chay-Theo-Chuot.vbs` để bật mèo 3D kèm con trỏ chấm đen.
3. Chạy `Quan-Ly-Con-Tro-Meo.vbs` nếu muốn mở bảng chọn nhanh các bộ con trỏ khác.
4. Chạy `Khoi-Phuc-Mac-Dinh.vbs` để tắt mèo và đưa con trỏ về mặc định của Windows.

Lưu ý: Khi chạy file `.vbs` tải từ mạng, Windows SmartScreen có thể hiện cảnh báo. Chọn **More info -> Run anyway** để tiếp tục.

## Cấu trúc thư mục

```text
cute-cat-cursor/
├── Bat-Meo-Chay-Theo-Chuot.vbs   # Bật mèo 3D chạy theo chuột
├── Quan-Ly-Con-Tro-Meo.vbs       # Bảng điều khiển chọn con trỏ
├── Khoi-Phuc-Mac-Dinh.vbs        # Tắt mèo và khôi phục con trỏ mặc định
├── HUONG-DAN.txt                 # Hướng dẫn nhanh
├── data/                         # Script PowerShell, sprite 3D và file .cur/.ani/.inf
├── src/                          # Script Python dùng để render sprite 3D và tạo file .cur
└── assets/                       # Ảnh xem trước
```

## Tự render lại sprite 3D

Nếu muốn tự chỉnh màu lông, dáng mèo hoặc kích thước trong thư mục `src/`, cần cài Python 3.10+ cùng `numpy` và `pillow`:

```bash
pip install numpy pillow
python src/render_4skins_3d.py
python src/generate_toy_cursors.py
```
