# S2 — Kết quả đo song song và scaling (CP3)

## Dự đoán và kết quả matrix

Em đo trên laptop macOS arm64, dùng Python 3.12.16 và 8 worker theo cấu hình dự đoán. Matrix chạy đủ 12 ô. Với từng workload, em tính speed-up bằng thời gian chạy tuần tự chia cho thời gian của cách chạy tương ứng. Bảng dưới dùng dự đoán đã commit ở `ddcc789` trước lúc đo. [Dự đoán ban đầu](predictions.yaml) · [Kết quả matrix](../../results/s2/matrix.json)

| Workload | Cách chạy | Dự đoán | Đo được |
|---|---|---:|---:|
| W1 — tính tuyến đường | Threads | 0,95× | 0,99× |
| W1 — tính tuyến đường | Processes | 2,50× | 4,97× |
| W1 — tính tuyến đường | Async | 1,00× | 1,01× |
| W2 — SHA-256 | Threads | 4,00× | 7,39× |
| W2 — SHA-256 | Processes | 3,00× | 4,59× |
| W2 — SHA-256 | Async | 1,00× | 0,99× |
| W3 — gọi server cục bộ | Threads | 7,00× | 7,70× |
| W3 — gọi server cục bộ | Processes | 5,00× | 6,80× |
| W3 — gọi server cục bộ | Async | 7,50× | 7,68× |

- **W1.** Threads và async đều quanh 1×. Vòng lặp Python thuần giữ GIL nên threads khó tăng tốc. Ở ô async, harness vẫn gọi hàm tính đồng bộ ngay trong event loop. Processes đạt 4,97×, gần gấp đôi mức em dự đoán. Có thể em đã ước lượng chi phí tạo pool và giao 16 task hơi cao. Với lượng tính toán của lần đo này, lợi ích chạy trên nhiều lõi vẫn rõ dù tổng thời gian có tính cả khởi động pool.
- **W2.** Threads đạt 7,39× so với dự đoán 4,00×. Khi SHA-256 băm từng khối 1 MB, thư viện C nhả GIL, nên nhiều thread có thể băm song song. Processes cũng cao hơn dự đoán, đạt 4,59×. Chi phí tạo process và gửi task qua IPC có thể góp phần vào chênh lệch giữa hai cách, nhưng matrix chưa đo riêng các chi phí đó. Async quanh 1× vì hàm băm vẫn chạy đồng bộ trong event loop.
- **W3.** Mỗi request chủ yếu chờ socket. Threads, processes và async đều có thể chồng lấp thời gian chờ của nhiều request. Em dự đoán processes chỉ đạt 5,00×, nhưng đo được 6,80×. Với 96 request, chi phí tạo pool được chia cho nhiều task hơn W1 và W2. Threads và async lần lượt mất 0,780 s và 0,782 s cho cả lượt. Chênh lệch khoảng 2 ms trong một lần chạy quá nhỏ để kết luận cách nào nhanh hơn ổn định.

Em giữ `spawn` cho process pool. Demo tạo pool trong khối chạy chính để process con có thể import module. Process runner gửi một hàm cấp module để pickle được task. Async runner dùng semaphore để giới hạn số request đồng thời và trả kết quả theo thứ tự đầu vào. [Demo spawn](../../lab/s2/demo_spawn.py) · [Các runner](../../lab/s2/executors.py)

## Scaling W1 và định luật Amdahl

Em lấy thời gian của pool **1 process** làm mốc cho thí nghiệm này. Speed-up `S(n) = T(1) / T(n)` và hiệu suất bằng `S(n) / n`. [Kết quả scaling W1](../../results/s2/scale_w1_processes.json)

| Số process | Thời gian `T(n)` (s) | Speed-up | Hiệu suất |
|---:|---:|---:|---:|
| 1 | 1,894 | 1,00× | 100,0% |
| 2 | 0,965 | 1,96× | 98,1% |
| 4 | 0,531 | 3,57× | 89,2% |
| 8 | 0,328 | 5,78× | 72,2% |

Từ mô hình Amdahl `S(n) = 1 / (s + (1 − s)/n)`, em đưa về `T(n)/T(1) − 1/n = s · (1 − 1/n)`. Fit bình phương tối thiểu qua gốc với ba mốc 2, 4 và 8 process cho **`s ≈ 0,0441` (4,41%)**. Đây là phần thời gian tuần tự ước lượng theo mô hình cho phép đo này. Thời gian đo có cả tạo pool và giao task, nên hệ số fit cũng chịu ảnh hưởng của các chi phí đó.

Tăng từ 4 lên 8 process giảm thời gian từ 0,531 s xuống 0,328 s, trong khi hiệu suất giảm từ 89,2% còn 72,2%. Với cùng 16 task, 8 process cho thời gian ngắn nhất trong các mốc đã đo, còn 4 process sử dụng số worker hiệu quả hơn.
