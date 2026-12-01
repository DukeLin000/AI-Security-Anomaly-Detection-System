import argparse
from src.data import generate_data
from src.raw_logs import generate_raw, aggregate_logs
from src.detection import train, detect, evaluate

def main():
    parser = argparse.ArgumentParser(description="Reproducible synthetic anomaly experiment")
    parser.add_argument("--mode", choices=["raw", "summary"], default="raw")
    args = parser.parse_args()
    make = (lambda n, seed: aggregate_logs(generate_raw(n, seed))) if args.mode == "raw" else generate_data
    reference = make(3000, 42)
    test = make(2000, 43)
    model = train(reference[reference.label == 0])
    print(f"Mode={args.mode}; train_normal={int((reference.label == 0).sum())}; test={len(test)}")
    print(evaluate(detect(model, test)).to_string(index=False))

if __name__ == "__main__":
    main()
