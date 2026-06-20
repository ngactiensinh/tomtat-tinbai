# Tóm tắt tin bài cho Zalo OA & Fanpage

App Streamlit độc lập giúp tóm tắt tin bài để đăng lên Zalo OA và Fanpage,
được thiết kế để **không tự ý đổi tên người/chức danh/số liệu** — vấn đề
thường gặp với các tool tóm tắt AI giá rẻ.

## Cách hoạt động

1. Nhập bài viết gốc bằng cách **dán văn bản** hoặc **dán link bài báo**
   (app sẽ tự tải và trích xuất nội dung bằng `trafilatura`).
2. App gọi Claude (model `claude-sonnet-4-6`) với một prompt được ràng buộc
   chặt: giữ nguyên 100% tên người, chức danh, tên cơ quan, địa danh, số
   liệu, ngày tháng; nếu không chắc chi tiết nào thì **lược bỏ** thay vì đoán.
3. Sau khi có bản tóm tắt, app tự động dò các cụm từ viết-hoa-kiểu-tên-riêng
   trong bản tóm tắt và đối chiếu với bài gốc. Cụm nào xuất hiện trong tóm
   tắt nhưng **không có trong bài gốc** sẽ được cảnh báo màu vàng để bạn
   kiểm tra lại trước khi đăng.
   > Đây là lớp kiểm tra heuristic (dò chữ hoa), không phải AI/NER chính
   > xác tuyệt đối — vẫn có thể báo nhầm vài trường hợp (ví dụ câu mở đầu
   > đoạn). Mục đích là giảm rủi ro, không thay thế việc đọc lại bằng mắt.

## Cài đặt & chạy thử local

```bash
cd tomtat_tinbai
pip install -r requirements.txt

# Tạo file secrets thật từ file mẫu
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# rồi mở .streamlit/secrets.toml, dán API key thật vào

streamlit run app.py
```

## Deploy lên Streamlit Community Cloud (giống các app khác bạn đang dùng)

1. Đẩy thư mục này lên một repo GitHub (riêng hoặc gộp vào repo hiện có).
2. Vào [share.streamlit.io](https://share.streamlit.io), tạo app mới trỏ
   tới `app.py`.
3. Vào **App settings → Secrets**, dán:
   ```toml
   ANTHROPIC_API_KEY = "sk-ant-..."
   ```
4. Lưu ý: app này gọi `trafilatura.fetch_url()` để lấy nội dung từ link —
   Streamlit Cloud có internet ra ngoài bình thường nên không cần cấu hình
   gì thêm. Nếu một trang báo nào đó chặn bot (lỗi "Không lấy được nội
   dung"), chỉ cần copy văn bản dán trực tiếp vào tab "Dán văn bản".

## Lấy Anthropic API key

Nếu bạn chưa có key riêng cho app này: vào
[console.anthropic.com](https://console.anthropic.com) → API Keys → Create Key.
Lưu ý đây là API trả phí theo lượt dùng (khác với gói Claude.ai), nên cân
nhắc đặt giới hạn chi tiêu (spending limit) trong phần Billing nếu nhiều
người trong phòng cùng dùng chung app.

## Có thể mở rộng sau

- Lưu lịch sử các bài đã tóm tắt vào Supabase (giống các app khác).
- Cho chọn nhiều "giọng văn" khác nhau (trang trọng / gần gũi hơn).
- Tự sinh thêm 1-2 hashtag gợi ý (tùy chọn, hiện đang tắt theo yêu cầu
  giữ tóm tắt thuần văn bản).
