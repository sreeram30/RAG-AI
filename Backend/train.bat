@echo off
REM CloudHalo PyTorch Training Script
REM This script installs dependencies and runs the training

echo 🚀 Setting up PyTorch training environment...

REM Install PyTorch training dependencies
pip install torch>=2.0.0 transformers>=4.30.0 datasets>=2.10.0 accelerate>=0.20.0 peft>=0.4.0 bitsandbytes>=0.41.0 scipy

REM Run the training script
python train_pytorch.py --data_path ollama_training_data_sample.jsonl --output_dir ./trained_model

echo ✅ Training complete!
echo Model saved to: ./trained_model
pause