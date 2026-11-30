# short-sport-3

Pipeline tự động làm YouTube Shorts (chuyện hậu trường / cảm động về Ohtani và các sao MLB–NPB) cho khán giả Nhật.

## Cài đặt (một lần)
```powershell
pip install -r requirements.txt
setx GEMINI_API_KEY "AIza..."   # giọng đọc Gemini TTS (free tier)
setx HF_TOKEN "hf_..."          # tuỳ chọn: ảnh AI dự phòng Z-Image-Turbo
```
Cần `ffmpeg` trong PATH và font Yu Gothic (có sẵn trên Windows).

## Mỗi ngày
1. **21:00** routine trên cloud (nhánh `cloud`) tự research tin/từ khoá hot rồi ghi `plans/<ngày mai>.md` với **3 short**: lý do chọn tin, độ hot, từ khoá, kịch bản song ngữ Nhật–Việt, prompt ảnh AI. Đăng (JST) ngày thường 06:30 / 17:30 / 20:30, cuối tuần 09:30 / 12:30 / 20:30.
2. Bạn tạo ảnh AI theo prompt, bỏ vào `stories/<slug>/ai/01.jpg …`.
3. Agent viết `stories/<slug>/script.json` (mẫu: `stories/_template/script.json`) rồi:
```powershell
python pipeline/make_short.py fetch stories/<slug>
python pipeline/make_short.py render stories/<slug>
```
Kết quả: `stories/<slug>/out/short.mp4`, `thumbnail.jpg`, `credits.txt`.

## Giọng đọc
- Chính: Gemini TTS, dẫn chuyện **Erinome** (nữ phóng viên ~30 tuổi); nhân vật tự gán giọng theo `cast` (giới tính, tuổi).
- Hết lượt miễn phí → tự chuyển sang Microsoft Edge TTS (Nanami / Keita, chỉnh tuổi bằng cao độ và tốc độ).

## Nhánh
- `main`: code + luật + câu chuyện đã duyệt (chủ kênh quản lý).
- `cloud`: routine trên cloud ghi kế hoạch hằng ngày; duyệt xong thì merge vào `main`.

Luật chi tiết cho agent: [CLAUDE.md](CLAUDE.md).
