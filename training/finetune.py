"""LoRA fine-tuning entry point (Task 9). Requires GPU + transformers/peft/trl; NOT run in CI."""
import sys


def main(dataset: str, base_model: str, out_dir: str = "outputs/lora") -> None:
    try:
        from datasets import load_dataset
        from peft import LoraConfig
        from trl import SFTConfig, SFTTrainer
    except ImportError:
        sys.exit("Install: pip install transformers datasets peft trl (and run on a GPU machine)")
    data = load_dataset("json", data_files=dataset, split="train")
    trainer = SFTTrainer(model=base_model, train_dataset=data,
                         peft_config=LoraConfig(r=8, lora_alpha=16, task_type="CAUSAL_LM"),
                         args=SFTConfig(output_dir=out_dir, num_train_epochs=1, per_device_train_batch_size=2))
    trainer.train()
    trainer.save_model(out_dir)


if __name__ == "__main__":
    main(*sys.argv[1:])
