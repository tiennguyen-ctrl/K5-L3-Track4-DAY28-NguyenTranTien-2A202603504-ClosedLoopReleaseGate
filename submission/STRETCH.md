# Phần mở rộng · Lab Day 28

Khai báo AI: mã và bản nháp báo cáo này do Claude Code viết; số liệu lấy từ các lượt chạy bên dưới.

## ST1 · Bootstrap theo lượt và theo cụm cảnh

Lệnh: `python stretch/cluster_bootstrap.py` (số đầy đủ ở `stretch/cluster_bootstrap.json`). Cấu hình: 2000 lượt bootstrap, seed 13, khoảng tin cậy 95 %. ICC là độ giống nhau giữa các lượt trong cùng cụm (0 = độc lập, 1 = giống hệt).

### A. 60 kịch bản của `data/my_data`, 15 cụm

| Gói | Thành công | ICC | CI theo lượt | CI theo cụm | Tỷ lệ độ rộng cụm/lượt |
|---|---|---|---|---|---|
| `v1` | 85,0 % | 0,105 | [0,750; 0,933] | [0,750; 0,950] | 1,09 |
| `v2_monolith` | 8,3 % | −0,077 | [0,017; 0,150] | [0,033; 0,150] | 0,88 |
| `v2_staged_patch` | 98,3 % | 0,000 | [0,950; 1,000] | [0,950; 1,000] | 1,00 |

Trên dữ liệu này hai cách gần như bằng nhau. Lý do: `data/generate.py` gán `cluster_id` cho từng nhóm 4 kịch bản liên tiếp được sinh độc lập, nên trong cụm hầu như không có tương quan.

### B. Cảnh tương quan do mình dựng thêm

15 cảnh gốc, mỗi cảnh 4 lượt chỉ lệch nhau rất ít (khoảng cắt ±0,05 m, vận tốc đầu ±0,02 m/s).

| Planner | Thành công | ICC | CI theo lượt | CI theo cụm | Tỷ lệ độ rộng |
|---|---|---|---|---|---|
| `PercMLP` | 40,0 % | 1,000 | [0,267; 0,517] | [0,200; 0,667] | 1,87 |
| `SafeRule` | 100 % | không xác định (không có lượt trượt) | [1; 1] | [1; 1] | không xác định |

Khi 4 lượt trong cụm luôn cùng đạt hoặc cùng trượt, 60 lượt chỉ mang thông tin của khoảng 15 cảnh. Bootstrap theo lượt cho khoảng hẹp giả tạo; theo cụm rộng hơn 1,87 lần, gần mức lý thuyết √(1 + 3 × 1) = 2. Hàng `SafeRule` cũng cho thấy giới hạn của bootstrap: không thấy lỗi thì khoảng co thành một điểm, khi đó nên dùng Wilson hoặc quy tắc `3/N`.

**Kết luận:** nên lấy mẫu theo cụm khi các lượt đến từ cùng một cảnh. Mức chênh phụ thuộc vào tương quan thật, không tự xuất hiện chỉ vì đã gán mã cụm.

## ST2 · Săn ca nguy hiểm của `PercMLP_plus` bằng CEM

Lệnh: `python stretch/cem_hunter.py` (số đầy đủ ở `stretch/cem_hunter.json`).

- Lỗi = va chạm hoặc `min_ttc < 0,4 s`. Ngân sách 120 lượt gọi `lib.sim.run_episode`.
- Không gian: `v_init` 1,4–2,0 m/s, `gap_cut` 1,0–3,5 m, `extra_delay_s` theo hai dải.
- CEM: 6 thế hệ × 20 mẫu, giữ 5 mẫu có `min_ttc` nhỏ nhất, độ lệch chuẩn tối thiểu bằng 5 % miền.
- Monte Carlo và CEM lặp 50 seed (lấy trung bình); lưới đều 5 × 6 × 4 chạy một lần.

| Dải trễ thêm | Phương pháp | Số lỗi / 120 | Lượt đến lỗi đầu tiên (trung vị) |
|---|---|---|---|
| 0–0,8 s | Lưới đều | 48 | 2 |
| 0–0,8 s | Monte Carlo | 38,0 | 2 |
| 0–0,8 s | CEM | 101,3 | 2 |
| 0–0,2 s | Lưới đều | 16 | 2 |
| 0–0,2 s | Monte Carlo | 6,0 | 15,5 |
| 0–0,2 s | CEM | 67,8 | 15,5 |

### Đọc kết quả

- Với dải trễ 0–0,2 s (lỗi hiếm), CEM thu được số ca lỗi gấp **11,4 lần** Monte Carlo và **4,2 lần** lưới đều trong cùng ngân sách.
- Với dải 0–0,8 s, lỗi không còn hiếm (Monte Carlo đã gặp 32 %), nên CEM chỉ gấp 2,7 lần Monte Carlo và 2,1 lần lưới đều.
- CEM **không tìm ra lỗi đầu tiên nhanh hơn**: thế hệ đầu của nó cũng là lấy mẫu đều. Lợi ích nằm ở việc đào sâu vùng lỗi sau đó, nên mục tiêu "nhanh gấp 5 lần" chỉ đúng nếu đo bằng số ca lỗi so với Monte Carlo ở dải hẹp.
- CEM dồn mẫu vào phần nguy hiểm nhất, không phải đúng đường biên. Muốn xác định biên cần quét mịn như bảng dưới.
- Trong lượt CEM seed 0: dải rộng có 94 va chạm phía trước, 0 va chạm sau, 7 ca chỉ có TTC thấp; dải hẹp có 39, 0 và 33.

### Ảnh hưởng của độ trễ

Khoảng cắt lớn nhất vẫn còn lỗi (quét bước 0,01 m trong 1,0–3,5 m, `t_cut` 2,0 s, `v_lead` 0,05 m/s):

| `v_init` | trễ 0 s | 0,2 s | 0,4 s | 0,8 s |
|---|---|---|---|---|
| 1,4 m/s | không có lỗi | 1,24 m | 1,66 m | 3,50 m (chạm biên quét) |
| 1,7 m/s | không có lỗi | 1,28 m | 1,67 m | 3,50 m (chạm biên quét) |
| 2,0 m/s | 1,00 m | 1,31 m | 1,68 m | 2,70 m |

Độ trễ có ảnh hưởng rõ khi khoảng cắt nhỏ, nên đường `0 / 100 / 200 ms` phẳng ở CP5 không có nghĩa hệ thống miễn nhiễm với độ trễ. Tại 0,2 s, biên của `PercMLP_plus` (1,24–1,31 m) nằm dưới khoảng cắt 1,35–2,05 m mà `data/generate.py` dùng cho dữ liệu MSHV này, phù hợp với đường phẳng. Đây chưa phải chứng minh, vì phép quét dùng `t_cut`, `v_lead` khác và không mô phỏng trễ nhận diện. Ở 0,8 s, biên tại 2,0 m/s lại thấp hơn tại 1,4 m/s; mình chưa phân tích nguyên nhân.
