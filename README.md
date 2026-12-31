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
  - Di chuột: chạy 360 độ đuổi theo con trỏ với quán tính mượt, nghiêng người theo góc cua và nhả nhẹ bụi chân khi chạy nhanh.
  - Click gần: vung chân đánh kèm vòng sóng, vệt vuốt sáng và hạt hiệu ứng đổi màu theo đồ chơi đang chọn (sao vàng, tia laser đỏ, giọt nước cá, bông len pastel); double-click hoặc click liên tục sẽ tung combo sao + tim.
  - Click xa / vẩy chuột nhanh: bật dấu chấm than `!`, nhún lấy đà phóng người nhảy vồ và bung bụi tiếp đất.
  - Chuột phải gần pet: nghiêng đầu tò mò và hiện dấu `?`.
  - Cuộn con lăn chuột (Scroll): cuộn tròn lăn vòng kèm vệt gió xoay.
  - Lắc chuột nhanh (Shake): chóng mặt ngã ngửa, sao quay trên đầu.
  - Xoa đầu: rê chuột lắc nhẹ trên người pet để nhún vui, hiện trái tim hồng, nốt nhạc và đốm sáng.
  - Để yên chuột: ngồi vẫy đuôi mềm, nằm cuộn ngủ tỏa chữ `Zzz`, thỉnh thoảng tự duỗi người, rửa mặt hoặc đi dạo quanh chuột.
- Chuột phải biểu tượng ở góc phải Taskbar (Windows) hoặc Menu Bar (macOS) để chỉnh:
  - Chế độ tập trung (phím tắt `Alt + Shift + C` trên Windows, `Option + Shift + C` trên macOS): cho pet ra góc màn hình nằm ngủ và trả lại con trỏ mặc định.
  - Đổi 8 mẫu pet 3D và đổi đồ chơi ở con trỏ (Chấm đen, Chấm laser đỏ, Con cá, Cuộn len hoặc Mũi tên mặc định).
  - 5 mức kích thước (48px, 64px, 84px, 108px, 140px), bật/tắt Hiệu ứng tương tác (VFX), tự nhớ lựa chọn.
  - Tự khởi động cùng Windows.

## Tải nhanh 1-Click (Khuyên dùng — không cần biết code)

Vào trang **[GitHub Releases](https://github.com/hoangquocviet-dev/pawpal-3d/releases/latest)** để tải thẳng bản đóng gói sẵn:

- **Windows 10/11:** Tải **`PawPal3D-Windows.exe`** (1 file duy nhất, bấm đúp chạy luôn — không cần giải nén hay cài đặt gì thêm; hoặc tải `PawPal3D-Windows.zip` giải nén chạy file `.vbs`).
  - *Lưu ý:* Nếu Windows SmartScreen hiện cảnh báo khi mở lần đầu, chọn **More info -> Run anyway**.
- **macOS 13+ (Apple Silicon & Intel):** Tải **`PawPal3D-macOS-Universal.zip`**, giải nén ra `PawPal3D.app` rồi kéo vào `Applications` (không cần đăng nhập GitHub hay vào tab Actions nữa).

---

## Cách tải từ mã nguồn GitHub (nếu muốn tự chạy file `.vbs`)

![Hướng dẫn tải từ GitHub và giải nén](assets/guide-download.png)

1. Kéo lên đầu trang GitHub này, bấm nút màu xanh lá **`<> Code`** rồi chọn dòng cuối cùng **`Download ZIP`**.
2. Mở thư mục `Downloads` trên máy, **chuột phải** vào file `pawpal-3d-main.zip` chọn **`Extract All...` (Giải nén tất cả)** rồi bấm `Extract` (hoặc dùng WinRAR / 7-Zip chọn `Extract Here`). Lưu ý không chạy trực tiếp file bên trong file `.zip` khi chưa giải nén.
3. Mở thư mục `pawpal-3d-main` vừa giải nén xong rồi làm tiếp theo hướng dẫn bên dưới cho Windows hoặc macOS.

## Cách dùng trên Windows

![Hướng dẫn cài đặt và dùng trên Windows](assets/guide-windows.png)

1. Nhanh nhất: Tải **`PawPal3D-Windows.exe`** ở mục **[Releases](https://github.com/hoangquocviet-dev/pawpal-3d/releases/latest)** rồi bấm đúp để chạy ngay (hoặc giải nén `pawpal-3d-main.zip` rồi chạy `Bat-Meo-Chay-Theo-Chuot.vbs`).
2. Để đổi 8 mẫu pet, đổi đồ chơi con trỏ, chỉnh cỡ hoặc bật tự khởi động: bấm mũi tên `^` ở góc dưới bên phải thanh Taskbar, tìm biểu tượng đầu mèo đen mắt vàng rồi bấm chuột phải.
3. Nếu chạy từ bản `.zip`: chạy `Quan-Ly-Con-Tro-Meo.vbs` để mở bảng điều khiển đầy đủ, hoặc `Khoi-Phuc-Mac-Dinh.vbs` để tắt pet và khôi phục con trỏ mặc định.

Lưu ý: Nếu Windows SmartScreen hiện cảnh báo khi mở `.exe` hoặc `.vbs` tải từ mạng, chọn **More info -> Run anyway**.

## Cách dùng trên macOS

![Hướng dẫn cài đặt và dùng trên macOS](assets/guide-macos.png)

1. Tải sẵn **`PawPal3D-macOS-Universal.zip`** ngay tại trang **[Releases](https://github.com/hoangquocviet-dev/pawpal-3d/releases/latest)** (hoặc tự compile trực tiếp trên Mac):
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
