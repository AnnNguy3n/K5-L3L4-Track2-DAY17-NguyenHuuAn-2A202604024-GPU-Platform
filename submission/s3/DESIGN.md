# LogiX-VN · Phân loại ảnh kiện hàng ở 100 trạm

## 1. Ứng dụng và tải

Tôi mở rộng nguyên mẫu ResNet-18 từ một trạm thử nghiệm lên 100 trạm. Mỗi request mang một ảnh đã chụp của kiện hàng cùng mã trạm và mã ảnh. API kiểm tra ảnh, giải mã, chuẩn hóa đầu vào theo S1 rồi gọi tầng inference. Camera nhận nhãn để điều hướng kiện. Kiện quá hạn hoặc chưa có nhãn được đưa sang nhánh kiểm tra thủ công.

Tôi giả định có bốn giờ cao điểm, từ 08:00 đến 12:00 giờ Việt Nam, với tối đa 6 ảnh/s mỗi trạm. Tải peak là 100 × 6 = **600 request/s**. Trong 20 giờ còn lại, tôi giả định tải toàn hệ thống là 60 request/s. Tải trung bình ngày là `(4 × 600 + 20 × 60) / 24 = 150 request/s`, nên tỷ lệ peak/trung bình là **4×**. Các mức tải này đại diện cho một ca phân loại tập trung theo lịch và cần được đối chiếu với log camera nếu triển khai thật.

Tôi đặt mục tiêu **p95 đầu cuối ≤ 150 ms** từ lúc trạm gửi ảnh đến lúc nhận nhãn, để trạm còn thời gian điều hướng kiện. Ngân sách ban đầu gồm 35 ms cho truyền ảnh và trả kết quả, 25 ms cho API/tiền xử lý, 60 ms cho gọi tầng GPU, xếp hàng và inference, cùng 30 ms cho dao động. Tôi sẽ đánh giá SLO bằng p95 đầu cuối khi chạy thử tải và theo dõi riêng tỷ lệ request hợp lệ nhận được nhãn, với mục tiêu tối thiểu 99,5%. Request hết hạn hoặc bị từ chối do quá tải được tính vào phần thất bại.

## 2. Nút thắt và bằng chứng

- **CPU.** Giải mã, resize và kiểm tra ảnh chạy ở API. Trong W1 của S2, threads đạt 0,99× còn processes đạt 4,97× với cùng 8 worker trong matrix. Kết quả này là cơ sở để dùng nhiều process cho phần Python thuần. Năng lực của API cần đo với chính luồng giải mã và resize, vì W1 đo một workload khác. [Kết quả matrix và giải thích W1](../s2/FINDINGS.md#dự-đoán-và-kết-quả-matrix)
- **GPU.** Benchmark S1 đo ResNet-18 trên ảnh CIFAR-10 với Tesla T4. Lượt batch 32 đạt **2.392,21 ảnh/s** và p95 **4,37 ms** cho bước inference. Lượt batch 16 đạt **1.925,71 ảnh/s**. Khi chia tải cho nhiều pod và chỉ chờ gom batch tối đa 10 ms, số ảnh mỗi batch có thể nhỏ hơn cả hai lượt benchmark. Tôi dùng số đo batch 16 làm mốc hiệu năng và lấy 30% throughput để ước lượng năng lực một replica, có tính đến batch nhỏ và overhead phục vụ. Model triển khai cho LogiX-VN cần trọng số được huấn luyện trên ảnh kiện hàng với bộ nhãn dùng tại trạm. Tôi sẽ đo lại throughput và độ trễ với model và ảnh đầu vào đó để kiểm chứng ước lượng. [Dữ liệu S1](../../lab/s1/prepare_data.py#L20) · [Kết quả S1 batch 32](../../results/s1.json) · [Benchmark batch 16](../../results/s1/bench_trainloss-buffer.json)
- **I/O và hàng đợi.** Ảnh đến theo đợt và API có thể chờ RPC dù CPU nhàn. Trong S2, policy Queue giảm p95 chờ từ **127 s xuống 2 s** trên cùng trace, với **325 so với 208 worker-giây**. Tôi dùng kết quả này để chọn độ sâu hàng đợi làm tín hiệu scale tầng inference. Độ trễ đầu cuối của LogiX-VN cần được kiểm tra bằng tải ảnh riêng. [Kết quả mô phỏng và phân tích S2](../s2/FINDINGS.md#cp4--so-sánh-autoscale-theo-cpu-và-hàng-đợi)

## 3. Sizing và cold start

Mọi request hợp lệ đi qua cả hai tầng, nên `load_share = 1` và `λ_tầng = 600 request/s` ở peak. Tôi dùng `ceil(λ_tầng / (X × ρ))` cho số replica và `L = λ_tầng × W` cho lượng request trung bình đang ở tầng đó.

| Tầng | Năng lực giả định X | ρ | Replica min / peak | W trung bình giả định | L tại peak |
|---|---:|---:|---:|---:|---:|
| API CPU | 800 request/s | 0,65 | 1 / ⌈600 / 520⌉ = **2** | 8 ms | 4,8 request |
| Inference GPU | 577,71 request/s | 0,70 | 1 / ⌈600 / 404,40⌉ = **2** | 25 ms | 15 request |

Tôi ước lượng tầng API có bốn process trên bốn vCPU, mỗi ảnh dùng khoảng 5 ms CPU, nên `X ≈ 4 / 0,005 = 800 request/s` nếu tải phân bố đều giữa process. Tầng GPU dùng `X = 0,30 × 1925,71395132285`. Đây là năng lực một replica trước khi áp dụng mức sử dụng mục tiêu. Một replica mỗi tầng đủ cho 60 request/s ngoài giờ theo các giả định trên. Nếu tải peak tăng gấp đôi lên 1.200 request/s, công thức cho **3 replica mỗi tầng**. Khi đó ba GPU vừa đủ theo công suất mục tiêu và không còn replica dự phòng.

Cold start S1 là **0,197 s**, đo từ lúc dựng model, nạp state đã đọc vào RAM đến khi batch đầu hoàn tất. Trong thiết kế, tôi giả định API cần **5 s** để Ready. Tầng GPU cần **20 s** nếu có node GPU rảnh, gồm scheduling, lấy image và model, warm-up và probe. Nếu phải tạo node mới, tôi dùng **90 s** để phân tích độ nhạy. Đây là các giả định triển khai. [Phạm vi timer S1](../../lab/s1/bench.py)

Ở peak, lượng đến trong 5 s của API là **3.000 request**, còn trong 20 s của GPU là **12.000 request**. Với một GPU Ready ở công suất mục tiêu 404,40 request/s, tồn tăng xấp xỉ `(600 − 404,40) × 20 = 3.912 request` nếu nhận toàn bộ tải. Nếu chờ node 90 s, con số tăng lên khoảng **17.604 request**. Hai mức này vượt xa lượng chờ cho phép với SLO 150 ms. Vì vậy tôi giữ hai replica Ready trước ca cao điểm và dùng giới hạn hàng đợi để bảo vệ latency khi tải đến bất ngờ.

## 4. Kiến trúc và tín hiệu scale

```mermaid
flowchart LR
  Camera["Camera tại trạm"] -->|"Ảnh và mã kiện"| API["Deployment API CPU"]
  API -->|"Ảnh đã chuẩn hóa"| Svc["Service inference nội bộ"]
  Svc --> Q["Hàng đợi giới hạn trong mỗi pod GPU"]
  Q --> GPU["Gom batch và chạy ResNet-18 trên T4"]
  GPU -->|"Nhãn qua API"| Camera
  API -->|"Quá tải hoặc quá hạn"| Manual["Nhánh kiểm tra thủ công"]
  Q -.->|"Độ sâu hàng đợi"| Prom["Prometheus"]
  Prom -.-> KEDA["KEDA và HPA"]
  KEDA -.->|"Scale Deployment GPU"| GPU
```

- **API CPU.** Deployment nhận ảnh, kiểm tra ảnh hỏng, chuẩn hóa và giới hạn tốc độ theo trạm. Scale theo CPU với mục tiêu 65%, đồng thời theo dõi thời gian tiền xử lý và lỗi downstream. Giữ sẵn hai replica trước ca cao điểm.
- **Inference GPU.** Service nội bộ điều hướng tới pod Ready. Mỗi pod giữ tối đa 32 request đang chờ, gom tối đa 32 ảnh hoặc đợi 10 ms từ ảnh đầu tiên, tùy điều kiện nào đến trước. Request chờ quá 40 ms được trả lỗi quá tải cho API. API tránh retry hàng loạt và chuyển kiện hết hạn sang nhánh thủ công.
- **Scale GPU.** KEDA đặt mức sàn theo lịch là hai replica từ 07:55 đến 12:00. Trigger Prometheus dùng tổng số request đang chờ, với mục tiêu trung bình tám request chờ trên mỗi replica. Hai trigger hoạt động trong khoảng 1–3 replica. HPA ổn định scale-down 120 s để tránh giảm ngay sau một đợt tải ngắn. Nếu truy vấn metric lỗi ba lần liên tiếp, KEDA dùng mức dự phòng hai replica. Mỗi pod xuất gauge bằng 0 khi queue trống để truy vấn vẫn phân biệt được tải thấp với mất metric. Hàng đợi có giới hạn xử lý burst ngắn trong khi vòng scale và khởi động pod diễn ra. [KEDA Cron scaler](https://keda.sh/docs/2.21/scalers/cron/) · [KEDA Prometheus scaler](https://keda.sh/docs/2.21/scalers/prometheus/) · [Cấu hình ScaledObject](https://keda.sh/docs/2.21/reference/scaledobject-spec/)

## 5. GPU và quota

Tôi chọn **một NVIDIA T4 riêng cho mỗi pod** vì đây là GPU đã đo ở S1. Sizing cần 1 GPU ngoài giờ và 2 GPU ở peak, với giới hạn scale-out 3 GPU. Tôi ưu tiên tách pod theo node để mất một node vẫn còn pod phục vụ. GPU riêng giúp giữ tải của job khác ra khỏi phép tính latency. Cần đo lại throughput và p95 nếu chuyển loại GPU hoặc thử time-slicing, MPS hay MIG trên phần cứng hỗ trợ.

Thiết kế ban đầu dành một node pool T4 cho serving. Nếu cụm có nhiều nhóm, tôi giữ phần GPU phục vụ trực tuyến ngoài quota huấn luyện và dùng Kueue `ResourceFlavor` cho T4 cùng `ClusterQueue` để chia số GPU còn lại cho các Job huấn luyện. Mức dự phòng cho scale hoặc rollout chỉ có tác dụng khi cluster còn thiết bị phù hợp để cấp. Tôi lên lịch rollout khi có ít nhất một GPU trống cho pod mới. [Quản lý quota Kueue](https://kueue.sigs.k8s.io/docs/tasks/manage/administer_cluster_quotas/)

## 6. Manifest cho tầng GPU

| File | Vai trò |
|---|---|
| [deployment.yaml](manifests/deployment.yaml) | Chạy inference trên node có nhãn `accelerator=nvidia-t4`, yêu cầu một GPU, và giữ pod cũ trong rollout cho tới khi pod thay thế Ready. |
| [service.yaml](manifests/service.yaml) | Mở cổng nội bộ 8080 cho API gọi các pod Ready. |
| [autoscaler.yaml](manifests/autoscaler.yaml) | Bật scale theo lịch và theo hàng đợi, với tối thiểu một và tối đa ba pod. |

Image trong manifest là tên tham chiếu của bản thiết kế. Image triển khai cần chứa model ở `/models/resnet18.pt`, phục vụ `POST /predict`, công bố `/metrics` và trả HTTP 200 ở `/readyz` sau khi nạp weights lên GPU và warm-up thành công. Trước đó probe nhận mã 503. Container đọc các ngưỡng batch và queue từ biến môi trường của Deployment. Cụm triển khai cần GPU device plugin NVIDIA, node có nhãn tương ứng, KEDA và Prometheus thu metric theo từng pod với nhãn `job="parcel-inference"`. Phạm vi CP5 là thiết kế và kiểm tra manifest trong repo. [Kubernetes readiness probe](https://kubernetes.io/docs/concepts/workloads/pods/probes/) · [Kubernetes GPU scheduling](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/)

## 7. Hỏng hóc và cách phản ứng

| Tình huống | Phát hiện | Phản ứng |
|---|---|---|
| Camera gửi ảnh lỗi hoặc gửi lại cùng mã ảnh | Tỷ lệ lỗi giải mã và số request trùng theo trạm tăng | Trả 422 cho ảnh lỗi, tái sử dụng kết quả theo khóa mã trạm và mã ảnh, chuyển kiện chưa có nhãn sang kiểm tra thủ công. |
| Model mới lỗi warm-up hoặc thiếu VRAM | Pod chưa Ready, log báo lỗi CUDA hoặc rollout vượt thời gian cho phép | Giữ các pod cũ đang Ready, dừng rollout và quay lại image đã chạy ổn định. |
| Nhiều trạm gửi ảnh đồng thời | Độ sâu hàng đợi, tuổi request lâu nhất và p95 đầu cuối cùng tăng | Scale theo queue, giới hạn tải từng trạm, từ chối sớm khi queue đầy và chuyển kiện quá hạn sang nhánh thủ công. |
| Mất node GPU giữa ca | Node NotReady, số replica Ready và tốc độ trả nhãn giảm | Service bỏ endpoint lỗi và scheduler tạo pod thay thế khi có GPU. Trong lúc đó xử lý trong khả năng của pod còn lại và giảm tải nhận vào. |

## 8. Chi phí và phương án rẻ hơn

Tôi dùng giá tham chiếu on-demand **0,35 USD/GPU-giờ** cho T4 của Google Cloud Compute Engine tại Iowa (`us-central1`). Tôi tính riêng GPU. Chi phí VM, CPU, RAM, lưu trữ, mạng và GPU node dự phòng còn phụ thuộc mô hình vận hành. Số GPU-giờ dưới đây giả định thời gian GPU được cấp và tính tiền đi theo lịch replica. [Giá GPU của Google Cloud](https://cloud.google.com/products/compute/gpus-pricing?hl=en)

| Kịch bản | GPU-giờ/ngày | USD/ngày |
|---|---:|---:|
| Giữ 1 replica suốt ngày | 24 | 8,40 |
| Giữ 2 replica suốt ngày | 48 | 16,80 |
| Một replica ngoài giờ, hai replica trong ca peak, với 5 phút làm nóng trước ca và 2 phút ổn định sau ca | 28 + 7/60 ≈ 28,1167 | 9,8408 |

Kịch bản theo ca có `(4 × 600 + 20 × 60) × 3.600 = 12.960.000 request/ngày` nếu phục vụ hết tải giả định. Chi phí là `9,8408 / 12.960.000 × 1.000 ≈ 0,0007593 USD/1.000 request`. Phép tính theo lịch dùng hai GPU cho ca peak và chưa cộng các đợt scale lên replica thứ ba.

Một hướng giảm chi phí là tối ưu tầng inference để phục vụ peak với một T4. Với mức sử dụng mục tiêu 70%, một replica phải đạt ít nhất `600 / 0,70 ≈ 857,14 request/s` trong load test và vẫn giữ p95 đầu cuối ≤ 150 ms. Nếu đạt điều kiện này, chi phí phần GPU có thể giảm từ khoảng 9,84 xuống 8,40 USD/ngày, tức **14,6%**. Khi chỉ có một GPU, mất node sẽ làm gián đoạn việc trả nhãn tới khi pod thay thế Ready. Tôi chọn cấu hình hai replica trong ca peak vì chi phí chênh lệch nhỏ hơn tác động của gián đoạn tại trạm.
