"""Train two research candidates, select on validation, evaluate the winner once."""
import argparse
import json
import os
import time
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import torch
from torch import nn
from threadpoolctl import threadpool_limits
from .acquire import DATA, SPLIT_SHA256, digest
from .features import descriptors
from .metrics import evaluate
from .prepare import SEED, validate_disjoint
from .runtime import CLASSES, load_artifact, probabilities, save_artifact


class SmallCNN(nn.Module):
    def __init__(self, count):
        super().__init__()
        self.first = nn.Conv2d(1, 8, 5, stride=2, padding=2)
        self.second = nn.Conv2d(8, 12, 3, padding=1)
        self.head = nn.Linear(12 * 2 * 3, count)

    def forward(self, x):
        x = nn.functional.avg_pool2d(self.first(x).relu(), 2)
        x = nn.functional.adaptive_avg_pool2d(self.second(x).relu(), (2, 3))
        return self.head(x.flatten(1))


def verified_device():
    if torch.cuda.is_available():
        try:
            probe = nn.Conv2d(1, 2, 3).cuda()
            probe(torch.zeros(1, 1, 8, 8, device="cuda")).sum().backward()
            torch.cuda.synchronize()
            return "cuda"
        except (RuntimeError, AssertionError):
            pass
    return "cpu"


def fit_linear(x, y):
    values = descriptors(x)
    scaler = StandardScaler().fit(values)
    head = LogisticRegression(class_weight="balanced", C=0.3, max_iter=1000, random_state=SEED)
    head.fit(scaler.transform(values), y)
    coef, intercept = head.coef_, head.intercept_
    if len(head.classes_) == 2:
        coef = np.vstack([np.zeros_like(coef), coef])
        intercept = np.r_[0.0, intercept]
    return {k: np.asarray(v, dtype=np.float32) for k, v in dict(center=scaler.mean_, scale=scaler.scale_,
             coef=coef, intercept=intercept).items()}


def export_cnn(net, center, scale):
    layers = {"w1": net.first.weight, "b1": net.first.bias, "w2": net.second.weight, "b2": net.second.bias,
              "head": net.head.weight, "bias": net.head.bias}
    return dict(center=center, scale=scale, **{k:v.detach().cpu().numpy().copy() for k,v in layers.items()})


def fit_cnn(task, x, y, xv, yv, epochs, work, device, batch_size):
    torch.manual_seed(SEED)
    center = x.mean((0, 2), keepdims=True)
    scale = np.maximum(x.std((0, 2), keepdims=True), 1e-5)
    train = torch.from_numpy(((x-center)/scale)[:,None])
    valid = torch.from_numpy(((xv-center)/scale)[:,None])
    target = torch.tensor(y, dtype=torch.long)
    counts = np.bincount(y)
    weight = torch.tensor(len(y)/(len(counts)*counts), dtype=torch.float32, device=device)
    net = SmallCNN(len(CLASSES[task])).to(device)
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.002)
    log, best, best_epoch = [], -1.0, 0
    for epoch in range(1, epochs+1):
        net.train()
        for ids in torch.randperm(len(train)).split(batch_size):
            batch = train[ids].to(device)
            # Add small perturbations exclusively to training log spectra.
            batch = batch + 0.05 * torch.randn_like(batch)
            optimizer.zero_grad()
            loss = nn.functional.cross_entropy(net(batch), target[ids].to(device), weight=weight)
            loss.backward()
            optimizer.step()
        net.eval()
        with torch.inference_mode():
            scores = torch.cat([net(b.to(device)).softmax(1).cpu() for b in valid.split(batch_size)]).numpy()
        stats = evaluate(task, yv, scores, CLASSES[task])
        score = stats["macro_f1"]
        log.append(dict(epoch=epoch, validation_macro_f1=score))
        if score > best:
            best, best_epoch = score, epoch
            tmp = work / "checkpoint.tmp"
            torch.save(net.state_dict(), tmp)
            os.replace(tmp, work / "cnn-best.pt")
        if epoch - best_epoch >= 4:
            break
    net.load_state_dict(torch.load(work / "cnn-best.pt", map_location=device, weights_only=True))
    model = export_cnn(net, center, scale)
    # The API runtime uses only NumPy/SciPy and weights with pickle disabled.
    with torch.inference_mode():
        reference = net(valid[:4].to(device)).softmax(1).cpu().numpy()
    np.testing.assert_allclose(probabilities(xv[:4], model), reference, rtol=2e-4, atol=2e-5)
    return model, {"device": device, "batch_size": batch_size, "epochs": log, "best_epoch": best_epoch}


def score_all(images, model):
    return np.vstack([probabilities(images[i:i+16], model) for i in range(0, len(images), 16)])


def latency(images, model):
    timings = []
    for image in images[:32]:
        start = time.perf_counter_ns()
        probabilities(image[None], model)
        timings.append((time.perf_counter_ns()-start)/1e6)
    return dict(samples=len(timings), median_ms=float(np.median(timings)), p95_ms=float(np.percentile(timings, 95)))


def train(task, epochs=12, output=Path(".data/models"), work_root=None):
    base = DATA / "prepared" / task
    dataset = json.loads((base/"dataset.json").read_text(encoding="utf8"))
    if task == "lung":
        required = {"manifest_sha256":base/"manifest.json", "features_sha256":base/"features.npy",
                    "integrity_sha256":DATA/"icbhi-integrity.json", "split_sha256":DATA/"icbhi/ICBHI_challenge_train_test.txt"}
        if dataset.get("split_sha256") != SPLIT_SHA256 or any(
                dataset.get(key) != digest(path) for key,path in required.items()):
            raise ValueError("Respiratory preparation has changed; verify and prepare the authorized inputs again")
    records = json.loads((base / "manifest.json").read_text(encoding="utf8"))
    validate_disjoint(records)
    images = np.load(base / "features.npy", allow_pickle=False)
    y = np.array([CLASSES[task].index(r["label"]) for r in records])
    split = np.array([r["split"] for r in records])
    if len(images) != len(y) or images.shape[1:] != (32,48) or not np.isfinite(images).all():
        raise ValueError("Invalid prepared features")
    return fit(task, images, y, split, epochs, output, work_root or DATA / "runs" / task,
               dataset, digest(base/"manifest.json"))


def fit(task, images, y, split, epochs, output, work, dataset, manifest_hash):
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    torch.use_deterministic_algorithms(True)
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    work.mkdir(parents=True, exist_ok=True)
    x, targets = images[split=="train"], y[split=="train"]
    xv, yv = images[split=="validation"], y[split=="validation"]
    models = {"logistic": fit_linear(x, targets)}
    device = verified_device()
    try:
        models["cnn"], trace = fit_cnn(task, x, targets, xv, yv, epochs, work, device, 32)
    except torch.OutOfMemoryError:
        if device == "cpu":
            raise
        torch.cuda.empty_cache()
        models["cnn"], trace = fit_cnn(task, x, targets, xv, yv, epochs, work, "cpu", 16)
        trace["fallback"] = "GPU memory exhaustion"
    validation, costs = {}, {}
    for name, model in models.items():
        size = save_artifact(work/name, task, name, model, source=dataset.get("derived_source"))
        validation[name] = evaluate(task, yv, score_all(xv, model), CLASSES[task])
        costs[name] = dict(serialized_weight_bytes=size, parameters=int(sum(v.size for v in model.values())),
                           score_from_precomputed_image_cpu=latency(xv, model))
    winner = max(models, key=lambda n:(validation[n]["macro_f1"], -costs[n]["serialized_weight_bytes"]))
    save_artifact(output/task, task, winner, models[winner], source=dataset.get("derived_source"))
    metadata, selected = load_artifact(output/task, task)
    heldout = evaluate(task, y[split=="test"], score_all(images[split=="test"], selected), CLASSES[task])
    report = dict(task=task, seed=SEED, dataset=dataset, manifest_sha256=manifest_hash, selected=winner,
                  model_sha256=metadata["checksum"],
                  criterion="Highest validation macro F1; smaller serialized weights break ties",
                  torch_version=torch.__version__, cuda_build=torch.version.cuda, candidates=costs,
                  validation=validation, heldout=heldout, training=trace)
    (work/"report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(f"{task}: selected {winner}; held-out macro F1 {heldout['macro_f1']:.4f}; report {work/'report.json'}")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=list(CLASSES))
    parser.add_argument("--epochs", type=int, choices=range(1, 51), default=12)
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        train(args.task, args.epochs)
