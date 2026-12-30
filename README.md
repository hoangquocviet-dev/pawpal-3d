# PawPal 3D (Windows & macOS)

PawPal 3D là một dự án mã nguồn mở nhỏ cho Windows 10/11 và macOS 13+, tạo thú cưng 3D chạy đuổi theo con trỏ chuột trên màn hình, kèm bộ con trỏ đồ chơi làm sẵn.

- Bản Windows chạy trực tiếp bằng PowerShell + WinForms có sẵn, không cần cài thêm phần mềm hay thư viện ngoài, không hiện cửa sổ terminal.
- Bản macOS viết bằng Swift + AppKit native (hỗ trợ cả Apple Silicon và Intel), tự động build qua GitHub Actions.
- Xuyên click 100%, không cản thao tác làm việc.

![Preview 5 mẫu mèo 3D](assets/preview-4skins.png)

![Preview 3 pet mới và dáng Scroll/Dizzy](assets/preview-newpets.png)

## Tính năng

- 8 mẫu pet 3D xoay 16 hướng ở 60 FPS: Mèo Đen, Mèo Xiêm, Mèo Cam Mướp, Mèo Tam Thể, Mèo Xám Anh, Cún Shiba Inu, Gấu Trúc Panda và Capybara đội quả quýt.
- Phản ứng theo thao tác chuột:
  - Di chuột: chạy 360 độ đuổi theo con trỏ (có vùng đệm chống cà giật khi nhích nhẹ).
  - Click gần: vung chân đánh vào chấm chuột (click liên tục sẽ đánh trọn từng phát).
  - Click xa / vẩy chuột nhanh: phóng người nhảy vồ.
  - Cuộn con lăn chuột (Scroll): cuộn tròn lăn vòng.
  - Lắc chuột nhanh (Shake): chóng mặt ngã ngửa, sao quay trên đầu.
  - Xoa đầu: rê chuột lắc nhẹ trên người pet để hiện trái tim nhỏ.
  - Để yên chuột: ngồi chớp mắt, nằm cuộn ngủ, thỉnh thoảng tự duỗi người, rửa mặt hoặc đi dạo quanh chuột.
- Chuột phải biểu tượng ở góc phải Taskbar (Windows) hoặc Menu Bar (macOS) để chỉnh:
  - Chế độ tập trung (phím tắt `Alt + Shift + C` trên Windows, `Option + Shift + C` trên macOS): cho pet ra góc màn hình nằm ngủ và trả lại con trỏ mặc định.
  - Đổi 8 mẫu pet 3D và đổi đồ chơi ở con trỏ (Chấm đen, Chấm laser đỏ, Con cá, Cuộn len hoặc Mũi tên mặc định).
  - 5 mức kích thước (48px, 64px, 84px, 108px, 140px), tự nhớ lựa chọn.
  - Tự khởi động cùng Windows.

## Cách tải từ GitHub (cho người mới)

![Hướng dẫn tải từ GitHub và giải nén](assets/guide-download.png)

1. Kéo lên đầu trang GitHub này, bấm nút màu xanh lá **`<> Code`** rồi chọn dòng cuối cùng **`Download ZIP`**.
2. Mở thư mục `Downloads` trên máy, **chuột phải** vào file `pawpal-3d-main.zip` chọn **`Extract All...` (Giải nén tất cả)** rồi bấm `Extract` (hoặc dùng WinRAR / 7-Zip chọn `Extract Here`). Lưu ý không chạy trực tiếp file bên trong file `.zip` khi chưa giải nén.
3. Mở thư mục `pawpal-3d-main` vừa giải nén xong rồi làm tiếp theo hướng dẫn bên dưới cho Windows hoặc macOS.

## Cách dùng trên Windows

![Hướng dẫn cài đặt và dùng trên Windows](assets/guide-windows.png)

1. Tải mã nguồn về (Code -> Download ZIP rồi giải nén, hoặc `git clone`).
2. Chạy `Bat-Meo-Chay-Theo-Chuot.vbs` để bật pet 3D kèm con trỏ chấm đen.
3. Để đổi 8 mẫu pet, đổi đồ chơi con trỏ, chỉnh cỡ hoặc bật tự khởi động: bấm mũi tên `^` ở góc dưới bên phải thanh Taskbar, tìm biểu tượng đầu mèo đen mắt vàng rồi bấm chuột phải.
4. Chạy `Quan-Ly-Con-Tro-Meo.vbs` nếu muốn mở bảng điều khiển đầy đủ, hoặc `Khoi-Phuc-Mac-Dinh.vbs` để tắt pet và khôi phục con trỏ mặc định.

Lưu ý: Nếu Windows SmartScreen hiện cảnh báo khi chạy file `.vbs` tải từ mạng, chọn **More info -> Run anyway**.

## Cách dùng trên macOS

![Hướng dẫn cài đặt và dùng trên macOS](assets/guide-macos.png)

1. Vào tab **Actions -> Build macOS App** trên repo này để tải file `PawPal3D-macOS-Universal.zip` (hoặc tự compile trực tiếp trên Mac):
   ```bash
   swiftc -O macos/CatCursorMac.swift -framework Cocoa -o PawPal3D
   ./PawPal3D
   ```
2. Lần đầu mở trên macOS, vào **System Settings -> Privacy & Security -> Accessibility** bật quyền cho `PawPal 3D` để nhận sự kiện click, scroll và phím tắt trên toàn hệ thống.
3. Bấm vào biểu tượng trên thanh Menu Bar góc trên bên phải để đổi 8 mẫu pet, chỉnh cỡ hoặc dùng phím tắt `Option + Shift + C` để cho pet ra góc ngủ.

## Tự render lại sprite 3D

Yêu cầu Python 3.10+, `numpy` và `pillow`:

```bash
pip install numpy pillow
python src/render_4skins_3d.py
python src/generate_toy_cursors.py
```

## Đóng góp (Pull Request)

Đây là repo mở dùng chung cho cộng đồng, hoàn toàn miễn phí theo giấy phép MIT. Nếu bạn muốn:

- Thêm mẫu pet 3D mới (cáo, vịt, ếch, thỏ, corgi...)
- Thêm hành động, phụ kiện hoặc tối ưu mượt hơn cho Windows / macOS / Linux
- Sửa lỗi hoặc cải thiện giao diện

Cứ thoải mái fork repo và gửi **Pull Request** (hoặc mở Issue góp ý), mình sẽ xem và merge vào để mọi người cùng dùng.

### Kiểm thử trước khi gửi PR

Mọi Pull Request sẽ tự động chạy bộ kiểm thử CI (Windows + macOS). Bạn cũng có thể tự chạy kiểm thử trên máy trước khi gửi PR:

```powershell
python tests/run_tests.py
powershell -NoProfile -ExecutionPolicy Bypass -File tests/test_windows.ps1
```

## Giấy phép

Phát hành theo giấy phép [MIT License](LICENSE).
