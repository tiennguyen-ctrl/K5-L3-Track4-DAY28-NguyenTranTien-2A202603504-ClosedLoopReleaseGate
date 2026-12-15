# Phản tư và khai báo sử dụng AI · Lab Day 28 (Buổi 13)

## 1. Khai báo sử dụng công cụ AI

- Công cụ đã dùng (ghi `Không sử dụng` nếu tự làm hoàn toàn): Claude Code (mô hình Claude Sonnet 5.5)
- Mục đích sử dụng: Đọc hiểu đề; viết toàn bộ code CP1–CP5, gồm cả `safe_policy_action` (hằng số do AI dò ngẫu nhiên trên kịch bản tổng hợp, không dùng dữ liệu MSHV); gợi ý 5 dự đoán; chạy pipeline; viết mã và báo cáo phần mở rộng ST1, ST2; soạn nháp `REPORT.md` và phần phản tư này.

## 2. Kiểm chứng độc lập

- Nêu ít nhất một kết quả hoặc quy tắc cổng bạn đã tự kiểm chứng bằng số đo / kiểm thử đơn vị (nếu AI từng gợi ý sai, nêu rõ chỗ sai và cách phát hiện): (Các phép kiểm sau do Claude chạy.) Test CP1–CP5 đều đạt và `evaluate.py` cho 69,5/70 trên `P1`, `P2`. Đối chiếu số: rớt khung 53/300 = 17,7 %; cận trên khi 0/30 là 1 − 0,05^(1/30) = 0,095. Chỗ AI gợi ý sai: dự đoán câu 5 ("L2 sẽ tăng"), phát hiện khi đo thấy L2 giảm từ 0,908 m xuống 0,631 m.
