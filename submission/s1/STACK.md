# Stack GPU của S1

Tôi chạy ResNet-18 trên Google Colab với Tesla T4. Chuỗi từ phần cứng lên framework trong phiên đo là **Tesla T4 (`sm_75`) → driver NVIDIA `580.82.07` → CUDA `13.0` → cuDNN → PyTorch `2.14.1+cu130`**.

| Tầng | Thông tin trong lượt đo | Vai trò |
|---|---|---|
| GPU | NVIDIA Tesla T4, `15360 MiB`, compute capability `7.5` | Thực thi các kernel của mô hình. Compute capability xác định kiến trúc mà mã GPU cần hỗ trợ. |
| Driver | NVIDIA `580.82.07` | Cho phép CUDA runtime truy cập và điều khiển GPU. |
| CUDA | PyTorch báo phiên bản `13.0` trong `torch.version.cuda` | Cung cấp API để cấp phát bộ nhớ GPU, truyền dữ liệu và khởi chạy kernel. |
| cuDNN | `torch.backends.cudnn.version()` trả về `92800` | Cung cấp các phép toán học sâu trên GPU, trong đó có convolution của ResNet-18. |
| Framework | PyTorch `2.14.1+cu130`, Python `3.13.16` | Xây dựng mô hình, tính gradient và điều phối các phép toán trên CUDA. |

Tôi lấy các phiên bản từ `fingerprint` trong JSON benchmark. Cả baseline và lượt gộp đều ghi thiết bị `cuda` ở train và inference. File `env.json` được lưu trong CP1 thuộc một phiên T4 khác, nên tôi dùng thông tin trong benchmark để xác định môi trường của phép đo S1. [Baseline](../../results/s1/bench_baseline.json) · [Lượt gộp](../../results/s1/bench_trainloss-buffer-infer-bs32.json) · [Môi trường CP1](../../results/env.json)

## Wheel PyTorch yêu cầu driver mới hơn

Nếu driver thấp hơn mức CUDA runtime của wheel yêu cầu, CUDA có thể báo `cudaErrorInsufficientDriver` khi khởi tạo. Lỗi nằm ở tầng tương thích giữa **runtime CUDA đi cùng wheel và driver NVIDIA của máy**. Tôi sẽ đối chiếu `torch.version.cuda` với phiên bản driver từ `nvidia-smi`. Với CUDA 13.x, bảng tương thích của NVIDIA yêu cầu driver nhánh R580 trở lên. Driver `580.82.07` trong lượt đo đáp ứng yêu cầu này. [Bảng tương thích CUDA](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html) · [Mã lỗi CUDA](https://docs.nvidia.com/cuda/cuda-runtime-api/cuda_runtime_api/group__CUDART__TYPES.html)

## Image chỉ có kernel `sm_90` chạy trên T4

T4 trong lượt đo có compute capability `7.5`, còn `sm_90` nhắm tới compute capability `9.0` của Hopper. Với image chỉ có kernel `sm_90`, CUDA không tìm được mã tương thích khi khởi chạy kernel trên T4 và có thể báo `cudaErrorNoKernelImageForDevice`. Để chạy trên T4, bản build cần có cubin hoặc PTX tương thích với `sm_75`. [Compute capability của GPU NVIDIA](https://developer.nvidia.com/cuda/gpus) · [Tương thích kiến trúc CUDA](https://docs.nvidia.com/cuda/hopper-compatibility-guide/index.html#application-compatibility-on-hopper-architecture)
