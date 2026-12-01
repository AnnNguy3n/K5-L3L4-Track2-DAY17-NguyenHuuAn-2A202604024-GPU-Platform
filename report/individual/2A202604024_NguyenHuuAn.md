# Báo cáo cá nhân · Lab 17

## 1. Thông tin học viên

- Họ và tên **Nguyễn Hữu An**
- MSSV **2A202604024**
- Lớp **L3-Track2**
- Email **26ai.annh2@vinuni.edu.vn**
- Ngày học Day17 **01-12-2026**
- Tôi đo S1 trên GPU Tesla T4 thật của Google Colab và chạy S2 trên laptop macOS arm64 với Python 3.12.16. [Môi trường Colab](../../results/env.json) · [Môi trường laptop](../../results/local.json)
- [Repo bài nộp](https://github.com/AnnNguy3n/K5-L3L4-Track2-DAY17-NguyenHuuAn-2A202604024-GPU-Platform)

## 2. Tóm tắt cách làm

Tôi dùng profile để chọn từng thay đổi trên GPU, rồi so sánh cách chạy tuần tự, threads, processes và async trên laptop. Sau khi sửa chia shard, tôi chạy lại hai policy autoscale trên cùng một trace. Ở CP5, tôi dùng throughput GPU làm mốc sizing và dùng kết quả mô phỏng để chọn tín hiệu hàng đợi cho dịch vụ phân loại kiện hàng. Kết quả S1 là số đo GPU, S2 gồm số đo laptop và mô phỏng, còn S3 là thiết kế dựa trên các giả định tải và chưa có số đo trên cụm Kubernetes.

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

Tôi chọn mở rộng bộ phân loại ảnh kiện hàng LogiX-VN từ một trạm lên 100 trạm. Với giả định peak 600 request/s và SLO p95 đầu cuối 150 ms, tôi tính cần hai replica API và hai replica inference ở peak. Mỗi replica inference dùng một T4. Tôi lên lịch làm nóng replica thứ hai trước giờ cao điểm và dùng độ sâu hàng đợi để scale thêm khi tải tăng. Tám phần của thiết kế trình bày tải, nút thắt, sizing, kiến trúc, GPU, manifest, tình huống lỗi và chi phí. [Thiết kế CP5](../../submission/s3/DESIGN.md) · [Thông số thiết kế](../../submission/s3/design.yaml)

Tôi viết ba manifest cho tầng GPU. Deployment chỉ chuyển pod sang Ready khi model đã load và warm-up thành công. Service chuyển request nội bộ đến pod Ready, còn ScaledObject đặt mức sàn theo lịch và tăng replica theo độ sâu hàng đợi. [Deployment](../../submission/s3/manifests/deployment.yaml) · [Service](../../submission/s3/manifests/service.yaml) · [Autoscaler](../../submission/s3/manifests/autoscaler.yaml)

## 4. Quyết định kỹ thuật

Tôi dùng throughput **1.925,71 ảnh/s** của lượt batch 16 làm mốc và giả định một replica phục vụ được 30% mức đó, khoảng **577,71 request/s** với một ảnh mỗi request. Sau khi áp dụng mức sử dụng mục tiêu 70%, năng lực để tính sizing là **404,40 request/s mỗi replica**. Vì vậy peak 600 request/s cần hai replica GPU. Nếu peak tăng gấp đôi lên 1.200 request/s và các giả định khác giữ nguyên, cần cả ba replica GPU trong giới hạn đã đặt. [Benchmark batch 16](../../results/s1/bench_trainloss-buffer.json) · [Phép tính sizing](../../submission/s3/DESIGN.md#3-sizing-và-cold-start)

## 5. Khó khăn và cách xử lý

Ở S1, thêm hai data worker giảm thời gian chờ batch nhưng làm throughput train giảm 6,20%, nên tôi chọn cấu hình khác dựa trên tốc độ cả epoch. Ở S3, cold start 0,197 s trong benchmark chỉ bao gồm phần khởi tạo model và lượt inference đầu sau khi checkpoint đã ở RAM. Tôi dùng 20 s làm giả định cho trường hợp có node GPU rảnh và xét thêm kịch bản 90 s nếu phải tạo node. Phép tính backlog cho thấy scale theo hàng đợi sau khi burst bắt đầu sẽ khó giữ SLO, nên tôi làm nóng trước ca và giới hạn hàng đợi. [Phân tích S1](../../submission/s1/OPTIMISE.md) · [Giả định cold start](../../submission/s3/DESIGN.md#3-sizing-và-cold-start)

## 6. Tự đánh giá

Kết quả tự kiểm là **14/14 mốc tiến độ** và **19/19 kiểm tra S3**. Điểm script công khai là **60/67**, trong đó S3 đạt **12/12**. Speed-up inference và train ở S1 vẫn chỉ đạt điểm một phần theo ngưỡng thực hành công khai. Phần thiết kế và vấn đáp do TA chấm. Tôi dùng Codex để trao đổi về sizing, hoàn thiện bản thiết kế và manifest, đối chiếu phép tính với JSON S1/S2 và hỗ trợ soạn báo cáo. [Rubric](../../RUBRIC.md)

## 7. Tài liệu tham khảo

- Hướng dẫn tám câu hỏi, đặc tả manifest và tiêu chí tự kiểm của bài Lab 17. [Hướng dẫn S3](../../docs/s3-design.md)
- Điều kiện pod nhận traffic và cách yêu cầu GPU trong Deployment. [Kubernetes probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/) · [Kubernetes GPU scheduling](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/)
- Scale theo lịch, theo metric hàng đợi và cấu hình dự phòng. [KEDA Cron](https://keda.sh/docs/2.21/scalers/cron/) · [KEDA Prometheus](https://keda.sh/docs/2.21/scalers/prometheus/) · [KEDA ScaledObject](https://keda.sh/docs/2.21/reference/scaledobject-spec/)
- Quota GPU giữa các nhóm chạy batch và giá tham chiếu T4. [Kueue](https://kueue.sigs.k8s.io/docs/tasks/manage/administer_cluster_quotas/) · [Giá GPU Google Cloud](https://cloud.google.com/products/compute/gpus-pricing?hl=en)
