from src.data import generate_data
from src.detection import train, detect, evaluate

def main():
    reference = generate_data(3000, seed=42)
    test = generate_data(2000, seed=43)
    model = train(reference[reference.label == 0])
    print(evaluate(detect(model, test)).to_string(index=False))

if __name__ == "__main__":
    main()
