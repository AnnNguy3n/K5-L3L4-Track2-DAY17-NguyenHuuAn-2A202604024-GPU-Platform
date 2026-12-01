# Tối ưu pipeline S1 trên Tesla T4

## Baseline và cách đo

Tôi chạy benchmark và profile baseline trên Tesla T4 của Google Colab trước khi sửa `pipeline.py`. Baseline dùng batch train và inference bằng 16, `NUM_WORKERS = 0`. Profile ghi nhận median mỗi step là 5,81 ms chờ batch và 16,83 ms cho `move+compute`, gồm truyền dữ liệu lên GPU, tính toán và đồng bộ. Tôi dùng các số này để chọn những thay đổi có thể kiểm chứng bằng benchmark. [Benchmark baseline](../../results/s1/bench_baseline.json) · [Profile baseline](../../results/s1/profile_baseline_summary.json) · [Môi trường đo](STACK.md)

## Kết quả

Phần trăm trong bảng được tính so với baseline. Inference throughput tính trên cả lượt xử lý 2.000 ảnh. p95 đo thời gian forward và đồng bộ của mỗi batch sau khi ảnh đã lên GPU. Loss cuối epoch là trung bình loss ở 20% step cuối. Cả bốn lượt tối ưu đều chạy hợp lệ trên CUDA, đạt agreement 100% với tham chiếu FP32 của từng lượt và có loss cuối epoch dưới ngưỡng 2,1684 của grader công khai. [Cách đo](../../lab/s1/bench.py#L83) · [Cách chấm](../../grader/evaluate.py#L18)

| Tag | Train, ảnh/s | Inference, ảnh/s | p95 mỗi batch | Cold start | Loss cuối epoch |
|---|---:|---:|---:|---:|---:|
| [`baseline`](../../results/s1/bench_baseline.json) | 846,09 | 1.903,25 | 3,90 ms | 0,183 s | 1,8856 |
| [`infer-bs32`](../../results/s1/bench_infer-bs32.json) | 827,35 (−2,22%) | 2.424,75 (+27,40%) | 4,13 ms | 0,201 s | 1,8452 |
| [`2workers`](../../results/s1/bench_2workers.json) | 793,60 (−6,20%) | 1.825,54 (−4,08%) | 7,65 ms | 0,261 s | 1,8517 |
| [`trainloss-buffer`](../../results/s1/bench_trainloss-buffer.json) | 987,40 (+16,70%) | 1.925,71 (+1,18%) | 3,55 ms | 0,178 s | 1,8712 |
| [`trainloss-buffer-infer-bs32`](../../results/s1/bench_trainloss-buffer-infer-bs32.json) | 979,64 (+15,78%) | 2.392,21 (+25,69%) | 4,37 ms | 0,197 s | 1,8888 |

## `infer-bs32` — Tăng batch inference

Với batch 16, lượt đo inference thực hiện 125 lượt forward có đồng bộ GPU. Tôi thử tăng riêng `INFER_BATCH` lên 32 với giả thuyết số lần xử lý batch giảm sẽ tăng throughput. Lượt mới xử lý cùng 2.000 ảnh trong 63 batch và đạt 2.424,75 ảnh/s, tăng 27,40%. p95 tăng từ 3,90 lên 4,13 ms mỗi batch. Kết quả cho thấy cấu hình này xử lý được nhiều ảnh hơn mỗi giây, với thời gian forward ở nhóm batch chậm tăng nhẹ. Mã được lưu ở commit `8b476ca`. [Benchmark infer-bs32](../../results/s1/bench_infer-bs32.json)

## `2workers` — Giảm chờ batch

Baseline mất 5,81 ms mỗi step để chờ batch. Tôi tăng riêng `NUM_WORKERS` từ 0 lên 2 để thử chuẩn bị batch tiếp theo trong lúc GPU xử lý batch hiện tại. Profile cho thấy chờ batch giảm từ 5,81 xuống 1,36 ms, trong khi `move+compute` tăng từ 16,83 lên 21,23 ms. Train throughput giảm từ 846,09 xuống 793,60 ảnh/s, tương đương 6,20%. Inference throughput cũng giảm 4,08%.

Đây là lượt không đạt mục tiêu tăng tốc toàn pipeline. Lợi ích của việc chuẩn bị batch sớm gần bằng phần thời gian tăng trong `move+compute`. Cạnh tranh CPU và chi phí chuyển batch giữa các tiến trình là hai giả thuyết phù hợp với phiên Colab có 2 CPU logic. Profile chỉ đo thời gian gộp ở đoạn này, nên nguyên nhân cụ thể vẫn cần phép đo riêng. Mã và số đo được lưu ở commit `fe1a7ee`. [Benchmark 2workers](../../results/s1/bench_2workers.json) · [Profile 2workers](../../results/s1/profile_2workers_summary.json)

## `trainloss-buffer` — Gom loss theo nhóm

Ở baseline, `loss.item()` đọc một scalar từ GPU sau mỗi step. Tôi thử gom các loss đã `detach()` rồi chuyển về CPU ở mỗi mốc in log và cuối epoch. Với 625 step, cách này giảm từ 625 lần đọc scalar xuống 8 lần chuyển theo nhóm. Hàm trả đủ 625 giá trị loss theo đúng thứ tự.

Train throughput tăng từ 846,09 lên 987,40 ảnh/s, tương đương 16,70%. Thời gian một epoch giảm từ 11,82 xuống 10,13 s và loss cuối epoch là 1,8712. Kết quả phù hợp với giả thuyết rằng CPU chờ GPU ít lần hơn để lấy loss. Inference trong lượt đã lưu tăng 1,18%, mức chênh nhỏ giữa các lần đo, nên tôi dùng train throughput làm chỉ số chính của thí nghiệm này. Mã và số đo được lưu ở commit `6634f1c`. [Benchmark trainloss-buffer](../../results/s1/bench_trainloss-buffer.json)

## `trainloss-buffer-infer-bs32` — Kết hợp hai thay đổi

Tôi lấy `trainloss-buffer` làm đối chứng và chỉ tăng `INFER_BATCH` từ 16 lên 32. So với mốc này, train throughput giảm 0,79% và inference throughput tăng 24,22%. So với baseline, tốc độ train và inference của lượt gộp lần lượt tăng 15,78% và 25,69%.

Profile lượt gộp đo được 6,02 ms chờ batch và 16,64 ms `move+compute`. Hai số gần với baseline vì profiler chạy vòng train FP32 riêng với batch train 16. Tôi dùng benchmark cả epoch, nơi gọi `train_one_epoch`, để đánh giá tác động của gom loss. Mã, benchmark và profile được lưu ở commit `e4049dd`. [Benchmark lượt gộp](../../results/s1/bench_trainloss-buffer-infer-bs32.json) · [Profile lượt gộp](../../results/s1/profile_trainloss-buffer-infer-bs32_summary.json) · [Vòng lặp profiler](../../lab/s1/bench.py#L161)

## Cấu hình được export

Tôi chọn `trainloss-buffer-infer-bs32` vì một cấu hình giữ được lợi ích cho cả train và inference. `infer-bs32` có throughput inference cao hơn một chút, ở mức 2.424,75 ảnh/s với p95 4,13 ms, trong khi lượt gộp đạt 2.392,21 ảnh/s với p95 4,37 ms và tăng tốc train 18,41% so với `infer-bs32`. Bản export dùng batch 32 và `T_cold_s` khoảng 0,197 s. Tôi dùng các giá trị đã export làm đầu vào cho các phần tiếp theo. [Kết quả S1 đã export](../../results/s1.json)