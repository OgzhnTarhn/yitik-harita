# Iki hedef: "islemci" (varsayilan, her makinede calisir) ve "ekran-karti" (NVIDIA, CUDA 12)
ARG ORT=1.32.0
FROM ubuntu:24.04 AS araclar
RUN apt-get update && apt-get install -y --no-install-recommends g++ cmake ninja-build ca-certificates curl \
    libopencv-core-dev libopencv-imgproc-dev libopencv-imgcodecs-dev libopencv-calib3d-dev \
    nlohmann-json3-dev libcpp-httplib-dev doctest-dev && rm -rf /var/lib/apt/lists/*

FROM araclar AS gelistirme
ARG ORT
RUN mkdir -p /opt/ort && curl -fsSL https://github.com/microsoft/onnxruntime/releases/download/v${ORT}/onnxruntime-linux-x64-${ORT}.tgz \
    | tar xz --strip-components=1 -C /opt/ort
WORKDIR /motor

FROM araclar AS gelistirme-gpu
ARG ORT
RUN mkdir -p /opt/ort && curl -fsSL https://github.com/microsoft/onnxruntime/releases/download/v${ORT}/onnxruntime-linux-x64-gpu_cuda12-${ORT}.tgz \
    | tar xz --strip-components=1 -C /opt/ort
RUN curl -fsSL https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2404/x86_64/3bf863cc.pub -o /usr/share/keyrings/cuda.asc \
    && echo "deb [signed-by=/usr/share/keyrings/cuda.asc] https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2404/x86_64/ /" \
       > /etc/apt/sources.list.d/cuda.list \
    && apt-get update && apt-get install -y --no-install-recommends \
       cuda-toolkit-12-8-config-common libcublas-12-8 libcufft-12-8 libcurand-12-8 cuda-cudart-12-8 libcudnn9-cuda-12 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /motor

# Calisma imajlari yalniz kitapliklari ve ikilileri tasir
FROM gelistirme AS derleme
COPY . /motor
RUN cmake -S /motor -B /derleme -G Ninja -DCMAKE_BUILD_TYPE=Release && cmake --build /derleme -j 2 --target yitik_motor yitik_sunucu

FROM gelistirme-gpu AS derleme-gpu
COPY . /motor
RUN cmake -S /motor -B /derleme -G Ninja -DCMAKE_BUILD_TYPE=Release && cmake --build /derleme -j 2 --target yitik_motor yitik_sunucu

FROM gelistirme-gpu AS ekran-karti
COPY --from=derleme-gpu /derleme/yitik_motor /derleme/yitik_sunucu /usr/local/bin/
RUN useradd --system yitik
ENV OPENCV_IO_MAX_IMAGE_PIXELS=268435456
USER yitik
ENTRYPOINT ["yitik_sunucu", "--ekran-karti"]

FROM ubuntu:24.04 AS islemci
RUN apt-get update && apt-get install -y --no-install-recommends libopencv-core406t64 libopencv-imgproc406t64 \
    libopencv-imgcodecs406t64 libopencv-calib3d406t64 libcpp-httplib0.14t64 curl && rm -rf /var/lib/apt/lists/*
COPY --from=derleme /opt/ort/lib /opt/ort/lib
COPY --from=derleme /derleme/yitik_motor /derleme/yitik_sunucu /usr/local/bin/
RUN useradd --system yitik
ENV OPENCV_IO_MAX_IMAGE_PIXELS=268435456
USER yitik
ENTRYPOINT ["yitik_sunucu"]
