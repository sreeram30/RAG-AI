"""
PyTorch Fine-tuning Script for CloudHalo Chatbot

This script fine-tunes a pre-trained model (like phi-2 or phi-3) using your custom dataset.
It uses PEFT (LoRA) for efficient training and saves the model in a format that can be used with llama-cpp.

Usage:
    python train_pytorch.py --data_path ollama_training_data_sample.jsonl --output_dir ./trained_model

Requirements:
    pip install torch transformers datasets accelerate peft bitsandbytes
"""

import argparse
import json
import os
from pathlib import Path

import torch
from datasets import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
    Trainer,
    DataCollatorForLanguageModeling,
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training


def load_jsonl_dataset(file_path: str) -> Dataset:
    """Load JSONL dataset and convert to HuggingFace Dataset format."""
    data = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                item = json.loads(line.strip())
                # Combine prompt and completion for training
                text = item['prompt'] + item['completion']
                data.append({'text': text})

    return Dataset.from_list(data)


def tokenize_function(examples, tokenizer, max_length=512):
    """Tokenize the text data."""
    return tokenizer(
        examples['text'],
        truncation=True,
        padding='max_length',
        max_length=max_length,
    )


def main(args):
    print("🚀 Starting PyTorch fine-tuning for CloudHalo...")

    # Set device
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")

    # Load tokenizer
    print("Loading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(args.model_name)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # Load dataset
    print(f"Loading dataset from {args.data_path}...")
    dataset = load_jsonl_dataset(args.data_path)
    print(f"Loaded {len(dataset)} training examples")

    # Tokenize dataset
    print("Tokenizing dataset...")
    tokenized_dataset = dataset.map(
        lambda x: tokenize_function(x, tokenizer, args.max_length),
        batched=True,
        remove_columns=['text']
    )

    # Load model with quantization for memory efficiency
    print(f"Loading model {args.model_name}...")
    try:
        # For smaller models, don't use quantization
        if "small" in args.model_name.lower() or "tiny" in args.model_name.lower():
            model = AutoModelForCausalLM.from_pretrained(
                args.model_name,
                torch_dtype=torch.float32,
            )
        else:
            # For larger models with CUDA support
            model = AutoModelForCausalLM.from_pretrained(
                args.model_name,
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                device_map="auto" if torch.cuda.is_available() else None,
                load_in_8bit=torch.cuda.is_available(),
            )
    except Exception as e:
        print(f"❌ Failed to load model with quantization: {e}")
        print("💡 Retrying without quantization...")
        model = AutoModelForCausalLM.from_pretrained(args.model_name)

    model = model.to('cpu' if not torch.cuda.is_available() else 'cuda')

    # Configure LoRA only for CUDA models
    if torch.cuda.is_available():
        lora_config = LoraConfig(
            r=args.lora_r,
            lora_alpha=args.lora_alpha,
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],  # Attention layers
            lora_dropout=0.05,
            bias="none",
            task_type="CAUSAL_LM",
        )

        # Get PEFT model
        model = get_peft_model(model, lora_config)
        model.print_trainable_parameters()
    else:
        print("⚠️  Running on CPU - skipping LoRA optimization for faster training")

    # Training arguments
    training_args = TrainingArguments(
        output_dir=args.output_dir,
        num_train_epochs=args.num_epochs,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        learning_rate=args.learning_rate,
        weight_decay=0.01,
        warmup_steps=100,
        logging_steps=10,
        save_steps=500,
        save_total_limit=2,
        fp16=torch.cuda.is_available(),  # Only use fp16 with CUDA
        dataloader_pin_memory=torch.cuda.is_available(),
        report_to="none",  # Disable wandb/tensorboard reporting
    )

    # Data collator
    data_collator = DataCollatorForLanguageModeling(
        tokenizer=tokenizer,
        mlm=False,  # Not masked language modeling
    )

    # Initialize trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_dataset,
        data_collator=data_collator,
    )

    # Train the model
    print("🎯 Starting training...")
    trainer.train()

    # Save the model
    print(f"💾 Saving model to {args.output_dir}...")
    trainer.save_model(args.output_dir)

    # Save tokenizer
    tokenizer.save_pretrained(args.output_dir)

    print("✅ Training complete!")
    print(f"Model saved to: {args.output_dir}")
    print("\nTo use this model:")
    print("1. Convert to GGUF format for llama-cpp (optional)")
    print("2. Update your .env file: LLM_BACKEND=llama-cpp")
    print(f"3. Set: LLAMA_CPP_MODEL_PATH={args.output_dir}/pytorch_model.bin")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fine-tune a model for CloudHalo chatbot")
    parser.add_argument(
        "--model_name",
        type=str,
        default="microsoft/DialoGPT-small",
        help="Base model to fine-tune (default: microsoft/DialoGPT-small for CPU)"
    )
    parser.add_argument(
        "--data_path",
        type=str,
        default="ollama_training_data_sample.jsonl",
        help="Path to JSONL training data"
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="./trained_model",
        help="Output directory for trained model"
    )
    parser.add_argument(
        "--max_length",
        type=int,
        default=512,
        help="Maximum sequence length"
    )
    parser.add_argument(
        "--batch_size",
        type=int,
        default=4,
        help="Batch size per device"
    )
    parser.add_argument(
        "--gradient_accumulation_steps",
        type=int,
        default=4,
        help="Gradient accumulation steps"
    )
    parser.add_argument(
        "--learning_rate",
        type=float,
        default=2e-4,
        help="Learning rate"
    )
    parser.add_argument(
        "--num_epochs",
        type=int,
        default=3,
        help="Number of training epochs"
    )
    parser.add_argument(
        "--lora_r",
        type=int,
        default=16,
        help="LoRA rank"
    )
    parser.add_argument(
        "--lora_alpha",
        type=int,
        default=32,
        help="LoRA alpha"
    )

    args = parser.parse_args()
    main(args)