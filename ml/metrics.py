import numpy as np
from sklearn.metrics import confusion_matrix, f1_score


def evaluate(task, truth, scores, labels):
    n = len(labels)
    predicted = scores.argmax(axis=1)
    matrix = confusion_matrix(truth, predicted, labels=np.arange(n))
    support = matrix.sum(1)
    tp = np.diag(matrix)
    fp = matrix.sum(0) - tp
    tn = len(truth) - support - fp
    recalls = tp / np.maximum(support, 1)
    correct = (predicted == truth)
    confidence = scores.max(1)
    calibration = []
    ece = 0.0
    for i in range(10):
        mask = (confidence >= i/10) & ((confidence < (i+1)/10) if i < 9 else (confidence <= 1))
        if mask.any():
            calibration.append(dict(bin=i, count=int(mask.sum()), mean_score=float(confidence[mask].mean()),
                                    empirical_accuracy=float(correct[mask].mean())))
            ece += abs(confidence[mask].mean() - correct[mask].mean()) * mask.mean()
    accepted = confidence >= 0.60
    result = dict(examples=len(truth), accuracy=float(correct.mean()), balanced_accuracy=float(recalls.mean()),
                  macro_f1=float(f1_score(truth, predicted, average="macro", labels=np.arange(n), zero_division=0)),
                  classes=labels, confusion_actual_rows=matrix.tolist(),
                  multiclass_brier=float(np.mean(np.sum((scores - np.eye(n)[truth])**2, axis=1))),
                  ece_10bins=float(ece), reliability_bins=calibration, threshold=0.60,
                  accepted=int(accepted.sum()), accepted_accuracy=float(correct[accepted].mean()) if accepted.any() else None,
                  per_class={label: dict(support=int(support[k]), precision=float(tp[k]/max(matrix[:, k].sum(), 1)),
                                         recall_sensitivity=float(recalls[k]), specificity=float(tn[k]/max(tn[k]+fp[k], 1)))
                             for k, label in enumerate(labels)})
    if task == "heart-patient":
        w = np.array([{"Absent": 1, "Unknown": 3, "Present": 5}[s] for s in labels])
        result["challenge_weighted_accuracy"] = float((w @ tp)/(w @ support))
    elif task == "lung":
        result["icbhi_score"] = float(0.5*(recalls[0] + tp[1:].sum()/max(1, support[1:].sum())))
    return result
