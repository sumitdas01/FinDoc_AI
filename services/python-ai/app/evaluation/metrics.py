from typing import List, Dict, Any
from app.classifiers.base import TAXONOMY

def calculate_benchmark_metrics(
    predictions: List[Dict[str, Any]],
    taxonomy: List[str] = TAXONOMY
) -> Dict[str, Any]:
    """
    Computes rigorous statistical metrics for classification benchmarks:
    - Overall Accuracy
    - Macro-averaged F1 Score
    - Per-class Precision, Recall, and F1
    - Confusion Matrix
    - Unknown / Abstention rate
    """
    total = len(predictions)
    if total == 0:
        return {}

    # Initialize Confusion Matrix: [actual][predicted]
    confusion_matrix: Dict[str, Dict[str, int]] = {
        act: {pred: 0 for pred in taxonomy} for act in taxonomy
    }

    correct = 0
    abstentions = 0

    for item in predictions:
        actual = item["ground_truth"]
        predicted = item["predicted"]

        if actual in confusion_matrix and predicted in confusion_matrix[actual]:
            confusion_matrix[actual][predicted] += 1
        
        if actual == predicted:
            correct += 1

        if predicted == "Unknown or insufficient evidence":
            abstentions += 1

    accuracy = round(correct / total, 4)
    abstention_rate = round(abstentions / total, 4)

    # Compute Per-Class Precision, Recall, F1
    per_class_metrics: Dict[str, Dict[str, float]] = {}
    f1_scores: List[float] = []

    for c in taxonomy:
        # True Positives
        tp = confusion_matrix.get(c, {}).get(c, 0)
        # False Positives: sum of all actual!=c where predicted=c
        fp = sum([confusion_matrix[act].get(c, 0) for act in taxonomy if act != c])
        # False Negatives: sum of all predicted!=c where actual=c
        fn = sum([count for pred, count in confusion_matrix.get(c, {}).items() if pred != c])

        precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else 0.0
        recall = round(tp / (tp + fn), 4) if (tp + fn) > 0 else 0.0
        f1 = round(2 * (precision * recall) / (precision + recall), 4) if (precision + recall) > 0 else 0.0

        per_class_metrics[c] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": tp + fn
        }
        if (tp + fn) > 0:
            f1_scores.append(f1)

    macro_f1 = round(sum(f1_scores) / len(f1_scores), 4) if f1_scores else 0.0

    return {
        "sample_count": total,
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "abstention_rate": abstention_rate,
        "per_class_metrics": per_class_metrics,
        "confusion_matrix": confusion_matrix
    }
