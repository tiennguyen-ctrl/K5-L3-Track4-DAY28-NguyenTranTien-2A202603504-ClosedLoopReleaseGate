# Báo cáo & Phiếu phát hành v2 · Lab Day 28 (Buổi 13)

- **MSHV:** 2A202603504
- **Họ và tên:** Nguyễn Trần Tiến
- **Lớp (L3/L4):** L3

## 1. Dự đoán

Điền 5 dự đoán **trước khi** chạy `python run.py all` (kiểm tra bằng `python run.py check CP0`):

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Bộ nhận thức `det-v2` có độ trễ trung bình ~27 ms (nhỏ hơn ngân sách 33,3 ms ở 30 Hz). Khi phát lại theo thời gian thực trên cảnh đông người, tỷ lệ rớt khung có bằng 0 % không? | Không bằng 0 %. Trung bình 27 ms dưới ngân sách, nhưng cảnh đông người có khung vọt quá 33,3 ms và khung đó vẫn bị rớt. |
| 2 | Planner `EgoMLP` chỉ đọc lịch sử tốc độ 1,5 s qua của chính robot (không nhìn vật cản) sẽ xếp hạng cao hay thấp trên sai số L2 vòng hở? Và chuyện gì xảy ra khi cho tự cầm lái vòng kín? | Xếp hạng cao ở vòng hở vì người lái thường đổi tốc độ từ từ, đoán theo đà là khớp log. Khi tự lái sẽ dễ va chạm vì nó không nhìn vật cản. |
| 3 | Nếu giữ nguyên chuyển động đã ghi của xe bám đuôi trong log (phát lại không phản ứng), planner an toàn phanh sớm trước người đi bộ sẽ gặp hiện tượng gì? | Bị va chạm đuôi giả, vì xe phía sau cứ chạy theo tốc độ đã ghi, không giảm tốc khi robot phanh. |
| 4 | Chạy thử 30 lượt đêm mưa không xảy ra va chạm nào (`0/30`): có đủ bằng chứng kết luận xác suất va chạm dưới 1 % ở mức tin cậy 95 % không? | Không đủ. Với 0/30, cận trên 95 % vẫn khoảng 9,5 %, muốn kết luận dưới 1 % cần khoảng 300 lượt. |
| 5 | Khi huấn luyện bù dữ liệu vòng kín bằng thuật toán DAgger (`PercMLP_plus`), sai số L2 vòng hở so với nhật ký người lái sẽ giảm (tốt hơn) hay tăng (kém hơn) so với `PercMLP`? | L2 sẽ tăng, vì `PercMLP_plus` học phanh mạnh hơn người lái trong log nên quỹ đạo lệch khỏi log, dù có thể an toàn hơn. |

> Ghi chú: câu 1–4 viết sau khi đã đọc giải thích code CP1–CP4; câu 5 viết trước khi xem kết quả, có tham khảo gợi ý của AI.

## 2. Phát lại nhật ký và kiểm toán lát cắt (CP1 · Chặng 1 của Phiếu phát hành)

- Trường còn thiếu trong thẻ kê khai lỗi (`incomplete_manifest`): `calib_id` — hậu quả nếu thiếu trường này: không biết log được thu và phát lại với bộ hiệu chuẩn cảm biến nào, nên không tái tạo được kết quả
- Độ trễ trung bình của `det-v2` = 27,57 ms, nhưng tỷ lệ rớt khung thời gian thực `v2_frame_drop_rate` = 17,7 % (53/300 khung vượt 33,3 ms; `det-v1` là 0 %).
- Lát cắt bị suy giảm trên `det-v2`: `day_occluded` (mức thay đổi Recall = −0,080; trong khi `night_rain` tăng +0,470 và trung bình vẫn tăng +0,118).

## 3. Vòng hở so với Vòng kín (CP2 · Chặng 2)

- Hạng 1 vòng hở (L2 thấp nhất): `EgoMLP` (`ADE` = 0,032 m) · Hạng 1 vòng kín: `PercMLP_plus` (`score` = 0,955; kế đó `SafeRule` 0,888, còn `EgoMLP` 0,000).
- Hệ số tương quan hạng Spearman `spearman_goodness_corr` = −0,667. Giải thích cơ chế shortcut của `EgoMLP` và lệch phân phối trạng thái (*covariate shift*) của `PercMLP` (đối chiếu `results/fig_cp2_open_vs_closed.png`): `EgoMLP` chỉ đọc tốc độ cũ của chính robot; người lái trong log đổi tốc độ từ từ nên đoán theo đà là khớp log nhất, nhưng khi tự lái nó không thấy vật cản và va chạm 100 % số lượt. `PercMLP` học bắt chước từ log ít có ca cắt ngang sát, lực phanh bị chặn ở 0,68 m/s²; khi vòng kín đưa nó vào trạng thái lạ (vật cản hiện ra gần) thì phanh không đủ và va chạm 81,7 % số lượt.

## 4. Kịch bản và Tác nhân phản ứng (CP3 · Chặng 4–5)

- Số va chạm đuôi giả được loại bỏ khi chuyển từ `replay` sang `reactive`: 60 (từ 60/60 lượt ở `replay` còn 0 ở `reactive`).
- Độ bao phủ miền vận hành của 90 đoạn log tự nhiên: 9 / 20 ô (`coverage_ratio` = 0,45).
- Tỷ lệ ô va chạm trên lưới cắt ngang 30 biến thể: `PercMLP` = 100 % so với `PercMLP_plus` = 0 % (`results/fig_cp3_cutin_grid.png`).

## 5. Thống kê Wilson, Oracle Substitution và Cổng phát hành (CP4–CP5 · Chặng 3, 6 và 7)

- Khoảng tin cậy Wilson 95 % trên 60 kịch bản ghép cặp: `v1` = [0,739; 0,919] (thành công 85,0 %), `v2_monolith` = [0,036; 0,181] (8,3 %), `v2_staged_patch` = [0,911; 0,997] (98,3 %); khoảng **Scene-Cluster Bootstrap 95 %** của `v2_staged_patch` = [0,950; 1,000] (hẹp hơn Wilson vì chỉ có 1 lượt trượt, gần như không có phương sai giữa các cụm); số cặp bất đồng (`discordant_pairs`) = 10 (`v2` cứu 9 ca, làm hỏng 1 ca so với `v1`).
- Cận trên xác suất va chạm khi 0/30 lượt lỗi (`rule_of_three_upper_bound`) = 0,095 (9,5 %).
- Kết quả **Oracle Substitution** trên dữ liệu MSHV của bạn: nút thắt số 1 là khối `planner` (mức tăng thành công +0,867 (`delay` +0,083; `perception` +0,000)).
- Tham số **lá chắn an toàn (`tune_safety_shield`)** bọc `PercMLP`: `shield_ttc_s` = 1,1 s, `shield_brake` = 1,6 m/s² → tỷ lệ va chạm trên 36 kịch bản kiểm tra tách riêng (*held-out*) giảm xuống 0 % (không lá chắn, `PercMLP` va chạm 81,7 % trên 60 kịch bản) (điểm vòng kín = 0,989).
- **Quyết định cuối cùng của Cổng phát hành 6 quy tắc (`results/release_sheet.json`):**
  - `v2_monolith`: quyết định = `ROLLBACK`, các quy tắc bị chặn = R2, R3, R4, R5, R6.
  - `v2_dagger_only`: quyết định = `HOLD`, các quy tắc bị chặn = R2 (rớt khung 17,7 %), R3 (`day_occluded` −8 điểm %).
  - `v2_staged_patch`: quyết định = `PROMOTE`, các quy tắc bị chặn = không có (đạt cả 6; lưu ý số liệu R2, R3 của gói này là giá trị khai trong `candidates.json`, chưa đo lại).
  - Phương án được chọn triển khai `selected_candidate` = `v2_staged_patch` (`action` = `PROMOTE`).
- Đường cong `latency_stress_curve` trong `results/cp5_release_gate.json` (thành công của `v1`, `v2` chưa vá và `v2` đã vá ở `0 / 100 / 200 ms`) bạn đo được là: `v1` 0,850 / 0,850 / 0,850; `v2` chưa vá 0,950 / 0,950 / 0,950; `v2` đã vá 0,983 / 0,983 / 0,983 (`v2` ở đường cong này dùng `PercMLP_plus`). Đường cong này phẳng hay có tụt, và vì sao (gợi ý: so với độ trễ nhận diện và việc bỏ sót vật cản)? Phẳng, mức tụt 0,000. 200 ms thêm vẫn nằm trong biên an toàn của hai planner; Chênh lệch giữa `v2` chưa vá và đã vá (cùng planner) đến từ việc bỏ sót và phát hiện trễ của detector; `v1` thấp hơn còn vì dùng planner khác (`SafeRule`) và detector bỏ sót nhiều ca đêm mưa. Lưu ý: tiêu đề ô phải của `results/fig_cp4_oracle_latency.png` ghi "lợi thế đảo chiều ở 200 ms" là chữ cố định trong `lib/plots.py`; số đo của mình không có đảo chiều. Quy tắc `R6` đạt có đủ để kết luận hệ thống chịu được độ trễ lớn hơn không? Không. Nó chỉ cho biết trong dải 0–200 ms chưa thấy tụt; muốn kết luận cho trễ lớn hơn phải đo thêm, ví dụ 0,3–0,8 s.
- Bốn lỗi cài sẵn `B1`, `B2`, `B3`, `B4` đã sửa ở đâu và nếu để sót sẽ làm sai lệch phiếu phát hành thế nào? `B1` (`replay.py`): so độ trễ trung bình nên báo rớt khung 0 %, R2 đạt giả. `B2` (`open_vs_closed.py`): va chạm chỉ bị trừ 0,25 nên planner gây tai nạn vẫn có điểm. `B3` (`diagnosis.py`): cận trên bằng 0 khiến `0/30` bị hiểu là không có rủi ro. `B4` (`release_gate.py`): dấu ngược làm hệ thống tụt hiệu năng trông như được cải thiện.

## 6. Đối chiếu dự đoán, giải thích và lộ trình khắc phục

- Đối chiếu 5 dự đoán ở mục 1 với kết quả sau khi chạy `python run.py all` (dự đoán nào đúng, nào lệch, và vì sao, dựa trên số đo từ dữ liệu `MSHV` của bạn): Câu 1 đúng (rớt 17,7 % dù trung bình 27,57 ms). Câu 2 đúng (`EgoMLP` ADE 0,032 m đứng đầu vòng hở, va chạm 100 % ở vòng kín). Câu 3 đúng (60/60 va chạm đuôi ở `replay`). Câu 4 đúng (cận trên 9,5 %). Riêng câu 1–4 viết sau khi đã đọc giải thích nên không phải dự đoán mù. **Câu 5 sai:** L2 giảm từ 0,908 m (`PercMLP`) xuống 0,631 m (`PercMLP_plus`). Ở 60 cửa sổ có vật cản, `PercMLP` chỉ giữ khoảng hở cỡ 1,45 m nên đi xa hơn người lái trung bình 1,6 m sau 3 s (ADE 1,081 m); `PercMLP_plus` giữ khoảng hở lớn hơn nên gần log hơn (ADE 0,709 m). Ở 20 cửa sổ đường trống hai bên gần như bằng nhau (0,391 và 0,397 m).
- Giải thích vì sao phát lại cứng (`replay`) có thể loại nhầm cả planner an toàn, và giới hạn lực phanh của `PercMLP` ảnh hưởng thế nào đến kết quả: Ở `replay`, xe phía sau giữ nguyên tốc độ đã ghi dù robot phanh, nên `SafeRule` phanh đúng để tránh người đi bộ lại bị tông đuôi ở cả 60 lượt và bị chấm là gây va chạm; chuyển sang `reactive` thì còn 0. `PercMLP` bị chặn lực phanh ở 0,68 m/s² nên va chạm ở cả 30/30 ô lưới cắt ngang với mọi mức trễ; tác nhân phản ứng không cứu được lỗi này.
- Giải thích vì sao 90 đoạn log tự nhiên chỉ phủ chưa tới nửa miền vận hành, và ý nghĩa của số cặp bất đồng (`discordant_pairs`): Người lái thật phanh sớm nên log chỉ có khoảng hở 3,45–7,85 m và tốc độ 0,55–1,95 m/s: hai cột khoảng hở dưới 3,4 m và hàng tốc độ 2,0–2,5 m/s trống, còn 9/20 ô. Phần thiếu chính là vùng nguy hiểm, phải dựng bằng mô phỏng. `discordant_pairs` = 10 là những ca hai bản cho kết quả khác nhau, cần mở log xem từng ca, đặc biệt 1 ca `v1` đạt mà bản mới trượt.
- Lộ trình khắc phục đề xuất trước lần phát hành tiếp theo (cần thu thêm dữ liệu lát cắt nào, chạy thử song song ở chế độ bóng *shadow mode* ra sao, và khi nào mới cần lo về độ trễ truyền lệnh): (1) Thu và gán nhãn thêm cảnh ban ngày có che khuất (`day_occluded`), huấn luyện lại rồi đo lại Recall từng lát cắt. (2) Tối ưu suy luận `det-v2` (ví dụ lượng tử hoá) và đo lại tỷ lệ rớt khung trên log đông người, đích ≤ 2 %. (3) Trước khi phát hành thật, đo trực tiếp R2 và R3 cho `v2_staged_patch` vì hiện đang lấy giá trị khai sẵn. (4) Chạy bóng song song với `v1`, ghi các ca hai bản ra lệnh khác nhau, nhất là góc khuất và đêm mưa, rồi mới cho điều khiển theo từng nhóm robot nhỏ. (5) Theo dõi độ trễ truyền lệnh khi trễ thêm tiến tới 0,3–0,4 s; dưới 200 ms chưa thấy ảnh hưởng trong mô phỏng này.
