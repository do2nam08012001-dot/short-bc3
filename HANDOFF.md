# Bàn giao kênh 大谷あったか話 (short-sport-3)

Gói này chứa toàn bộ code, luật làm video, kịch bản và báo cáo của kênh. **Không chứa** mật khẩu, khoá API, token YouTube, ảnh hay video.

## 1. Cài trên máy mới (Windows, một lần)

```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
pip install -r requirements.txt
```

**Khoá giọng đọc.** Chủ kênh gửi riêng cho bạn qua tin nhắn, không qua file này:
```powershell
setx GEMINI_API_KEY "<khoá>"
```

**Quyền YouTube.** Chủ kênh gửi riêng file `client_secret.json`. Rồi chạy:
```powershell
python pipeline/yt_api.py auth client_secret.json
```
Đăng nhập bằng tài khoản Google **của kênh 大谷あったか話**. Token được lưu ở `%LOCALAPPDATA%\short-sport-3\yt_token.json`. Kiểm tra lại bằng:
```powershell
python pipeline/yt_api.py report
```
Lệnh này phải ra số liệu của 大谷あったか話.

## 2. Dùng với Claude Code

Mở thư mục này trong Claude Code. Skill `short-sport-3` nằm ở `.claude/skills/short-sport-3/SKILL.md`, Claude tự đọc. **Luật mới nhất nằm trong file đó.**

Các câu nhắn thường dùng:

| Bạn nhắn | Claude làm |
|---|---|
| "báo cáo, tối ưu, kế hoạch mai" | Báo cáo số liệu, cập nhật chủ đề, viết kịch bản 5 short cho ngày mai, gửi file kế hoạch |
| Gửi 5 ảnh AI + "làm và set up" | Dựng 5 video, xuất ra `upload\<ngày>\`, gửi mp4, ảnh bìa và `shopping.txt` |
| "lên lịch" | Đăng lên YouTube ở chế độ riêng tư, hẹn giờ VN 07/09/11/13/15 |

Ảnh AI do người làm tự tạo theo prompt trong file kế hoạch. Không dùng Pollinations.

## 3. Hằng ngày

1. Tối: nhắn "báo cáo, kế hoạch mai".
2. Tạo 5 ảnh AI theo prompt rồi gửi cho Claude.
3. Xem 5 video, rồi nhắn "lên lịch" (hoặc tự đăng file trong `upload\<ngày>\`).
4. Gắn 3 sản phẩm Shopping cho mỗi short theo `shopping.txt`: Studio → video → Sản phẩm.

## 4. Không được làm

- Không đưa token, khoá, `client_secret`, ảnh hay video lên GitHub hoặc vào chat.
- Không đụng tới các kênh short-sport / short-sport-2.
- Không viết bình luận đầu tiên.
- Không làm chuyện tình cảm hay scandal của người thật.
- Không làm chuyện về Sasaki Roki.
