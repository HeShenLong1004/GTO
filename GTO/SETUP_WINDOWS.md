# Windows 环境配置指南

## 安装 Python (含 CUDA 支持)

### 1. 安装 Miniconda (推荐)
```powershell
# 下载并安装 Miniconda
# https://docs.conda.io/en/latest/miniconda.html

# 或使用 winget
winget install Anaconda.Miniconda3
```

### 2. 创建环境
```powershell
conda create -n gto python=3.10 -y
conda activate gto
```

### 3. 安装 PyTorch (CUDA 11.8)
```powershell
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### 4. 安装其他依赖
```powershell
cd d:\GTO
pip install -r requirements.txt
```

### 5. 验证 GPU 可用
```powershell
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}'); print(f'GPU: {torch.cuda.get_device_name(0)}')"
```

## 运行程序

```powershell
# Step 1: Kuhn Poker CFR (纯 CPU, 热身)
python run_all.py --step 1 --game kuhn --iter 100000

# Step 1: Leduc Poker MCCFR
python run_all.py --step 1 --game leduc --iter 500000 --algo mccfr_external

# Step 2: PyTorch 向量化 CFR (GPU)
python run_all.py --step 2 --iter 10000

# Step 3: Deep CFR (GPU 甜区)
python run_all.py --step 3 --iter 5000

# 完整管线
python run_all.py --step all --iter 10000
```
