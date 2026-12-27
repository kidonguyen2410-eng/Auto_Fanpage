# Ngày 1 — Hướng dẫn Setup Hoàn Chỉnh

## Thứ tự thực hiện

```
[A] Cài môi trường Python
[B] Tạo Facebook App + lấy Page Token
[C] Lấy Gemini API key  ← MIỄN PHÍ, không cần thẻ tín dụng
[D] Cấu hình Pollinations.ai ← MIỄN PHÍ, không cần đăng ký
[E] Tạo Google Sheets Content Calendar
[F] Test kết nối cuối ngày
```

---

## [A] Cài Môi Trường Python

```bash
# Mở Terminal trong thư mục c:\Auto_Fanpage
cd c:\Auto_Fanpage

# Tạo virtual environment
python -m venv .venv
.venv\Scripts\activate       # Windows
# hoặc: source .venv/bin/activate   (Mac/Linux)

# Cài dependencies
pip install -r requirements.txt
```

---

## [B] Tạo Facebook App + Lấy Page Token

### B1 — Tạo Facebook App

1. Vào **https://developers.facebook.com**
2. Đăng nhập bằng tài khoản Facebook cá nhân (phải là Admin của Fanpage)
3. Click **My Apps** → **Create App**
4. Chọn **Business** → Next
5. Đặt tên app (VD: "AutoFanpage Tool") → Create App
6. Vào **App Settings → Basic**:
   - Copy **App ID** → lưu lại
   - Click "Show" bên App Secret → Copy → lưu lại

### B2 — Thêm Permissions

1. Trong App Dashboard → **Add Products**
2. Thêm **Facebook Login** (Setup)
3. Thêm **Pages API** (nếu có)
4. Vào **App Review → Permissions and Features**
5. Request các quyền:
   - `pages_manage_posts` ✓
   - `pages_read_engagement` ✓
   - `pages_show_list` ✓

### B3 — Lấy User Token từ Graph API Explorer

1. Vào **https://developers.facebook.com/tools/explorer**
2. Chọn đúng App vừa tạo (góc trên phải)
3. Click **Generate Access Token**
4. Tick chọn permissions:
   - `pages_manage_posts`
   - `pages_read_engagement`
   - `pages_show_list`
5. Click **Generate Token** → cho phép → Copy token

### B4 — Lấy Page Token tự động

```bash
# Chạy script sau (thay YOUR_USER_TOKEN bằng token vừa copy)
python scripts/day1_get_token.py --user-token YOUR_USER_TOKEN
```

Script sẽ hiển thị danh sách Pages và Page Token. Copy vào `.env`.

### B5 — Tạo file .env

```bash
# Copy file mẫu
copy .env.example .env

# Mở .env và điền thông tin:
# FACEBOOK_PAGE_ID=...
# FACEBOOK_PAGE_ACCESS_TOKEN=...
# FACEBOOK_APP_ID=...
# FACEBOOK_APP_SECRET=...
```

---

## [C] Lấy Gemini API Key — MIỄN PHÍ

> Gemini 1.5 Flash free tier: **1.500 requests/ngày**, **15 requests/phút**
> Đủ dùng cho ~60 bài đăng/ngày mà không tốn một đồng.

1. Vào **https://aistudio.google.com**
2. Đăng nhập bằng tài khoản Google (không cần thẻ)
3. Click **Get API Key** (góc trên trái)
4. **Create API key** → chọn project hoặc tạo mới
5. Copy key → điền vào `.env`:
   ```
   GEMINI_API_KEY=AIzaSy...
   ```

**Giới hạn free tier:**

| Model | Requests/phút | Requests/ngày | Tokens/phút |
|---|---|---|---|
| Gemini 1.5 Flash | 15 | 1.500 | 1.000.000 |
| Gemini 1.5 Pro | 2 | 50 | 32.000 |

→ Dùng **Gemini 1.5 Flash** là đủ cho hệ thống này.

---

## [D] Cấu Hình Tạo Ảnh — MIỄN PHÍ với Pollinations.ai

> Không cần đăng ký, không cần API key, dùng ngay.
> Chất lượng tốt với model Flux, phù hợp hoàn toàn cho Fanpage.

Pollinations.ai hoạt động bằng cách gọi URL đơn giản:
```
https://image.pollinations.ai/prompt/{your_prompt}?width=1024&height=1024&model=flux
```

**Không cần làm gì thêm** — script đã tích hợp sẵn.

**So sánh các tùy chọn tạo ảnh miễn phí:**

| Tool | Miễn phí | Chất lượng | Cần đăng ký |
|---|---|---|---|
| **Pollinations.ai** | Không giới hạn | Tốt (Flux) | Không |
| Stability AI | 25 ảnh/tháng | Tốt | Có (free) |
| Hugging Face | Có giới hạn | Trung bình | Có (free) |

→ **Dùng Pollinations.ai trước**, nâng cấp sau khi cần chất lượng cao hơn.

---

## [E] Tạo Google Sheets Content Calendar

### E1 — Tạo Google Service Account

1. Vào **https://console.cloud.google.com**
2. Tạo Project mới (VD: "AutoFanpage")
3. **APIs & Services → Enable APIs**:
   - Google Sheets API ✓
   - Google Drive API ✓
4. **IAM & Admin → Service Accounts → Create**
   - Đặt tên, click Create
   - Không cần gán role
   - **Keys → Add Key → JSON** → Download
5. Đặt file JSON vào: `config/google_service_account.json`

### E2 — Tạo Sheets tự động

```bash
python scripts/setup_google_sheets.py --sheet-name "Auto Fanpage Calendar"
```

Script sẽ tạo 3 sheets:
- **Content Calendar** — lịch đăng bài
- **Brand Config** — cấu hình thương hiệu
- **Post Logs** — lịch sử đăng bài

Copy `GOOGLE_SHEET_ID` được in ra → điền vào `.env`.

---

## [F] Test Kết Nối Cuối Ngày

```bash
python scripts/day1_test_facebook.py
```

### Kết quả mong đợi:

```
=======================================================
  AUTO FANPAGE — Kiểm tra kết nối Facebook Ngày 1
=======================================================

[0] Kiểm tra biến môi trường...
  [OK] FACEBOOK_PAGE_ID
  [OK] FACEBOOK_PAGE_ACCESS_TOKEN

[1] Kiểm tra token hợp lệ...
  [OK] Token hợp lệ       Kết nối với: LUNA Fashion (id=123...)

[2] Kiểm tra quyền trên Page...
  [OK] Truy cập Page      LUNA Fashion — 1,234 followers

[3] Thử đăng bài text (draft)...
  [OK] Đăng bài text (draft)   Post ID: 123_456

[4] Thử upload ảnh mẫu (draft)...
  [OK] Upload ảnh (draft)      Photo ID: 789...

[5] Kiểm tra Long-lived Token...
  [OK] Long-lived token OK    Expires in: không hết hạn

[6] Xóa bài test...
  [OK] Xóa bài test
```

---

## Lỗi thường gặp

| Lỗi | Nguyên nhân | Cách sửa |
|-----|-------------|----------|
| `Invalid OAuth access token` | Token sai hoặc hết hạn | Lấy lại token ở Graph Explorer |
| `(#200) Requires manage_pages permission` | Thiếu quyền | Thêm permission ở B2, generate token mới |
| `(#100) Invalid page ID` | Page ID sai | Kiểm tra lại Page ID trong URL Fanpage |
| `ModuleNotFoundError` | Chưa cài thư viện | Chạy `pip install -r requirements.txt` |

---

## Checklist cuối Ngày 1

- [ ] File `.env` đã điền đủ Page ID + Page Token
- [ ] File `.env` đã điền Gemini API key (lấy miễn phí tại aistudio.google.com)
- [ ] Pollinations.ai không cần cấu hình gì thêm
- [ ] `day1_test_facebook.py` chạy ra tất cả [OK]
- [ ] `day1_test_ai.py` chạy ra tất cả [OK]
- [ ] Google Sheets đã tạo xong 3 tabs
- [ ] `config/brand_config.json` đã cập nhật thông tin thương hiệu thật

**Hoàn thành Ngày 1 → Ngày 2: Build workflow tạo content + đăng bài tự động**
