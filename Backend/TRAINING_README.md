# PyTorch Training for CloudHalo Chatbot

This directory contains scripts to fine-tune language models using PyTorch for your CloudHalo chatbot.

## Quick Start

### 1. Install Dependencies
```bash
pip install torch>=2.0.0 transformers>=4.30.0 datasets>=2.10.0 accelerate>=0.20.0 peft>=0.4.0 bitsandbytes>=0.41.0 scipy
```

### 2. Prepare Your Data
Your training data should be in JSONL format. Each line contains:
```json
{"prompt":"User: Write a welcome message\nAssistant:","completion":"Welcome to CloudHalo! I'm here to help..."}
```

Example file: `ollama_training_data_sample.jsonl`

### 3. Run Training
**Option A: Simple (Windows)**
```cmd
train.bat
```

**Option B: Custom parameters**
```bash
python train_pytorch.py --data_path your_data.jsonl --model_name microsoft/phi-2 --output_dir ./my_trained_model
```

## Training Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `--model_name` | `microsoft/phi-2` | Base model to fine-tune |
| `--data_path` | `ollama_training_data_sample.jsonl` | Path to training data |
| `--output_dir` | `./trained_model` | Where to save the trained model |
| `--batch_size` | `4` | Batch size per GPU |
| `--learning_rate` | `2e-4` | Learning rate |
| `--num_epochs` | `3` | Number of training epochs |
| `--max_length` | `512` | Maximum sequence length |

## Using the Trained Model

After training, you have two options:

### Option 1: Use with Transformers (Recommended)
```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model = AutoModelForCausalLM.from_pretrained("./trained_model")
tokenizer = AutoTokenizer.from_pretrained("./trained_model")

# Use for inference
```

### Option 2: Convert to GGUF for llama-cpp
1. Install llama.cpp: `git clone https://github.com/ggerganov/llama.cpp`
2. Convert: `python llama.cpp/convert.py ./trained_model --outtype f16`
3. Quantize: `llama.cpp/quantize ./trained_model/ggml-model-f16.gguf ./trained_model/ggml-model-q4_0.gguf`
4. Update your `.env`:
   ```env
   LLM_BACKEND=llama-cpp
   LLAMA_CPP_MODEL_PATH=./trained_model/ggml-model-q4_0.gguf
   ```

## Hardware Requirements

- **GPU**: NVIDIA GPU with CUDA support (recommended)
- **RAM**: At least 8GB for small models, 16GB+ for larger models
- **Storage**: 5-20GB free space depending on model size

## Troubleshooting

### CUDA Out of Memory
- Reduce `--batch_size` to 1 or 2
- Increase `--gradient_accumulation_steps` to 8 or 16
- Use a smaller model like `microsoft/phi-2` instead of larger models

### Slow Training
- Use `--fp16` (already enabled)
- Reduce `--max_length` to 256 or 384
- Use a smaller batch size

### Model Not Found
- Make sure you have internet connection for downloading base models
- Check model name spelling on Hugging Face

## Advanced Usage

### Custom Training Loop
Modify `train_pytorch.py` to add custom loss functions, metrics, or training logic.

### Multi-GPU Training
Add `--n_gpu` parameter and use `accelerate launch`:
```bash
accelerate launch train_pytorch.py --n_gpu 2
```

### Resume Training
Add `--resume_from_checkpoint` to continue from a saved checkpoint.