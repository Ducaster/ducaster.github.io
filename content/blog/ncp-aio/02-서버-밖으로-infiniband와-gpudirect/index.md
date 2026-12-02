---
title: '[NCP-AIO] 배경 지식 2: 서버 밖으로, InfiniBand·GPUDirect·스토리지·BlueField DPU'
date: '2026-11-23T21:10:00+09:00'
categories:
- NCP-AIO
tags:
- nvidia
- ncp-aio
- infiniband
- rdma
- gpudirect
- nccl
- magnum-io
- storage
- bluefield
- doca
- 배경 지식
series:
- NCP-AIO
series_order: 3
---

같은 모델을 서버 두 대에 복사해서 서로 다른 자료로 학습한다고 하자. 두 GPU가 다음 계산을 같은 모델로 시작하려면 각자 구한 기울기를 모아야 한다. **기울기**는 모델 안의 숫자 하나를 조금 올렸을 때 예측의 틀린 정도가 어느 쪽으로 얼마나 변하는지 나타내는 값이다.

예를 들어 같은 수의 샘플을 처리한 GPU 두 장이 어떤 가중치의 기울기를 각각 −2와 +6으로 구했다. 두 값을 더하면 +4다. 이렇게 값을 합쳐서 **양쪽 모두가 같은 합을 받는 통신**이 합산 방식의 **올리듀스(all-reduce)**다. 양쪽이 각각 2로 나누면 평균은 똑같이 +2다. 단순한 경사하강법에서는 두 GPU 모두 그 가중치를 조금 낮춘다. 모델이 클수록 이렇게 주고받을 값이 많아진다. [NCCL의 AllReduce 설명](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/usage/collectives.html#allreduce)

기울기가 오갈 때는 서버 사이 네트워크가 바쁘다. 학습을 중단했다 이어갈 수 있도록 가중치와 학습 진행 상태를 저장할 때는 저장소가 바쁘다. 이렇게 남겨 두는 저장본이 **체크포인트**다. 같은 학습이 느려져도 어느 단계에서 기다리는지에 따라 살펴볼 장비가 달라진다.

## 요약

- GPU 클러스터는 보통 관리망, 스토리지망과 별도로 GPU끼리 통신하는 연산 패브릭을 둔다. 연산 패브릭은 RDMA를 쓰는 InfiniBand나 RoCE다.
- InfiniBand는 서브넷 매니저(OpenSM이나 UFM)가 있어야 포트가 Active가 된다. 물리 연결은 됐는데 State가 Initializing에 머물면 서브넷 매니저부터 본다.
- Magnum IO는 GPU 입출력 기술 묶음이다. GPUDirect RDMA, GPUDirect Storage, NCCL, NVSHMEM, UCX, HPC-X, SHARP가 들어 있다.
- GPUDirect Storage는 저장소와 GPU 메모리 사이를 CPU 메모리(바운스 버퍼)를 거치지 않고 잇는다. gdscheck.py -p로 설정을 확인하고, 조건이 안 맞으면 호환 모드로 돌아 성능 이득이 없다.
- BlueField DPU는 Arm 코어가 붙은 NIC다. DPU 위의 DOCA 서비스는 standalone kubelet이 /etc/kubelet.d의 YAML을 보고 스태틱 파드처럼 띄운다.

## 1. GPU 클러스터의 네트워크는 여러 개다

GPU 클러스터는 관리, 저장소 접근, 학습 중 노드 간 통신에 서로 다른 물리 네트워크를 쓰기도 한다.

| 네트워크 | 하는 일 |
|---|---|
| 아웃오브밴드(OOB) 관리망 | BMC로 전원, 콘솔을 다룬다. BCM이 노드 전원을 켜고 끌 때 쓴다 |
| 인밴드 관리망 | 프로비저닝(PXE 부팅), SSH, 모니터링 |
| 스토리지망 | 공유 파일 시스템과 노드 사이 |
| 연산 패브릭(compute fabric) | 학습 중 GPU끼리 통신. RDMA를 쓰는 InfiniBand나 RoCE |

![GPU 클러스터의 네트워크 구성 예](./attachments/ncp-aio-cluster-networks.png)
_DGX처럼 GPU가 8개 들어간 노드를 기준으로 단순화했다. 점이 찍힌 곳만 연결이다. BCM 기본 구성(Type 1 네트워크)에서는 헤드 노드가 internalnet으로 PXE 부팅을 내주고, 노드가 사내망으로 나가는 트래픽도 헤드 노드를 거친다_

RDMA(Remote Direct Memory Access)는 네트워크 어댑터가 상대 노드에 등록된 메모리 영역과 직접 데이터를 주고받는 방식이다.

## 2. InfiniBand와 RoCE

분산 학습에서는 한 노드의 GPU가 계산을 마쳐도 다른 노드의 결과가 도착해야 다음 단계로 넘어간다. 호스트가 메시지마다 버퍼를 복사하고 상대 CPU가 수신을 처리하면 이 일도 통신 시간에 들어간다. RDMA는 먼저 접근 가능한 메모리 영역을 등록하고, 전송할 때는 어댑터가 그 메모리를 읽거나 쓰게 한다. CPU는 여전히 연결과 버퍼를 준비한다.

1999년 서버 입출력 규격을 만들던 두 진영이 합쳐 InfiniBand Trade Association을 세웠다. InfiniBand는 전용 스위치와 어댑터로 노드를 잇는다. 이미 이더넷을 쓰던 곳에서도 RDMA를 쓸 수 있도록 나온 규격이 RoCE다. 첫 버전은 같은 이더넷 링크 계층 안에서 동작했고, 2014년 발표된 RoCEv2는 UDP/IP로 감싸 라우터 너머로도 보낼 수 있게 했다. [IBTA의 설립 배경](https://infinibandta.org/celebrating-25-years-of-the-infiniband-trade-association/) · [RoCEv2 발표](https://infinibandta.org/ibta-announces-new-roce-specification/)

오래된 어댑터 사진이나 드라이버 문서에는 Mellanox라는 이름이 보인다. NVIDIA가 이 회사를 인수한 것은 2020년 4월이다. [인수 완료 발표](https://nvidianews.nvidia.com/news/nvidia-completes-acquisition-of-mellanox-creating-major-force-driving-next-gen-data-centers)

| | InfiniBand | RoCE |
|---|---|---|
| 위치 | 전용 스위치와 어댑터로 만든 별도 패브릭 | 이더넷 위에서 RDMA |
| 관리 | 서브넷 매니저가 패브릭을 구성한다 | 손실 없는 이더넷 설정(PFC, ECN 등)이 필요하다 |
| 대표 도구 | ibstat, ibdev2netdev, UFM | 이더넷 스위치 설정과 같은 진단 도구 |

![InfiniBand 어댑터와 배선](./attachments/ncp-aio-ib-hca-cabling.jpg)
_왼쪽은 ConnectX-2 칩을 쓴 오래된 QDR 어댑터다. 포트 규격은 세대마다 바뀌었지만(요즘 ConnectX-7은 OSFP나 QSFP112) PCIe로 서버에 꽂고 포트에 케이블을 받는 구조는 같다. 오른쪽은 노드마다 InfiniBand 케이블이 하나씩 꽂힌 랙이다. 사진: 왼쪽 [Dmitry Nosachev](https://commons.wikimedia.org/wiki/File:Supermicro_AOC-UIBQ-M2_dual_port_InfiniBand_HCA.jpg), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), 오른쪽 [Javils00](https://commons.wikimedia.org/wiki/File:Cables_Infiniband.jpg), [CC0](https://creativecommons.org/publicdomain/zero/1.0/). 두 사진의 크기를 맞춰 나란히 붙이고 이름을 달았다_

InfiniBand에서 가장 먼저 외워 둘 게 서브넷 매니저다. 서브넷 매니저가 패브릭의 주소(LID)를 나눠 주고 경로를 계산해야 포트가 Active가 된다. 스위치에 내장되거나, 호스트에서 OpenSM으로 돌리거나, NVIDIA UFM이 맡는다.

```bash
ibstat                # 포트별 State, Physical state, Rate
ibdev2netdev          # mlx5_0 같은 IB 장치와 네트워크 인터페이스 이름 대응
```

| ibstat 결과 | 해석 |
|---|---|
| Physical state: LinkUp, State: Active | 정상 |
| Physical state: LinkUp, State: Initializing | 케이블은 됐는데 서브넷 매니저가 포트를 구성하지 않았다 |
| Physical state: Disabled나 Polling | 케이블, 트랜시버, 반대편 포트를 본다 |
| Rate가 기대보다 낮음 | 케이블 규격이나 링크 폭 협상 문제 |

## 3. Magnum IO

GPU에서 계산한 배열을 다른 서버로 보내던 초기 방식은 GPU에서 호스트 버퍼로 복사한 뒤 통신 드라이버용 버퍼로 한 번 더 옮겼다. 2010년 CUDA 3.1 시기의 GPUDirect는 두 드라이버가 고정된 호스트 메모리 버퍼를 공유하게 해 두 번째 복사를 줄였다. CUDA 4.0에서는 같은 서버의 GPU끼리 직접 전송할 수 있게 됐다. Kepler와 CUDA 5.0에서 도입된 GPUDirect RDMA는 NIC가 PCIe를 통해 GPU 메모리에 직접 접근한다. 두 노드 사이에서 학습 데이터를 보낼 때 호스트 버퍼를 경유하는 단계까지 빠진다. [CUDA-aware MPI의 데이터 경로](https://developer.nvidia.com/blog/introduction-cuda-aware-mpi/) · [GPUDirect RDMA 문서](https://docs.nvidia.com/cuda/gpudirect-rdma/index.html)

2019년 NVIDIA는 네트워크와 스토리지의 데이터 이동 기술을 Magnum IO라는 이름으로 묶었다. 아래 표에서 NCCL은 어떤 데이터를 어떻게 모을지 다루는 라이브러리이고, GPUDirect RDMA는 그 데이터가 실제로 지나갈 수 있는 경로다. [Magnum IO 발표](https://nvidianews.nvidia.com/news/nvidia-launches-magnum-io-software-suite-to-help-eliminate-data-bottlenecks-for-data-scientists-and-ai-hpc-researchers)

| 구성 요소 | 하는 일 |
|---|---|
| GPUDirect RDMA | NIC가 GPU 메모리에 직접 접근한다. GPU 메모리를 공유하는 방식으로 DMA-BUF 또는 nvidia-peermem을 쓴다 |
| GPUDirect Storage(GDS) | 저장소와 GPU 메모리 사이 직접 경로 |
| NCCL | 여러 GPU가 데이터를 주고받을 때 쓰는 통신 라이브러리. 위 예에서 두 GPU의 기울기를 합쳐 모두에게 돌려주는 일을 맡는다 |
| NVSHMEM | GPU 메모리를 여러 GPU가 하나의 주소 공간처럼 쓰게 하는 라이브러리 |
| UCX, HPC-X | MPI 같은 HPC 통신을 받쳐 주는 통신 프레임워크와 그 묶음 |
| SHARP | 스위치 안에서 reduce 연산을 해 노드 사이 오가는 데이터를 줄인다(in-network compute) |

GPUDirect RDMA가 없으면 GPU 데이터가 보내는 쪽과 받는 쪽의 CPU 메모리를 한 번씩 거친다.

{{< mermaid >}}
flowchart TB
  subgraph r1["GPUDirect RDMA 없이"]
    direction LR
    A1["노드 A<br>GPU 메모리"] --> A2["노드 A<br>CPU 메모리"] --> A3["NIC"] -->|네트워크| B3["NIC"] --> B2["노드 B<br>CPU 메모리"] --> B1["노드 B<br>GPU 메모리"]
  end
  subgraph r2["GPUDirect RDMA로"]
    direction LR
    C1["노드 A<br>GPU 메모리"] --> C3["NIC"] -->|네트워크| D3["NIC"] --> D1["노드 B<br>GPU 메모리"]
  end
  r1 ~~~ r2
{{< /mermaid >}}

여러 노드 학습이 유난히 느릴 때 확인하는 순서를 이렇게 적었다.

```bash
ibstat | grep -E 'State|Rate'                  # 1. IB 포트가 Active이고 속도가 맞나
nvidia-smi topo -m                             # 2. GPU와 NIC가 가까이(PIX 등) 붙어 있나
lsmod | grep nvidia_peermem                    # 3. 레거시 피어 메모리 경로를 쓰는 경우만 확인
NCCL_DEBUG=INFO <학습 명령>                     # 4. 로그에 NET/IB가 나오나, NET/Socket으로 떨어졌나
./build/all_reduce_perf -b 8 -e 8G -f 2 -g 8   # 5. nccl-tests로 all-reduce 대역폭 측정
```

GPU 메모리를 NIC에 노출하는 방식도 바뀌었다. R470 계열부터 NVIDIA 드라이버에 포함된 `nvidia-peermem`이 기존 Mellanox의 `nv_peer_mem` 역할을 맡을 수 있다. DMA-BUF를 지원하는 구성은 커널의 버퍼 공유 인터페이스를 사용하므로 이 모듈이 없어도 된다. [GPU Operator의 RDMA 지원 조건](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-rdma.html)

노드 사이 데이터 전송에 `NET/Socket`이 선택됐다면 소켓 경로로 통신 중이다. IB를 기대했다면 IB를 끄는 설정이 있는지, 컨테이너에 IB 장치가 보이는지부터 본다. 반대로 `NET/IB`만으로는 NIC가 GPU 버퍼를 직접 사용했다는 것까지 확인할 수 없다.

## 4. AI 데이터센터의 스토리지

학습 클러스터의 저장소는 접근 방식이 극단적이다. 수백 개 GPU가 같은 데이터셋을 동시에 읽고, 체크포인트는 정해진 순간에 모든 노드가 한꺼번에 쓴다. 그래서 한 종류로 다 해결하지 않고 층을 나눈다.

| 층 | 쓰임 | 신경 쓸 점 |
|---|---|---|
| 노드 로컬 NVMe | 데이터셋 캐시, 임시 파일 | 빠르지만 노드가 바뀌면 사라진다 |
| 공유 고성능 파일 시스템 | 데이터셋, 체크포인트 | 여러 노드가 동시에 읽고 쓰는 대역폭, 메타데이터 처리량 |
| NFS 같은 일반 공유 스토리지 | 홈 디렉터리, 코드, 설정 | 용량보다 관리 편의 |
| 오브젝트 스토리지 | 원본 데이터, 장기 보관 | 학습 전에 빠른 층으로 옮겨 둔다 |

![TSUBAME 3.0의 스토리지 랙](./attachments/ncp-aio-ddn-storage.jpg)
_TSUBAME 3.0 슈퍼컴퓨터(도쿄공업대학, 2018년 촬영)의 스토리지 랙으로, DDN 장비가 들어 있다. 공유 고성능 파일 시스템 층은 이렇게 계산 노드와 따로 랙 단위로 들어간다. 사진: [Kestrel](https://commons.wikimedia.org/wiki/File:TSUBAME_3.0_PA075069_01.jpg), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)_

여러 노드의 작업이 하나의 학습 데이터셋을 동시에 열어야 한다면 각 노드에서 접근할 수 있는 공유 경로가 필요하다.

### GPUDirect Storage

체크포인트를 GPU로 다시 읽을 때도 비슷한 비용이 든다. CPU가 파일 내용을 가공하지 않아도 파일 읽기의 목적지가 호스트 버퍼이면 GPU로 복사가 한 번 더 필요하다. 2019년 Magnum IO와 함께 소개된 GDS는 지원되는 저장 경로에서 애플리케이션이 GPU 버퍼를 읽기 목적지로 지정하게 했다. 그래서 아래 그림은 같은 파일을 읽을 때 중간 버퍼가 어디에서 사라지는지를 보여 준다.

보통 GPU가 파일을 읽으면 데이터가 저장소에서 CPU 메모리의 임시 버퍼(바운스 버퍼)로 왔다가 다시 GPU로 간다. GDS는 이 중간 단계를 빼고 DMA로 바로 옮긴다.

{{< mermaid >}}
flowchart TB
  subgraph r1["GDS 없이"]
    direction LR
    S1[("저장소")] --> B["CPU 메모리<br>바운스 버퍼"] --> G1["GPU 메모리"]
  end
  subgraph r2["GDS로"]
    direction LR
    S2[("저장소")] -->|"DMA 직접 경로<br>(cuFile API)"| G2["GPU 메모리"]
  end
  r1 ~~~ r2
{{< /mermaid >}}

| 항목 | 내용 |
|---|---|
| API | 애플리케이션은 cuFile API로 읽고 쓴다 |
| 커널 모듈 | nvidia-fs. CUDA Toolkit 13.4부터는 따로 설치한다. 커널과 파일 시스템이 지원하면 PCI P2PDMA 경로를 쓸 수도 있다 |
| 설치 확인 | /usr/local/cuda-<버전>/gds/tools/gdscheck.py -p |
| 설정 파일 | /etc/cufile.json. 환경 변수 CUFILE_ENV_PATH_JSON으로 다른 파일을 지정할 수 있다 |
| 호환 모드 | GDS를 못 쓰는 환경에서는 cuFile이 일반 경로로 동작한다. 작업은 되지만 직접 경로의 이득이 없다 |

'GDS를 켰는데 빨라지지 않는다'면 호환 모드로 돌고 있는지부터 의심한다. gdscheck.py -p가 그 파일 시스템, 드라이버 조합에서 GDS를 지원하는지 보여 준다.

## 5. BlueField DPU와 DOCA

가상 서버가 받은 패킷 하나에도 가상 스위칭, 정책 확인, 경우에 따라 암호화 작업이 붙는다. 이 일을 전부 호스트에서 처리하면 애플리케이션에 쓸 CPU 시간이 줄어든다. 2020년 10월 함께 발표된 BlueField-2와 DOCA는 이런 인프라 서비스를 네트워크 카드 쪽에서 실행할 하드웨어와 개발 도구였다. 그래서 뒤의 배포 예에서 서비스 YAML을 두는 곳도 호스트가 아니라 DPU 안의 리눅스다. [BlueField-2와 DOCA 발표](https://nvidianews.nvidia.com/news/nvidia-introduces-new-family-of-bluefield-dpus-to-bring-breakthrough-networking-storage-and-security-performance-to-every-data-center)

DPU(Data Processing Unit)는 고속 NIC에 Arm 코어와 가속기를 붙인 장치다. 네트워크, 스토리지, 보안 처리를 호스트 CPU 대신 맡는다. DPU 안에서 리눅스가 따로 돈다. 시험 주제의 'DPU-Arm'이 이 Arm 쪽 운영 체제를 가리킨다. DOCA는 DPU용 SDK와 서비스 묶음이다. DOCA Firefly(시간 동기화), BlueMan(DPU 상태를 보는 웹 대시보드), DOCA Telemetry Service 같은 서비스가 컨테이너로 나온다.

{{< mermaid >}}
flowchart TB
  H["호스트 서버<br>x86 CPU, GPU, 호스트 OS"]
  subgraph dpu["BlueField DPU"]
    direction LR
    N["ConnectX NIC"] <--> K
    subgraph arm["Arm 코어에서 도는 리눅스 (DPU-Arm)"]
      direction TB
      K["standalone kubelet<br>/etc/kubelet.d를 본다"] --> P["DOCA 서비스 파드<br>Firefly, BlueMan 등"]
    end
  end
  H <-->|PCIe| dpu
  dpu <-->|네트워크| S["스위치"]
{{< /mermaid >}}

BlueField 실물 사진은 [NVIDIA 제품 페이지](https://www.nvidia.com/en-us/networking/products/data-processing-unit/)에서 봤다.

DOCA 서비스를 DPU에 띄우는 방식을 읽다가 반가웠다. DPU에 standalone kubelet이 돌고, 이 kubelet이 /etc/kubelet.d 폴더를 지켜본다. 서비스 YAML을 그 폴더에 넣으면 kubelet이 NGC에서 이미지를 받아 파드를 띄운다. API 서버 없이 kubelet이 파일을 보고 파드를 띄우는 구조라서, 이 YAML이 스태틱 파드의 정의가 된다. 문서에는 이 배포 방식이 아직 alpha라고 적혀 있다.

```bash
# DPU(Arm) 안에서
cp doca_firefly.yaml /etc/kubelet.d/        # NGC 리소스에서 받은 서비스 YAML
sudo crictl pods                            # 파드가 떴나
sudo crictl images                          # nvcr.io/nvidia/doca/... 이미지를 받았나
sudo crictl logs <container-id>
sudo journalctl -u kubelet --since -5m      # 파드가 안 보이면 kubelet 로그
rm /etc/kubelet.d/doca_firefly.yaml         # 지우면 kubelet이 파드를 내린다
```

문서가 강조한 함정은 YAML 들여쓰기다. 공백 두 칸 들여쓰기만 쓰라고 하고, 다른 칸 수를 쓰면 동작을 보장하지 않는다고 한다. kubectl apply처럼 친절한 오류가 나오지 않으니 파드가 안 뜨면 kubelet 로그를 봐야 한다.

> **쉬운 설명**
>
> GPU 클러스터를 물류 단지로 보면 연산 패브릭은 창고끼리 잇는 전용 고속도로다. InfiniBand의 서브넷 매니저는 이 도로의 관제 센터라서, 길은 다 깔렸어도 관제 센터가 신호를 켜지 않으면 차가 출발하지 못한다(Initializing). RDMA는 상대 창고 직원을 거치지 않고 지게차가 바로 선반에 물건을 올리는 방식이다. GPUDirect Storage는 택배를 사무실(CPU 메모리)에 내려놨다가 다시 옮기지 않고 작업장(GPU)으로 바로 넣는 것이다. DPU는 창고 입구에 따로 둔 경비실이다. 출입 확인, 짐 검사를 경비실이 맡으니 창고 안 직원(CPU)은 원래 일만 한다.

## 용어 정리

| 용어 | 뜻 |
|---|---|
| RDMA | CPU와 커널을 거치지 않고 다른 서버 메모리에 직접 읽고 쓰는 방식 |
| InfiniBand | RDMA를 기본으로 하는 고성능 네트워크. 서브넷 매니저가 필요하다 |
| RoCE | 이더넷 위에서 RDMA를 쓰는 방식 |
| 서브넷 매니저(SM) | InfiniBand 패브릭에 주소를 주고 경로를 계산하는 관리자. OpenSM, UFM 등 |
| Magnum IO | GPU 입출력 기술 묶음 이름 |
| NCCL | 여러 GPU, 여러 노드 사이 집합 통신 라이브러리 |
| GPUDirect RDMA | NIC와 GPU 메모리 사이 직접 전송 |
| GPUDirect Storage | 저장소와 GPU 메모리 사이 직접 전송. cuFile API |
| 바운스 버퍼 | 데이터를 옮길 때 중간에 거치는 CPU 메모리 임시 버퍼 |
| DPU | Arm 코어와 가속기를 붙인 NIC. BlueField |
| DOCA | DPU용 SDK와 서비스 묶음 |

## 복습 문제

**1.** A new InfiniBand fabric has been cabled. On every host, ibstat shows Physical state: LinkUp but State: Initializing. What is most likely missing?

- A. The nvidia-peermem kernel module on the hosts
- B. A cufile.json file on each compute node
- C. A subnet manager running somewhere on the fabric
- D. The Fabric Manager service on each host

**2.** Which technology lets a network adapter move data directly to and from GPU memory for communication between nodes?

- A. GPUDirect RDMA
- B. NVIDIA HPC-X
- C. GPUDirect Storage
- D. NVIDIA SHARP

**3.** gdscheck.py -p reports that GDS is not supported for the file system that holds a training dataset. Reads through cuFile still succeed. What explains this?

- A. The GPUs switch into MIG mode for the read path.
- B. The reads are routed through the NVSwitch fabric.
- C. Fabric Manager is blocking peer-to-peer transfers.
- D. cuFile is running in compatibility mode.

**4.** Where does the standalone kubelet on a BlueField DPU look for DOCA service definitions to start as pods?

- A. In ConfigMaps stored in the kube-system namespace
- B. In YAML files that are placed in /etc/kubelet.d
- C. In the service catalog of the NGC private registry
- D. In the BCM software image assigned to the DPU

**5.** During a multi-node training job, NCCL logs show NET/Socket for traffic between nodes instead of NET/IB. What is the most likely cause?

- A. NCCL cannot find or use the InfiniBand devices on the nodes.
- B. MIG mode is disabled on every GPU in the job.
- C. Persistence mode is turned off on the GPUs.
- D. The container images were pulled from nvcr.io.

## 답과 풀이

1. **C** 물리 링크는 올라왔는데 State가 Initializing이면 서브넷 매니저가 포트를 구성하지 않은 것이다. Fabric Manager는 NVSwitch용이라 InfiniBand와 상관없다.
2. **A** GPUDirect RDMA다. GPUDirect Storage는 저장소와 GPU 사이, SHARP는 스위치 안 연산, HPC-X는 통신 라이브러리 묶음이다.
3. **D** GDS를 쓸 수 없는 환경에서 cuFile은 호환 모드로 일반 경로를 쓴다. 작업은 되지만 직접 경로의 이득이 없다.
4. **B** DPU의 standalone kubelet은 /etc/kubelet.d의 YAML을 보고 파드를 띄운다. 스태틱 파드와 같은 방식이다.
5. **A** InfiniBand 장치를 찾지 못하거나 쓰지 못하면 NCCL이 TCP 소켓으로 내려간다. 컨테이너라면 IB 장치가 안에 보이는지도 확인한다.

## 참고 자료

- NVIDIA, Magnum IO: <https://www.nvidia.com/en-us/data-center/magnum-io/>
- NVIDIA, GPUDirect Storage 개요: <https://docs.nvidia.com/gpudirect-storage/overview-guide/index.html>
- NVIDIA, GPUDirect Storage 설치와 문제 해결: <https://docs.nvidia.com/gpudirect-storage/troubleshooting-guide/index.html>
- NVIDIA, DOCA Container Deployment Guide: <https://docs.nvidia.com/doca/sdk/doca-container-deployment-guide/index.html>
- NVIDIA, UFM Enterprise 사용자 매뉴얼: <https://docs.nvidia.com/networking/display/ufmenterpriseumv6196>
- NCCL Tests: <https://github.com/NVIDIA/nccl-tests>

## 관련 글

- [KCNA 스토리지: 볼륨 종류, PV와 PVC와 StorageClass, 접근 모드, CSI](https://ducaster.github.io/blog/kcna/02-04-스토리지/)
