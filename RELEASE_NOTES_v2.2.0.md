# ⏰ Auto Shutdown v2.2.0

Bản phát hành lớn: **giao diện mới nền tối ấm + cam nhẹ**, **icon đồng bộ**
trên tray / `.exe` / bộ cài, **bộ cài có lối tắt Desktop**, cùng các bản sửa lỗi
quan trọng từ v2.1.0 (máy tắt hẳn thay vì tự bật lại) và vòng tròn thu gọn.

### 📥 Tải về

| File | Kích thước | Mô tả |
|---|---|---|
| `AutoShutdownSetup.exe` | ~51.7 MB | **Bộ cài khuyến nghị** — cài app, tạo lối tắt Desktop + Start Menu, có gỡ cài đặt |
| `AutoShutdown.exe` | ~38.7 MB | Bản portable, chạy độc lập không cần cài đặt |

> ⚠️ **Windows SmartScreen:** file không ký số nên có thể hiện cảnh báo.
> Chọn **Thông tin thêm → Chạy dù sao**.

---

## 🎨 Giao diện mới

- **Palette tối ấm + cam nhẹ** thay cho navy/cyan: dễ chịu khi dùng buổi tối,
  accent phụ trách nút chính, focus ring rõ ràng, độ tương phản đạt WCAG 2.2
  (chữ ≥ 4.5:1, thành phần UI/focus ≥ 3:1).
- **Logo mới màu cam** vẽ bằng QPainter trong `Token`: một hàm `tray_pixmap()`
  dùng chung cho icon tray, biểu tượng tất cả cửa sổ và logo bộ cài.
- **Icon `.exe` đa độ phân giải** 16 / 24 / 32 / 48 / 64 / 128 / 256 px,
  cùng glyph với tray icon (test tự động so khớp cả hai).
- Bóng đổ không còn bị cắt: popup và panel đếm ngược có lề dành riêng cho shadow.
- Scrollbar và tooltip được style theo palette mới.

## 📦 Bộ cài & lối tắt

- `AutoShutdownSetup.exe` là bộ cài gọn, không cần cài thêm gì:
  - Sao chép app vào `%LOCALAPPDATA%\AutoShutdown`
  - Tạo lối tắt **Auto Shutdown** ra Desktop và Start Menu
  - Đăng ký mục **Auto Shutdown** trong Windows Settings → Apps (kèm `Uninstall.cmd`)
  - Tự bỏ qua và báo lỗi nếu app đang chạy (tránh copy đè file đang mở)
- Hỗ trợ chạy ẩn: `AutoShutdownSetup.exe --silent` (thêm `--no-desktop`,
  `--no-startmenu`, `--launch`, `--dir ...`); gỡ cài đặt bằng `--uninstall`.

## 🔘 Sửa lỗi thu gọn vào góc

- Panel đếm ngược không còn bị đè taskbar hoặc cắt mép: dùng
  `QScreen.availableGeometry()` thay vì vùng màn hình nguyên.
- Thu gọn thành **vòng tròn đầy đủ** neo ở góc gần nhất (cách 12px), không
  còn thiết kế "lộ 1/3 vòng" trông như bị lỗi.
- Vòng tròn hiện ra không cướp focus bàn phím của app đang dùng; rê chuột vào
  hoặc nhấp để mở lại panel.

## 🐛 Sửa lỗi "máy reset thay vì tắt"

Kế thừa từ v2.1.0: app tự kiểm tra và sửa hai thiết lập khiến Windows khởi động
lại thay vì tắt hẳn (`PowerdownAfterShutdown` và wake-on-LAN của card mạng),
có hộp thoại xin quyền quản trị một lần và mục sửa lại trong menu tray.

## 🛠️ Sửa lỗi khác

- Tab "Lịch tắt máy" không còn bị cắt chữ số.
- Popup mở đủ 3 tab không bị cắt nội dung.
- Bàn phím: `↑/↓`, `←/→` chỉnh ô giờ; focus ring hiện rõ trên mọi nút.
- Bật High-DPI scaling để nét chữ/icon sắc trên màn hình 125–200%.

---

## 📄 License

MIT — xem [LICENSE](LICENSE).

Built with [Cloudroom](https://cloudroom.dev)
