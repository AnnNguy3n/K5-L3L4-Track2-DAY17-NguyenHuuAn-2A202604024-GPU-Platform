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

Tôi dùng 8 worker để đo matrix trên laptop macOS. Chín dự đoán được lưu ở commit `ddcc789` trước khi đo. Sau khi sửa demo và các runner, `s2 spawn` chạy thành công và matrix có kết quả ở cả 12 ô. Tôi giữ start method `spawn` cho process pool và dùng semaphore để giới hạn số tác vụ async chạy đồng thời. [Dự đoán ban đầu](../../submission/s2/predictions.yaml) · [Demo spawn](../../lab/s2/demo_spawn.py) · [Các runner](../../lab/s2/executors.py) · [Kết quả matrix](../../results/s2/matrix.json)

Chênh lệch lớn nhất là W2 dùng threads, đạt 7,39× so với dự đoán 4,00×. Phần băm SHA-256 nhả GIL nên các thread có thể băm song song. Với W1 là vòng lặp Python thuần, threads chỉ đạt 0,99× còn processes đạt 4,97×. Ở W3, threads và async cùng hoàn thành trong khoảng 0,78 s vì cả hai có thể xử lý các request khác trong lúc chờ socket. [Đối chiếu dự đoán và số đo](../../submission/s2/FINDINGS.md#dự-đoán-và-kết-quả-matrix)

Khi tăng từ 1 lên 8 process ở W1, thời gian giảm từ 1,894 s xuống 0,328 s. Speed-up đạt 5,78× và hiệu suất ở 8 process là 72,2%. Tôi fit định luật Amdahl từ ba mốc 2, 4 và 8 process, ước lượng phần thời gian tuần tự là 4,41% trong điều kiện đo này. [Kết quả scaling W1](../../results/s2/scale_w1_processes.json) · [Cách tính Amdahl](../../submission/s2/FINDINGS.md#scaling-w1-và-định-luật-amdahl)

Ở CP4, tôi dùng toàn bộ mã kiện làm khóa và SHA-256 để các process tính cùng một rank cho mỗi kiện. Với 4 worker, cả 6.000 kiện được xử lý đúng một lần và hệ số lệch tải là 1,025×. Khi mô phỏng hai policy trên cùng tải với cold start 0,197 s từ S1, Queue giảm p95 thời gian chờ từ 127 s xuống 2 s. Queue dùng thêm 117 worker-giây, đồng thời đưa tỷ lệ task chờ quá SLO 2 s từ 93,28% về 0%. [Phân tích CP4](../../submission/s2/FINDINGS.md#cp4--so-sánh-autoscale-theo-cpu-và-hàng-đợi) · [Kết quả shard](../../results/s2/shard.json) · [Mô phỏng CPU](../../results/s2/autoscale_cpu_sim.json) · [Mô phỏng Queue](../../results/s2/autoscale_queue_sim.json) · [Kết quả S2 đã export](../../results/s2.json)

Tôi dùng Codex để hỗ trợ sửa runner, shard và policy Queue, đối chiếu các JSON kết quả và soạn nháp phần trình bày S2.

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
