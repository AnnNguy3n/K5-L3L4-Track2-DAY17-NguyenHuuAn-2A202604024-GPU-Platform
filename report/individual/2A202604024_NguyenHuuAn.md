# Báo cáo cá nhân · Lab 17

> Đổi tên file theo `MSSV_HoTen.md`, điền thông tin thật và thay các đoạn hướng dẫn bên dưới bằng phần trình bày của bạn. Không dùng AI viết báo cáo thay mình. Các link có sẵn trỏ đến nơi bạn sẽ tạo bằng chứng; kiểm tra lại trước khi nộp.

## 1. Thông tin học viên

- Họ và tên:
- MSSV:
- Lớp:
- Email:
- Link repo bài nộp:
- Ngày học Day17 theo lịch lớp:
- Môi trường S1 và laptop S2:
- Nguồn S1: số đo GPU của mình hoặc fixture dự phòng; ghi rõ lựa chọn và lý do.

## 2. Tóm tắt cách làm

Trình bày ngắn đường đi từ profile GPU đến cách chạy song song, policy scale và thiết kế ứng dụng. Nêu checkpoint đã hoàn thành, checkpoint chưa hoàn thành và giới hạn bằng chứng của mình.

## 3. Kết quả và bằng chứng

### S1 — GPU

Tôi chạy ResNet-18 trên Tesla T4 của Google Colab, đo baseline và profile trước khi sửa pipeline, rồi thực hiện bốn lượt đo hợp lệ. Thử nghiệm `2workers` giúp tôi thấy thời gian chờ batch giảm từ 5,81 xuống 1,36 ms trong khi train throughput giảm 6,20%. Trong các lượt còn lại, gom loss theo nhóm cải thiện tốc độ train, còn tăng batch inference lên 32 cải thiện số ảnh xử lý mỗi giây. [Stack GPU](../../submission/s1/STACK.md) · [Benchmark baseline](../../results/s1/bench_baseline.json) · [Profile baseline](../../results/s1/profile_baseline_summary.json) · [Phân tích từng lượt](../../submission/s1/OPTIMISE.md)

Tôi export tag `trainloss-buffer-infer-bs32` vì cấu hình này cải thiện train 15,78% và inference 25,69% so với baseline. Kết quả dùng cho các phần sau là 2.392,21 ảnh/s, p95 4,37 ms mỗi batch và cold start 0,197 s. Agreement của lượt export đạt 100%. [Benchmark lượt gộp](../../results/s1/bench_trainloss-buffer-infer-bs32.json) · [Profile lượt gộp](../../results/s1/profile_trainloss-buffer-infer-bs32_summary.json) · [Kết quả S1 đã export](../../results/s1.json)

Tôi dùng Codex để trao đổi về cách tối ưu, đối chiếu số liệu và hỗ trợ soạn nháp phần trình bày. Tôi kiểm chứng các thay đổi bằng các lượt chạy Colab và đối chiếu kết luận với JSON do benchmark và profiler tạo ra.

### S2 — Cụm worker

Dẫn đến [dự đoán ban đầu](../../submission/s2/predictions.yaml), [FINDINGS.md](../../submission/s2/FINDINGS.md) và [s2.json](../../results/s2.json). Ghi commit lưu dự đoán trước matrix; chỉ ra bằng chứng spawn, matrix, scaling, shard và so sánh hai policy.

### S3 — Thiết kế scale

Dẫn đến [design.yaml](../../submission/s3/design.yaml), file `DESIGN.*` thực tế và từng manifest trong `submission/s3/manifests/`. Ghi ứng dụng được chọn và vị trí trả lời tám câu hỏi. Nếu làm bonus, dẫn đến các lệnh, số đo và giải thích tương ứng.

## 4. Quyết định kỹ thuật

Chọn các quyết định có tác động đến kết quả; dẫn số liệu và commit để giải thích vì sao chọn. Nêu một con số bạn có thể bảo vệ trong vấn đáp: nó được đo hoặc tính ở đâu, dùng đơn vị gì và thay đổi thế nào khi điều kiện đầu vào đổi.

## 5. Khó khăn và cách xử lý

Ghi lỗi thực tế, dấu hiệu quan sát, cách xử lý và kết quả kiểm tra lại. Nếu dùng fixture, mô tả giới hạn và những phần chưa được đo trên GPU thật.

## 6. Tự đánh giá

Đối chiếu CP1–CP5 và rubric. Dẫn kết quả tự kiểm, nêu các mục chưa đạt; phân biệt điểm script ước tính với điểm TA chưa chấm. Ghi công cụ AI đã dùng, mục đích và phần bạn tự kiểm chứng nếu có.

## 7. Tài liệu tham khảo

Liệt kê nguồn code, dữ liệu và tài liệu ngoài repo đã sử dụng, kèm link và phần được tham khảo. Nếu không dùng nguồn ngoài, ghi rõ.
